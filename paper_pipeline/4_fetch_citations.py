"""
Step 4: Fetch citation metadata from Semantic Scholar API for all papers.

For each paper folder:
  - Detects arXiv IDs and DOIs from PDF filenames and extracted URLs
  - Queries Semantic Scholar API for: title, authors, year, citation count,
    references (papers this paper cites), citations (papers that cite this paper)
  - Saves a citations.json with full citation graph
  - Saves a paper_citations Qdrant collection with relationships

Usage:
    uv run python 4_fetch_citations.py
    uv run python 4_fetch_citations.py --dry-run
    uv run python 4_fetch_citations.py --folder "1_retrieval-AugmentedGenerationforKnowledge"
"""

import json
import time
import re
import argparse
from pathlib import Path

import requests

from config import (
    EXTRACTED_URLS_FILE,
    PDFS_DIR,
    CITATIONS_FILE,
    SEMANTIC_SCHOLAR_API,
    SEMANTIC_SCHOLAR_API_KEY,
)

HEADERS = {"User-Agent": "paper-pipeline-research/1.0"}
if SEMANTIC_SCHOLAR_API_KEY:
    HEADERS["x-api-key"] = SEMANTIC_SCHOLAR_API_KEY

FIELDS = "title,authors,year,citationCount,references.title,references.authors,references.year,references.externalIds,citations.title,citations.authors,citations.year,citations.externalIds,externalIds,abstract"

RATE_LIMIT_DELAY = 5.0  # seconds between API calls (free tier limit)

# Manual IDs for papers where arXiv/DOI can't be auto-detected from bookmark URLs
MANUAL_IDS = {
    "6_GoogleFloodForcasting": [
        ("doi", "10.5194/hess-26-4013-2022"),
        ("doi", "10.1038/s41586-024-07145-1"),
    ],
    "o2_GenderShades": [
        ("title", "Gender Shades: Intersectional Accuracy Disparities in Commercial Gender Classification"),
    ],
    "o4_GenerativeAgents": [
        ("arxiv", "2304.03442"),
    ],
}

# Folders to skip (no paper to fetch citations for)
SKIP_FOLDERS = {"_root", "References&Citation", "ReferencesAndCItition",
                "5_Artificial Intelligence: A Modern Approach"}


# ── ID extraction ─────────────────────────────────────────────────────────────

def extract_arxiv_id(text: str) -> str | None:
    """Extract arXiv ID from URL or filename."""
    match = re.search(r"(\d{4}\.\d{4,5}(v\d+)?)", text)
    return match.group(1) if match else None


def extract_doi(text: str) -> str | None:
    """Extract DOI from URL."""
    match = re.search(r"10\.\d{4,}/[^\s\"'>]+", text)
    return match.group(0).rstrip(".,)") if match else None


def get_paper_ids_for_folder(folder_name: str, urls: list[dict]) -> list[tuple[str, str]]:
    """
    Return list of (id_type, id_value) tuples for a folder.
    Merges auto-detected IDs with manual overrides. Deduplicates by base ID.
    """
    ids = []
    seen = set()  # stores base IDs (version stripped)

    for link in urls:
        url = link.get("url", "")
        title = link.get("title", "")

        arxiv_id = extract_arxiv_id(url) or extract_arxiv_id(title)
        if arxiv_id:
            base_id = re.sub(r"v\d+$", "", arxiv_id)  # strip version suffix
            if base_id not in seen:
                ids.append(("arxiv", base_id))
                seen.add(base_id)
            continue

        doi = extract_doi(url)
        if doi and doi not in seen:
            ids.append(("doi", doi))
            seen.add(doi)

    # Add manual IDs if not already found
    for id_type, id_value in MANUAL_IDS.get(folder_name, []):
        base = re.sub(r"v\d+$", "", id_value)
        if base not in seen:
            ids.append((id_type, id_value))
            seen.add(base)

    return ids


# ── Semantic Scholar API ──────────────────────────────────────────────────────

def fetch_paper(id_type: str, id_value: str) -> dict | None:
    """Fetch paper metadata from Semantic Scholar."""
    if id_type == "arxiv":
        paper_id = f"ARXIV:{id_value.split('v')[0]}"
        url = f"{SEMANTIC_SCHOLAR_API}/paper/{paper_id}"
        params = {"fields": FIELDS}
    elif id_type == "doi":
        paper_id = f"DOI:{id_value}"
        url = f"{SEMANTIC_SCHOLAR_API}/paper/{paper_id}"
        params = {"fields": FIELDS}
    elif id_type == "title":
        # Search by title
        url = f"{SEMANTIC_SCHOLAR_API}/paper/search"
        params = {"query": id_value, "fields": FIELDS, "limit": 1}
        paper_id = f"title:{id_value[:40]}"
    else:
        return None

    try:
        resp = requests.get(url, headers=HEADERS, params=params, timeout=15)
        if resp.status_code == 200:
            data = resp.json()
            # Title search returns {"data": [...]}
            if id_type == "title":
                results = data.get("data", [])
                return results[0] if results else None
            return data
        elif resp.status_code == 404:
            print(f"    [not found] {paper_id}")
        elif resp.status_code == 429:
            for wait in [15, 30, 60]:
                print(f"    [rate limit] waiting {wait}s...")
                time.sleep(wait)
                resp = requests.get(url, headers=HEADERS, params=params, timeout=15)
                if resp.status_code == 200:
                    data = resp.json()
                    if id_type == "title":
                        results = data.get("data", [])
                        return results[0] if results else None
                    return data
                if resp.status_code != 429:
                    break
        else:
            print(f"    [error {resp.status_code}] {paper_id}")
    except Exception as e:
        print(f"    [exception] {e}: {paper_id}")

    return None


