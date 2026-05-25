"""
Search the paper_database Qdrant collection.

Supports:
  - Text search (query by meaning)
  - Visual search (find figures similar to a text description)
  - Filter by folder (paper), content type (pdf_chunk, crawled_chunk, figure)
  - Citation lookup from paper_citations collection

Usage:
    uv run python search_papers.py "What is retrieval augmented generation?"
    uv run python search_papers.py "attention mechanism diagram" --type figure
    uv run python search_papers.py "flood prediction" --folder 6_GoogleFloodForcasting
    uv run python search_papers.py "RAG" --citations
    uv run python search_papers.py "skin cancer classification" --top-k 10
"""

import argparse
import json
from pathlib import Path

import torch
from transformers import AutoTokenizer, AutoModel, AutoProcessor
from PIL import Image
from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue

from config import (
    QDRANT_HOST, QDRANT_PORT,
    PAPER_COLLECTION, CITATIONS_COLLECTION,
    TEXT_EMBEDDING_MODEL, VISUAL_MODEL_IDS, VISUAL_EMBEDDING_MODEL,
)


def _get_device() -> str:
    if torch.cuda.is_available():
        return "cuda"
    if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def load_text_embedder():
    tokenizer = AutoTokenizer.from_pretrained(TEXT_EMBEDDING_MODEL, trust_remote_code=True)
    model = AutoModel.from_pretrained(TEXT_EMBEDDING_MODEL, trust_remote_code=True)
    device = _get_device()
    model.to(device).eval()
    return tokenizer, model, device


def embed_query(text: str, tokenizer, model, device) -> list[float]:
    inputs = tokenizer(text, return_tensors="pt", truncation=True,
                       max_length=512, padding=False)
    inputs = {k: v.to(device) if isinstance(v, torch.Tensor) else v
              for k, v in inputs.items()}
    with torch.no_grad():
        outputs = model(**inputs)
    return outputs.last_hidden_state.mean(dim=1).squeeze(0).cpu().numpy().tolist()


def load_visual_embedder():
    model_id = VISUAL_MODEL_IDS[VISUAL_EMBEDDING_MODEL]
    processor = AutoProcessor.from_pretrained(model_id, trust_remote_code=True)
    model = AutoModel.from_pretrained(model_id, trust_remote_code=True)
    device = _get_device()
    model.to(device).eval()
    return processor, model, device


def embed_visual_query(text: str, processor, model, device) -> list[float]:
    import numpy as np
    inputs = processor(text=text, return_tensors="pt", truncation=True, max_length=77)
    inputs = {k: v.to(device) for k, v in inputs.items() if isinstance(v, torch.Tensor)}
    with torch.no_grad():
        features = model.get_text_features(**inputs)
    emb = features[0].cpu().float().numpy()
    emb = emb / (emb ** 2).sum() ** 0.5
    return emb.tolist()


def build_filter(folder: str | None, content_type: str | None) -> Filter | None:
    conditions = []
    if folder:
        conditions.append(FieldCondition(key="folder", match=MatchValue(value=folder)))
    if content_type:
        conditions.append(FieldCondition(key="type", match=MatchValue(value=content_type)))
    return Filter(must=conditions) if conditions else None


def print_result(i: int, hit, show_image_path: bool = False):
    p = hit.payload
    print(f"\n[{i}] Score: {hit.score:.4f}")
    print(f"    Type    : {p.get('type', 'unknown')}")
    print(f"    Folder  : {p.get('folder', '')}")

    if p.get("type") == "figure":
        print(f"    PDF     : {p.get('source_pdf', '')}")
        print(f"    Page    : {p.get('page', '')}")
        print(f"    Caption : {p.get('caption', '')[:150]}")
        if show_image_path:
            print(f"    Image   : {p.get('image_path', '')}")
    else:
        src = p.get("source_file") or p.get("source_url", "")
        print(f"    Source  : {src[:80]}")
        print(f"    Text    : {p.get('text', '')[:200]}...")

    if p.get("paper_title"):
        print(f"    Paper   : {p['paper_title'][:60]} ({p.get('paper_year', '')})")
        print(f"    Cited   : {p.get('citation_count', 0):,} times")


def show_citations(client: QdrantClient, query: str, tokenizer, model, device, top_k: int):
    print(f"\n{'='*60}")
    print(f"Citation search: '{query}'")
    print(f"{'='*60}")
    vec = embed_query(query, tokenizer, model, device)
    results = client.query_points(
        collection_name=CITATIONS_COLLECTION,
        query=vec,
        using="text",
        limit=top_k,
        with_payload=True,
    ).points
    for i, hit in enumerate(results, 1):
        p = hit.payload
        print(f"\n[{i}] Score: {hit.score:.4f}")
        print(f"    Title   : {p.get('title', '')[:70]}")
        print(f"    Authors : {', '.join(p.get('authors', [])[:3])}")
        print(f"    Year    : {p.get('year', '')}")
        print(f"    Citations: {p.get('citation_count', 0):,}")
        print(f"    Refs    : {p.get('reference_count', 0)}")
        if p.get("arxiv_id"):
            print(f"    arXiv   : https://arxiv.org/abs/{p['arxiv_id']}")


def main():
    parser = argparse.ArgumentParser(description="Search the paper database.")
    parser.add_argument("query", help="Search query.")
    parser.add_argument("--top-k", type=int, default=5, help="Number of results.")
    parser.add_argument("--type", choices=["pdf_chunk", "crawled_chunk", "figure"],
                        default=None, help="Filter by content type.")
    parser.add_argument("--folder", default=None, help="Filter by paper folder name.")
    parser.add_argument("--citations", action="store_true",
                        help="Search citation graph instead of content.")
    parser.add_argument("--show-image-path", action="store_true",
                        help="Show full image path for figures.")
    args = parser.parse_args()

    print("Loading text embedder...")
    tokenizer, text_model, device = load_text_embedder()

    client = QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT)

    if args.citations:
        show_citations(client, args.query, tokenizer, text_model, device, args.top_k)
        return

    # Visual search if type=figure
    if args.type == "figure":
        print("Loading visual embedder...")
        processor, vis_model, vis_device = load_visual_embedder()
        query_vec = embed_visual_query(args.query, processor, vis_model, vis_device)
        using = "visual"
    else:
        query_vec = embed_query(args.query, tokenizer, text_model, device)
        using = "text"

    print(f"\n{'='*60}")
    print(f"Query: '{args.query}'")
    print(f"Vector: {using}  |  Top-K: {args.top_k}")
    if args.folder:
        print(f"Filter: folder={args.folder}")
    if args.type:
        print(f"Filter: type={args.type}")
    print(f"{'='*60}")

    results = client.query_points(
        collection_name=PAPER_COLLECTION,
        query=query_vec,
        using=using,
        query_filter=build_filter(args.folder, args.type),
        limit=args.top_k,
        with_payload=True,
    ).points

    if not results:
        print("No results found.")
        return

    for i, hit in enumerate(results, 1):
        print_result(i, hit, args.show_image_path)

    print(f"\n{'='*60}")
    print(f"Found {len(results)} result(s).")


if __name__ == "__main__":
    main()
