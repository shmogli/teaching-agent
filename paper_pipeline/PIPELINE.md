# Paper Pipeline — Flow Diagrams

## 1. High-Level Flow (Mermaid)

```mermaid
flowchart TD
    A([🔖 Chrome Bookmarks\nbookmarks_5_7_26.html]) --> B

    subgraph STEP1["Step 1 — Parse Bookmarks"]
        B[1_parse_bookmarks.py]
        B --> C[(extracted_urls.json\n12 folders · 27 links)]
    end

    C --> D
    subgraph STEP2["Step 2 — Download Content"]
        D[2_download_pdfs.py]
        D --> E1[📄 PDFs\n35 files]
        D --> E2[🌐 Crawled Web Pages\n1,852 text files]
        D --> E3["Sources handled:\n• arXiv → PDF download\n• file:// → local copy\n• chrome-ext → strip prefix\n• Sci-Hub → attempt download\n• Web pages → BFS crawl depth=2"]
    end

    E1 --> F
    subgraph STEP3["Step 3 — Extract Visuals"]
        F[3_extract_visuals.py]
        F --> G1[🖼️ 954 Figures\nRaster + Vector]
        F --> G2[(visuals_manifest.json)]
    end

    C --> H
    subgraph STEP4["Step 4 — Fetch Citations"]
        H[4_fetch_citations.py]
        H --> I1[🔗 Semantic Scholar API]
        I1 --> I2[(citations.json\n6 papers · citation graph)]
        H --> I3["Detects:\n• arXiv IDs\n• DOIs\n• Title search"]
    end

    E1 & E2 & G1 & G2 & I2 --> J

    subgraph STEP5["Step 5 — Chunk · Embed · Store"]
        J[5_chunk_and_store.py]
        J --> K1["📝 PDF Text\nDocling parent chunks\n→ Chonkie semantic chunks\n→ Jina late-chunk embeddings"]
        J --> K2["🌐 Crawled Text\nFiltered · chunked\n→ Jina text embeddings"]
        J --> K3["🖼️ Figures\nCaption → text embedding\nImage → Jina CLIP v1"]
        K1 & K2 & K3 --> L
    end

    L --> M1
    L --> M2

    subgraph QDRANT["Qdrant Collections"]
        M1[("📦 paper_database\n21,545 points\n• text vector 768-dim\n• visual vector 768-dim")]
        M2[("📊 paper_citations\n6 records\n• title · authors · year\n• citation_count\n• references · cited_by")]
    end

    M1 & M2 --> N[search_papers.py\n🔍 Semantic Search]
```

---

## 2. Mind Map (Mermaid)

```mermaid
mindmap
  root((Paper Pipeline))
    Input
      Chrome Bookmarks HTML
      12 Paper Folders
      27 URLs
    Download
      arXiv PDFs
      Local file copies
      Chrome extension PDFs
      Sci-Hub downloads
      Web crawl depth=2
        Max 20 pages/domain
    Visuals
      954 Figures
      Raster images
      Vector graphics rendered
      Captions extracted
    Citations
      Semantic Scholar API
      6 papers fetched
      citation_count
      references list
      cited_by list
      TODO 3 papers need API key
    Chunking
      Docling HybridChunker
        5000 token parents
      Chonkie SemanticChunker
        512 token chunks
      Late Chunking
        Full parent tokenised
        Token embeddings pooled
    Embeddings
      Text
        jinaai/jina-embeddings-v2-base-en
        768-dim
      Visual
        jinaai/jina-clip-v1
        768-dim
        Same vector space
    Qdrant
      paper_database
        20215 text chunks
        954 figure chunks
        Named vectors text + visual
      paper_citations
        Citation graph
    Search
      Text search
      Visual search by description
      Filter by folder
      Filter by type
      Citation ranking
```

---

## 3. Data Flow (ASCII)