def format_paper_record(raw: dict, folder: str, id_type: str, id_value: str) -> dict:
    """Format Semantic Scholar response into our schema."""
    authors = [a.get("name", "") for a in raw.get("authors", [])]
    ext_ids = raw.get("externalIds", {})

    references = []
    for ref in (raw.get("references") or []):
        ref_ids = ref.get("externalIds") or {}
        references.append({
            "title": ref.get("title", ""),
            "authors": [a.get("name", "") for a in (ref.get("authors") or [])],
            "year": ref.get("year"),
            "arxiv_id": ref_ids.get("ArXiv"),
            "doi": ref_ids.get("DOI"),
        })

    cited_by = []
    for cit in (raw.get("citations") or []):
        cit_ids = cit.get("externalIds") or {}
        cited_by.append({
            "title": cit.get("title", ""),
            "authors": [a.get("name", "") for a in (cit.get("authors") or [])],
            "year": cit.get("year"),
            "arxiv_id": cit_ids.get("ArXiv"),
            "doi": cit_ids.get("DOI"),
        })

    return {
        "folder": folder,
        "id_type": id_type,
        "id_value": id_value,
        "semantic_scholar_id": raw.get("paperId", ""),
        "title": raw.get("title", ""),
        "abstract": raw.get("abstract", ""),
        "authors": authors,
        "year": raw.get("year"),
        "citation_count": raw.get("citationCount", 0),
        "arxiv_id": ext_ids.get("ArXiv"),
        "doi": ext_ids.get("DOI"),
        "references": references,
        "cited_by": cited_by,
        "reference_count": len(references),
        "cited_by_count": len(cited_by),
    }


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Fetch citation metadata from Semantic Scholar.")
    parser.add_argument("--folder", default=None, help="Process only this folder.")
    parser.add_argument("--dry-run", action="store_true",
                        help="Show what IDs would be fetched without calling API.")
    args = parser.parse_args()

    with open(EXTRACTED_URLS_FILE, encoding="utf-8") as f:
        url_data = json.load(f)

    folders = {args.folder: url_data[args.folder]} if args.folder else url_data

    # Load existing records to allow resuming interrupted runs
    all_records = []
    if CITATIONS_FILE.exists():
        existing = json.loads(CITATIONS_FILE.read_text(encoding="utf-8"))
        already_fetched = {r["folder"] for r in existing}
        all_records = existing
        print(f"Resuming — {len(existing)} records already saved, skipping: {already_fetched}")
    else:
        already_fetched = set()

    for folder_name, links in folders.items():
        print(f"\n{'='*60}")
        print(f"Folder: {folder_name}")
        print(f"{'='*60}")

        if folder_name in already_fetched and not args.dry_run:
            print(f"  [already fetched] skipping")
            continue

        if folder_name in SKIP_FOLDERS:
            print(f"  [skipped] no citable paper in this folder")
            continue

        paper_ids = get_paper_ids_for_folder(folder_name, links)

        if not paper_ids:
            print(f"  [no IDs found] skipping")
            continue

        for id_type, id_value in paper_ids:
            print(f"  [{id_type}] {id_value}")

            if args.dry_run:
                continue

            raw = fetch_paper(id_type, id_value)
            if not raw:
                continue

            record = format_paper_record(raw, folder_name, id_type, id_value)
            all_records.append(record)

            print(f"    Title: {record['title'][:60]}")
            print(f"    Year: {record['year']}  |  Citations: {record['citation_count']}")
            print(f"    References: {record['reference_count']}  |  Cited by (in response): {record['cited_by_count']}")

            # Save incrementally after each successful fetch
            CITATIONS_FILE.write_text(
                json.dumps(all_records, indent=2, ensure_ascii=False),
                encoding="utf-8"
            )

            time.sleep(RATE_LIMIT_DELAY)

    if not args.dry_run:
        CITATIONS_FILE.write_text(
            json.dumps(all_records, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )
        print(f"\nSaved {len(all_records)} paper records → {CITATIONS_FILE}")

    print(f"\n{'='*60}")
    print(f"Done. {len(all_records)} papers fetched.")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
