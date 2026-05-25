"""
Central configuration for the paper pipeline.
All settings are configurable here — no need to touch other scripts.
"""

from pathlib import Path

# ── Paths ────────────────────────────────────────────────────────────────────

BASE_DIR = Path(__file__).parent
BOOKMARKS_FILE = Path("/Users/shilpasarode/SupportVector/TeachingAgent/bookmarks_5_7_26.html")
EXTRACTED_URLS_FILE = BASE_DIR / "extracted_urls.json"
PDFS_DIR = BASE_DIR / "pdfs"           # downloaded PDFs organised by folder
VISUALS_DIR = BASE_DIR / "visuals"     # extracted figures/diagrams
CRAWL_DIR = BASE_DIR / "crawled"       # saved web page text
CITATIONS_FILE = BASE_DIR / "citations.json"

# ── Qdrant ───────────────────────────────────────────────────────────────────

QDRANT_HOST = "localhost"
QDRANT_PORT = 6333
PAPER_COLLECTION = "paper_database"
CITATIONS_COLLECTION = "paper_citations"
VECTOR_SIZE = 768                      # Jina text embedding size
VISUAL_VECTOR_SIZE = 768               # Jina CLIP v1 image embedding size (same space as text)

# ── Embedding models ─────────────────────────────────────────────────────────

TEXT_EMBEDDING_MODEL = "jinaai/jina-embeddings-v2-base-en"

# Visual embedding model — "jina" or "clip"
# "jina"  → jinaai/jina-clip-v1   (768-dim, same space as text — enables cross-modal search)
# "clip"  → openai/clip-vit-base-patch32  (512-dim, OpenAI CLIP, runs locally)
VISUAL_EMBEDDING_MODEL = "jina"

VISUAL_MODEL_IDS = {
    "jina": "jinaai/jina-clip-v1",
    "clip": "openai/clip-vit-base-patch32",
}

# ── Web crawler ──────────────────────────────────────────────────────────────

# Default 2 levels — set to 3 for richer RAG quality (higher token cost)
WEB_CRAWL_DEPTH = 2
WEB_CRAWL_MAX_PAGES_PER_DOMAIN = 20
WEB_CRAWL_TIMEOUT_SECONDS = 10
WEB_CRAWL_DELAY_SECONDS = 1            # polite delay between requests

# Domains to skip entirely during crawl (login walls, irrelevant)
WEB_CRAWL_SKIP_DOMAINS = [
    "twitter.com", "x.com", "facebook.com", "linkedin.com",
    "youtube.com", "instagram.com", "reddit.com",
]

# ── PDF download ─────────────────────────────────────────────────────────────

ARXIV_PDF_BASE = "https://arxiv.org/pdf"
CHROME_EXTENSION_PREFIX = "chrome-extension://efaidnbmnnnibpcajpcglclefindmkaj/"
DOWNLOADS_DIR = Path("/Users/shilpasarode/Downloads")

# ── Semantic Scholar API ──────────────────────────────────────────────────────

SEMANTIC_SCHOLAR_API = "https://api.semanticscholar.org/graph/v1"
SEMANTIC_SCHOLAR_FIELDS = "title,authors,year,citationCount,references,citations"
SEMANTIC_SCHOLAR_API_KEY = ""          # TODO: Request free API key from https://www.semanticscholar.org/product/api
                                       # Free key gives 100 req/sec vs 1 req/sec without.
                                       # Without a key, 3 papers (ReAct, GenerativeAgents, ChatLaw)
                                       # fail to fetch due to rate limits. Need someone with
                                       # eligibility to request the key and add it here.

# ── Chunking ──────────────────────────────────────────────────────────────────

PARENT_CHUNK_MAX_TOKENS = 5000
SEMANTIC_CHUNK_SIZE = 512

# ── Visuals ───────────────────────────────────────────────────────────────────

# Extract figures from PDFs using PyMuPDF
EXTRACT_FIGURES = True
MIN_FIGURE_WIDTH_PX = 100              # ignore tiny images (icons, logos)
MIN_FIGURE_HEIGHT_PX = 100

# ── AIMA textbook ─────────────────────────────────────────────────────────────

AIMA_URL = "https://aima.cs.berkeley.edu/"
AIMA_FOLDER_PREFIX = "5_AIMA"          # subfolders will be 5_AIMA_chapter1 etc.
