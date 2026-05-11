"""
Step 5: Chunk all content, embed, and store in Qdrant.

Two collections:
  - paper_database      : text chunks (PDFs + crawled pages) with named vectors
                          'text' (768-dim Jina) + 'visual' (768-dim Jina CLIP, figures only)
  - paper_citations     : citation graph (one point per paper)

Pipeline per folder:
  1. PDF text  → Docling parent chunks → Chonkie semantic chunks → Jina late-chunk embeddings
  2. Crawled   → filter noise → simple chunking → Jina text embeddings
  3. Figures   → caption text embedding + Jina CLIP image embedding
  4. Enrich all chunks with citation metadata (title, authors, year, citation_count)
  5. Upsert to Qdrant paper_database
  6. Upsert citation records to paper_citations

Usage:
    uv run python 5_chunk_and_store.py
    uv run python 5_chunk_and_store.py --folder "1_retrieval-AugmentedGenerationforKnowledge"
    uv run python 5_chunk_and_store.py --skip-visuals
    uv run python 5_chunk_and_store.py --dry-run
"""

import json
import uuid
import argparse
import re
import tempfile
from pathlib import Path

import torch
from transformers import AutoTokenizer, AutoModel
from sentence_transformers import SentenceTransformer
from PIL import Image
from docling.document_converter import DocumentConverter
from docling.chunking import HybridChunker
from chonkie import SemanticChunker
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance, VectorParams, PointStruct, Filter,
    FieldCondition, MatchValue
)

from config import (
    PDFS_DIR, VISUALS_DIR, CITATIONS_FILE,
    QDRANT_HOST, QDRANT_PORT,
    PAPER_COLLECTION, CITATIONS_COLLECTION,
    TEXT_EMBEDDING_MODEL, VISUAL_EMBEDDING_MODEL, VISUAL_MODEL_IDS,
    VECTOR_SIZE, VISUAL_VECTOR_SIZE,
    PARENT_CHUNK_MAX_TOKENS, SEMANTIC_CHUNK_SIZE,
)

# ── Constants ─────────────────────────────────────────────────────────────────

MIN_CRAWLED_FILE_BYTES = 1_000       # skip tiny files (favicons, empty pages)
MAX_CRAWLED_FILE_BYTES = 200_000     # skip huge files (ads-heavy pages, binaries)
CRAWL_NOISE_PATTERNS = re.compile(
    r"(fontawesome|bootstrap|jquery|\.css|\.js|favicon|googleapis\.com/css"
    r"|gstatic\.com|cdn\.copernicus|cdn\.ncbi|google-analytics)",
    re.IGNORECASE,
)
BATCH_SIZE = 50


# ── Embedders ─────────────────────────────────────────────────────────────────

class TextEmbedder:
    """Late-chunk text embedder using Jina embeddings v2."""

    def __init__(self):
        self.tokenizer = AutoTokenizer.from_pretrained(
            TEXT_EMBEDDING_MODEL, trust_remote_code=True
        )
        self.model = AutoModel.from_pretrained(
            TEXT_EMBEDDING_MODEL, trust_remote_code=True, output_hidden_states=True
        )
        self.device = _get_device()
        self.model.to(self.device).eval()

    def embed_parent_chunk(self, text: str, sem_chunks: list[dict]) -> list[list[float]]:
        """Late chunking: tokenize full parent, pool per semantic chunk."""
        inputs = self.tokenizer(
            text, return_tensors="pt", truncation=False, return_offsets_mapping=True
        )
        inputs = {k: v.to(self.device) if isinstance(v, torch.Tensor) else v
                  for k, v in inputs.items()}
        offsets = inputs.pop("offset_mapping")[0].cpu().tolist()
        with torch.no_grad():
            outputs = self.model(**inputs)
        token_embs = outputs.last_hidden_state.squeeze(0)
        results = []
        for sc in sem_chunks:
            s, e = sc["start_char"], sc["end_char"]
            indices = [i for i, (ts, te) in enumerate(offsets) if te > s and ts < e]
            if not indices:
                results.append(None)
                continue
            emb = token_embs[indices].mean(dim=0).cpu().numpy().tolist()
            results.append(emb)
        return results

    def embed_text(self, text: str) -> list[float]:
        """Embed a single string (for crawled pages, captions)."""
        inputs = self.tokenizer(text, return_tensors="pt", truncation=True,
                                max_length=512, padding=False)
        inputs = {k: v.to(self.device) if isinstance(v, torch.Tensor) else v
                  for k, v in inputs.items()}
        with torch.no_grad():
            outputs = self.model(**inputs)
        return outputs.last_hidden_state.mean(dim=1).squeeze(0).cpu().numpy().tolist()