```
┌─────────────────────────────────────────────────────────────────────┐
│                     PAPER PIPELINE DATA FLOW                        │
└─────────────────────────────────────────────────────────────────────┘

  Chrome Bookmarks HTML
         │
         ▼
  ┌──────────────────┐
  │ 1_parse_bookmarks│  ──► extracted_urls.json
  └──────────────────┘       (12 folders, 27 links)
         │
         ▼
  ┌──────────────────┐        ┌─────────────────────────────────┐
  │ 2_download_pdfs  │  ──►  │ pdfs/                           │
  └──────────────────┘       │   <folder>/pdfs/*.pdf (35 PDFs) │
         │                   │   <folder>/crawled/*.txt        │
         │                   │   (1,852 text files)            │
         │                   └─────────────────────────────────┘
         │
         ├──────────────────────────────────────────────┐
         │                                              │
         ▼                                              ▼
  ┌──────────────────┐                    ┌─────────────────────┐
  │ 3_extract_visuals│                    │  4_fetch_citations  │
  └──────────────────┘                    └─────────────────────┘
         │                                              │
         ▼                                              ▼
  visuals/ (954 PNGs)                         citations.json
  visuals_manifest.json                    (6 papers + graph)
         │                                              │
         └──────────────────────┬───────────────────────┘
                                │
                                ▼
                    ┌─────────────────────┐
                    │  5_chunk_and_store  │
                    └─────────────────────┘
                         │         │         │
              ┌──────────┘         │         └──────────┐
              ▼                    ▼                     ▼
      PDF Text chunks       Crawled chunks          Figure chunks
      (Docling+Chonkie      (filtered text,         (caption text emb
       late-chunk emb)       text emb)               + CLIP image emb)
              │                    │                     │
              └──────────┬─────────┘                     │
                         │                               │
                         ▼                               ▼
              ┌─────────────────────┐       ┌─────────────────────┐
              │   paper_database    │       │   paper_citations   │
              │   (Qdrant)          │       │   (Qdrant)          │
              │   21,545 points     │       │   6 records         │
              │   text vector 768d  │       │   citation graph    │
              │   visual vector 768d│       │   citation counts   │
              └─────────────────────┘       └─────────────────────┘
                         │
                         ▼
              ┌─────────────────────┐
              │   search_papers.py  │
              │   • text search     │
              │   • visual search   │
              │   • citation rank   │
              │   • folder filter   │
              └─────────────────────┘
```

---

## 4. Component Summary Table

| Script | Input | Output | Key Tech |
|---|---|---|---|
| `1_parse_bookmarks.py` | Chrome bookmarks HTML | `extracted_urls.json` | HTMLParser |
| `2_download_pdfs.py` | `extracted_urls.json` | 35 PDFs + 1,852 text files | requests, BFS crawl |
| `3_extract_visuals.py` | PDFs | 954 PNG figures + manifest | PyMuPDF |
| `4_fetch_citations.py` | `extracted_urls.json` | `citations.json` | Semantic Scholar API |
| `5_chunk_and_store.py` | PDFs + text + figures + citations | Qdrant collections | Docling, Chonkie, Jina, Qdrant |
| `search_papers.py` | Query string | Ranked results | Jina, Jina CLIP, Qdrant |

---

## 5. Qdrant Payload Schema

### paper_database (text chunk)
```json
{
  "type": "pdf_chunk",
  "folder": "1_retrieval-AugmentedGenerationforKnowledge",
  "source_file": "arxiv_2005.11401.pdf",
  "parent_id": "parent_0",
  "parent_text": "...(first 500 chars of parent)...",
  "text": "...(semantic chunk text)...",
  "paper_title": "Retrieval-Augmented Generation...",
  "paper_authors": ["Patrick Lewis", "..."],
  "paper_year": 2020,
  "citation_count": 13501,
  "arxiv_id": "2005.11401",
  "doi": null
}
```

### paper_database (figure chunk)
```json
{
  "type": "figure",
  "folder": "1_retrieval-AugmentedGenerationforKnowledge",
  "source_pdf": "arxiv_2005.11401",
  "page": 2,
  "figure_type": "raster",
  "width": 1200,
  "height": 800,
  "caption": "Figure 1: Overview of our approach...",
  "image_path": "visuals/.../fig_p002_r00.png",
  "citation_count": 13501
}
```

### paper_citations
```json
{
  "folder": "1_retrieval-AugmentedGenerationforKnowledge",
  "title": "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks",
  "authors": ["Patrick Lewis", "Ethan Perez", "..."],
  "year": 2020,
  "citation_count": 13501,
  "reference_count": 68,
  "arxiv_id": "2005.11401",
  "references": [...],
  "cited_by": [...]
}
```