class VisualEmbedder:
    """Image + text embedder using Jina CLIP v1 via transformers AutoModel."""

    def __init__(self):
        from transformers import AutoProcessor
        self.model_id = VISUAL_MODEL_IDS[VISUAL_EMBEDDING_MODEL]
        self.processor = AutoProcessor.from_pretrained(
            self.model_id, trust_remote_code=True
        )
        self.model = AutoModel.from_pretrained(
            self.model_id, trust_remote_code=True
        )
        self.device = _get_device()
        self.model.to(self.device).eval()

    def embed_image(self, image_path: Path) -> list[float]:
        img = Image.open(str(image_path)).convert("RGB")
        inputs = self.processor(images=img, return_tensors="pt")
        inputs = {k: v.to(self.device) for k, v in inputs.items()
                  if isinstance(v, torch.Tensor)}
        with torch.no_grad():
            features = self.model.get_image_features(**inputs)
        emb = features[0].cpu().float().numpy()
        emb = emb / (emb ** 2).sum() ** 0.5  # L2 normalise
        return emb.tolist()

    def embed_text(self, text: str) -> list[float]:
        inputs = self.processor(text=text, return_tensors="pt",
                                truncation=True, max_length=77)
        inputs = {k: v.to(self.device) for k, v in inputs.items()
                  if isinstance(v, torch.Tensor)}
        with torch.no_grad():
            features = self.model.get_text_features(**inputs)
        emb = features[0].cpu().float().numpy()
        emb = emb / (emb ** 2).sum() ** 0.5
        return emb.tolist()


def _get_device() -> str:
    if torch.cuda.is_available():
        return "cuda"
    if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        return "mps"
    return "cpu"


# ── Chunkers ──────────────────────────────────────────────────────────────────

class PDFChunker:
    def __init__(self):
        self.converter = DocumentConverter()
        self.parent_chunker = HybridChunker(max_tokens=PARENT_CHUNK_MAX_TOKENS)
        self.sem_chunker = SemanticChunker(chunk_size=SEMANTIC_CHUNK_SIZE)

    def chunk_pdf(self, pdf_path: Path) -> list[dict]:
        """Returns list of semantic chunk dicts with text, start_char, end_char, parent_text."""
        try:
            doc = self.converter.convert(source=str(pdf_path)).document
            parent_chunks = list(self.parent_chunker.chunk(doc))
        except Exception as e:
            print(f"    [pdf error] {pdf_path.name}: {e}")
            return []

        all_chunks = []
        for p_idx, parent in enumerate(parent_chunks):
            parent_text = parent.text.strip()
            if not parent_text:
                continue
            try:
                sem_chunks = self.sem_chunker.chunk(parent_text)
            except Exception:
                sem_chunks = []

            for s_idx, sc in enumerate(sem_chunks):
                start = getattr(sc, "start_index", parent_text.find(sc.text))
                end = getattr(sc, "end_index", start + len(sc.text))
                all_chunks.append({
                    "id": f"p{p_idx}_s{s_idx}",
                    "text": sc.text.strip(),
                    "start_char": start,
                    "end_char": end,
                    "parent_text": parent_text,
                    "parent_id": f"parent_{p_idx}",
                })
        return all_chunks


def chunk_text_file(text: str, chunk_size: int = 512) -> list[str]:
    """Simple sentence-boundary chunking for crawled text."""
    words = text.split()
    chunks, current = [], []
    for word in words:
        current.append(word)
        if len(current) >= chunk_size:
            chunks.append(" ".join(current))
            current = []
    if current:
        chunks.append(" ".join(current))
    return chunks


# ── Citation lookup ───────────────────────────────────────────────────────────

def load_citations() -> dict:
    """Returns {folder_name: citation_record}."""
    if not CITATIONS_FILE.exists():
        return {}
    records = json.loads(CITATIONS_FILE.read_text(encoding="utf-8"))
    return {r["folder"]: r for r in records}


# ── Qdrant setup ──────────────────────────────────────────────────────────────

def setup_qdrant(client: QdrantClient):
    """Create collections if they don't exist."""
    existing = {c.name for c in client.get_collections().collections}

    if PAPER_COLLECTION not in existing:
        client.create_collection(
            collection_name=PAPER_COLLECTION,
            vectors_config={
                "text": VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
                "visual": VectorParams(size=VISUAL_VECTOR_SIZE, distance=Distance.COSINE),
            }
        )
        print(f"Created collection: {PAPER_COLLECTION}")

    if CITATIONS_COLLECTION not in existing:
        client.create_collection(
            collection_name=CITATIONS_COLLECTION,
            vectors_config={"text": VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE)},
        )
        print(f"Created collection: {CITATIONS_COLLECTION}")


def upsert_batch(client: QdrantClient, collection: str, points: list[PointStruct]):
    if points:
        client.upsert(collection_name=collection, points=points)


# ── Processors ────────────────────────────────────────────────────────────────

def process_pdfs(folder_path: Path, folder_name: str, citation: dict,
                 text_embedder: TextEmbedder, client: QdrantClient,
                 dry_run: bool) -> int:
    pdf_dir = folder_path / "pdfs"
    if not pdf_dir.exists():
        return 0

    chunker = PDFChunker()
    points = []
    count = 0

    for pdf_path in sorted(pdf_dir.glob("*.pdf")):
        print(f"  [pdf] {pdf_path.name}")
        chunks = chunker.chunk_pdf(pdf_path)
        if not chunks:
            continue

        # Group by parent for late chunking
        from itertools import groupby
        chunks_by_parent = {}
        for c in chunks:
            pid = c["parent_id"]
            chunks_by_parent.setdefault(pid, []).append(c)

        for parent_id, parent_chunks in chunks_by_parent.items():
            parent_text = parent_chunks[0]["parent_text"]
            embeddings = text_embedder.embed_parent_chunk(parent_text, [
                {"start_char": c["start_char"], "end_char": c["end_char"]}
                for c in parent_chunks
            ])

            for c, emb in zip(parent_chunks, embeddings):
                if emb is None:
                    continue
                payload = {
                    "type": "pdf_chunk",
                    "folder": folder_name,
                    "source_file": pdf_path.name,
                    "parent_id": parent_id,
                    "parent_text": parent_text[:500],
                    "text": c["text"],
                    **_citation_payload(citation),
                }
                points.append(PointStruct(
                    id=str(uuid.uuid4()),
                    vector={"text": emb},
                    payload=payload,
                ))
                count += 1

                if not dry_run and len(points) >= BATCH_SIZE:
                    upsert_batch(client, PAPER_COLLECTION, points)
                    points = []

    if not dry_run and points:
        upsert_batch(client, PAPER_COLLECTION, points)

    return count


def process_crawled(folder_path: Path, folder_name: str, citation: dict,
                    text_embedder: TextEmbedder, client: QdrantClient,
                    dry_run: bool) -> int:
    crawl_dir = folder_path / "crawled"
    if not crawl_dir.exists():
        return 0

    points = []
    count = 0

    for txt_path in sorted(crawl_dir.glob("*.txt")):
        # Filter noise files
        if CRAWL_NOISE_PATTERNS.search(txt_path.name):
            continue
        size = txt_path.stat().st_size
        if size < MIN_CRAWLED_FILE_BYTES or size > MAX_CRAWLED_FILE_BYTES:
            continue

        text = txt_path.read_text(encoding="utf-8", errors="ignore").strip()
        if len(text) < 200:
            continue

        chunks = chunk_text_file(text)
        for c_idx, chunk_text in enumerate(chunks):
            if not chunk_text.strip():
                continue
            emb = text_embedder.embed_text(chunk_text)
            payload = {
                "type": "crawled_chunk",
                "folder": folder_name,
                "source_url": txt_path.stem,
                "chunk_index": c_idx,
                "text": chunk_text,
                **_citation_payload(citation),
            }
            points.append(PointStruct(
                id=str(uuid.uuid4()),
                vector={"text": emb},
                payload=payload,
            ))
            count += 1

            if not dry_run and len(points) >= BATCH_SIZE:
                upsert_batch(client, PAPER_COLLECTION, points)
                points = []

    if not dry_run and points:
        upsert_batch(client, PAPER_COLLECTION, points)

    return count


def process_visuals(folder_name: str, citation: dict,
                    text_embedder: TextEmbedder, visual_embedder: VisualEmbedder,
                    client: QdrantClient, dry_run: bool,
                    visuals_manifest: list[dict]) -> int:
    folder_figures = [
        f for f in visuals_manifest
        if Path(f["saved_as"]).parent.parent.name == folder_name
    ]
    if not folder_figures:
        return 0

    points = []
    count = 0

    for fig in folder_figures:
        img_path = Path(fig["saved_as"])
        if not img_path.exists():
            continue

        caption = fig.get("caption", "") or f"Figure from {fig['pdf_stem']} page {fig['page']}"

        try:
            text_emb = text_embedder.embed_text(caption)
            visual_emb = visual_embedder.embed_image(img_path)
        except Exception as e:
            print(f"    [visual error] {img_path.name}: {e}")
            continue

        payload = {
            "type": "figure",
            "folder": folder_name,
            "source_pdf": fig["pdf_stem"],
            "page": fig["page"],
            "figure_type": fig.get("type", "unknown"),
            "width": fig["width"],
            "height": fig["height"],
            "caption": caption,
            "image_path": str(img_path),
            **_citation_payload(citation),
        }
        points.append(PointStruct(
            id=str(uuid.uuid4()),
            vector={"text": text_emb, "visual": visual_emb},
            payload=payload,
        ))
        count += 1

        if not dry_run and len(points) >= BATCH_SIZE:
            upsert_batch(client, PAPER_COLLECTION, points)
            points = []

    if not dry_run and points:
        upsert_batch(client, PAPER_COLLECTION, points)

    return count


def store_citations(citations: dict, text_embedder: TextEmbedder,
                    client: QdrantClient, dry_run: bool):
    """Store citation graph in paper_citations collection."""
    points = []
    for folder_name, record in citations.items():
        title = record.get("title", folder_name)
        emb = text_embedder.embed_text(title)
        payload = {
            "folder": folder_name,
            "title": title,
            "authors": record.get("authors", []),
            "year": record.get("year"),
            "citation_count": record.get("citation_count", 0),
            "arxiv_id": record.get("arxiv_id"),
            "doi": record.get("doi"),
            "abstract": record.get("abstract", ""),
            "reference_count": record.get("reference_count", 0),
            "references": record.get("references", [])[:50],   # cap for payload size
            "cited_by": record.get("cited_by", [])[:50],
        }
        points.append(PointStruct(
            id=str(uuid.uuid4()),
            vector={"text": emb},
            payload=payload,
        ))

    if not dry_run and points:
        upsert_batch(client, CITATIONS_COLLECTION, points)
    print(f"  Stored {len(points)} citation records → {CITATIONS_COLLECTION}")


def _citation_payload(citation: dict | None) -> dict:
    if not citation:
        return {}
    return {
        "paper_title": citation.get("title", ""),
        "paper_authors": citation.get("authors", []),
        "paper_year": citation.get("year"),
        "citation_count": citation.get("citation_count", 0),
        "arxiv_id": citation.get("arxiv_id"),
        "doi": citation.get("doi"),
    }


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Chunk, embed and store in Qdrant.")
    parser.add_argument("--folder", default=None, help="Process only this folder.")
    parser.add_argument("--skip-visuals", action="store_true", help="Skip figure embedding.")
    parser.add_argument("--visuals-only", action="store_true", help="Only embed figures, skip PDFs and crawled text.")
    parser.add_argument("--dry-run", action="store_true", help="Run without writing to Qdrant.")
    args = parser.parse_args()

    print("Loading models...")
    text_embedder = TextEmbedder()
    print(f"  Text embedder: {TEXT_EMBEDDING_MODEL}")

    visual_embedder = None
    if not args.skip_visuals:
        visual_embedder = VisualEmbedder()
        print(f"  Visual embedder: {VISUAL_MODEL_IDS[VISUAL_EMBEDDING_MODEL]}")

    citations = load_citations()
    print(f"  Citation records loaded: {len(citations)}")

    visuals_manifest = []
    manifest_path = VISUALS_DIR / "visuals_manifest.json"
    if manifest_path.exists() and not args.skip_visuals:
        visuals_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        print(f"  Visuals manifest: {len(visuals_manifest)} figures")

    client = QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT)
    if not args.dry_run:
        setup_qdrant(client)

    folder_paths = (
        [PDFS_DIR / args.folder] if args.folder
        else [p for p in sorted(PDFS_DIR.iterdir()) if p.is_dir()]
    )

    total_pdf_chunks = 0
    total_crawl_chunks = 0
    total_figures = 0

    for folder_path in folder_paths:
        folder_name = folder_path.name
        citation = citations.get(folder_name)

        print(f"\n{'='*60}")
        print(f"Folder: {folder_name}")
        if citation:
            print(f"  Paper: {citation.get('title', '')[:60]}")
            print(f"  Citations: {citation.get('citation_count', 0)}")
        print(f"{'='*60}")

        if not args.visuals_only:
            n_pdf = process_pdfs(folder_path, folder_name, citation,
                                 text_embedder, client, args.dry_run)
            print(f"  PDF chunks: {n_pdf}")
            total_pdf_chunks += n_pdf

            n_crawl = process_crawled(folder_path, folder_name, citation,
                                      text_embedder, client, args.dry_run)
            print(f"  Crawled chunks: {n_crawl}")
            total_crawl_chunks += n_crawl

        if visual_embedder:
            n_figs = process_visuals(folder_name, citation, text_embedder,
                                     visual_embedder, client, args.dry_run,
                                     visuals_manifest)
            print(f"  Figures: {n_figs}")
            total_figures += n_figs

    print(f"\n{'='*60}")
    print("Storing citation graph...")
    store_citations(citations, text_embedder, client, args.dry_run)

    print(f"\n{'='*60}")
    print(f"Done.")
    print(f"  PDF chunks   : {total_pdf_chunks}")
    print(f"  Crawled chunks: {total_crawl_chunks}")
    print(f"  Figures      : {total_figures}")
    print(f"  Total        : {total_pdf_chunks + total_crawl_chunks + total_figures}")
    if not args.dry_run:
        print(f"  Collection   : {PAPER_COLLECTION} @ {QDRANT_HOST}:{QDRANT_PORT}")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
