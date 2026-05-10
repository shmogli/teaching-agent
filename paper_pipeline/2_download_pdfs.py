"""
Step 2: Download PDFs and crawl web pages for all papers in extracted_urls.json.

Handles:
  - file:// links  → copy from local Downloads
  - arxiv.org/abs  → convert to PDF URL and download
  - chrome-extension://... → strip prefix and download real URL
  - sci-hub links  → attempt download
  - nature/pubmed/web pages → crawl up to WEB_CRAWL_DEPTH levels deep
  - Direct PDF links → download directly

Usage:
    uv run python 2_download_pdfs.py
    uv run python 2_download_pdfs.py --urls extracted_urls.json
    uv run python 2_download_pdfs.py --folder 1_retrieval-AugmentedGenerationforKnowledge
"""

import json
import re
import shutil
import time
import argparse
from pathlib import Path
from urllib.parse import urljoin, urlparse
from collections import deque

import requests
from requests.exceptions import RequestException

from config import (
    EXTRACTED_URLS_FILE,
    PDFS_DIR,
    CRAWL_DIR,
    CHROME_EXTENSION_PREFIX,
    DOWNLOADS_DIR,
    WEB_CRAWL_DEPTH,
    WEB_CRAWL_MAX_PAGES_PER_DOMAIN,
    WEB_CRAWL_TIMEOUT_SECONDS,
    WEB_CRAWL_DELAY_SECONDS,
    WEB_CRAWL_SKIP_DOMAINS,
    ARXIV_PDF_BASE,
)

HEADERS = {"User-Agent": "Mozilla/5.0 (research paper pipeline)"}


# ── URL classification ────────────────────────────────────────────────────────

def classify_url(url: str) -> str:
    if url.startswith("file://"):
        return "local"
    if url.startswith(CHROME_EXTENSION_PREFIX):
        return "chrome_ext"
    if "arxiv.org/abs/" in url:
        return "arxiv_abstract"
    if "arxiv.org/pdf/" in url:
        return "arxiv_pdf"
    if url.endswith(".pdf") or "/pdf/" in url.lower():
        return "direct_pdf"
    if "sci-hub" in url:
        return "scihub"
    return "webpage"


def to_arxiv_pdf_url(url: str) -> str:
    arxiv_id = url.split("/abs/")[-1].split("?")[0]
    return f"{ARXIV_PDF_BASE}/{arxiv_id}.pdf"


def strip_chrome_extension(url: str) -> str:
    return url.replace(CHROME_EXTENSION_PREFIX, "")


def local_path(url: str) -> Path:
    path = url.replace("file://", "").replace("%20", " ")
    from urllib.parse import unquote
    return Path(unquote(path))


# ── Downloaders ───────────────────────────────────────────────────────────────

def download_pdf(url: str, dest: Path) -> bool:
    try:
        resp = requests.get(url, headers=HEADERS, timeout=WEB_CRAWL_TIMEOUT_SECONDS, stream=True)
        if resp.status_code == 200 and "pdf" in resp.headers.get("content-type", "").lower():
            dest.write_bytes(resp.content)
            return True
        # Some servers don't set content-type correctly — save anyway if large enough
        if resp.status_code == 200 and len(resp.content) > 10_000:
            dest.write_bytes(resp.content)
            return True
        print(f"    [skip] {resp.status_code} or not PDF: {url[:70]}")
        return False
    except RequestException as e:
        print(f"    [error] {e}: {url[:70]}")
        return False


def copy_local(src: Path, dest: Path) -> bool:
    if src.exists():
        shutil.copy2(src, dest)
        return True
    print(f"    [missing] Local file not found: {src}")
    return False


def crawl_page(url: str, folder_dir: Path, max_depth: int) -> list[str]:
    """
    BFS crawl starting from url up to max_depth levels.
    Saves text content of each page. Returns list of discovered PDF URLs.
    """
    visited = set()
    queue = deque([(url, 0)])
    pdf_urls = []
    domain_counts = {}
    base_domain = urlparse(url).netloc

    while queue:
        current_url, depth = queue.popleft()
        if current_url in visited:
            continue
        visited.add(current_url)

        domain = urlparse(current_url).netloc
        if any(skip in domain for skip in WEB_CRAWL_SKIP_DOMAINS):
            continue
        domain_counts[domain] = domain_counts.get(domain, 0) + 1
        if domain_counts[domain] > WEB_CRAWL_MAX_PAGES_PER_DOMAIN:
            continue

        try:
            time.sleep(WEB_CRAWL_DELAY_SECONDS)
            resp = requests.get(current_url, headers=HEADERS,
                                timeout=WEB_CRAWL_TIMEOUT_SECONDS)
            if resp.status_code != 200:
                continue

            content_type = resp.headers.get("content-type", "")

            # If it's a PDF, save it directly
            if "pdf" in content_type.lower() or current_url.endswith(".pdf"):
                safe_name = re.sub(r"[^\w\-.]", "_", urlparse(current_url).path.split("/")[-1])
                dest = folder_dir / "pdfs" / safe_name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(resp.content)
                pdf_urls.append(current_url)
                print(f"    [pdf-from-crawl] {safe_name}")
                continue

            # Save page text
            text = resp.text
            safe_name = re.sub(r"[^\w\-]", "_", current_url)[:80] + ".txt"
            text_file = folder_dir / "crawled" / safe_name
            text_file.parent.mkdir(parents=True, exist_ok=True)

            # Strip HTML tags for plain text
            clean = re.sub(r"<[^>]+>", " ", text)
            clean = re.sub(r"\s+", " ", clean).strip()
            text_file.write_text(clean, encoding="utf-8")
            print(f"    [crawled] depth={depth} {current_url[:70]}")

            # Find links on the page if we haven't hit max depth
            if depth < max_depth:
                links = re.findall(r'href=["\']([^"\']+)["\']', text)
                for link in links:
                    abs_link = urljoin(current_url, link)
                    parsed = urlparse(abs_link)
                    if parsed.scheme not in ("http", "https"):
                        continue
                    if abs_link not in visited:
                        queue.append((abs_link, depth + 1))

        except RequestException as e:
            print(f"    [crawl-error] {e}: {current_url[:70]}")
            continue

    return pdf_urls


# ── Main ──────────────────────────────────────────────────────────────────────

def process_folder(folder_name: str, links: list[dict], crawl_depth: int):
    folder_dir = PDFS_DIR / folder_name
    (folder_dir / "pdfs").mkdir(parents=True, exist_ok=True)
    (folder_dir / "crawled").mkdir(parents=True, exist_ok=True)

    print(f"\n{'='*60}")
    print(f"Folder: {folder_name} ({len(links)} links)")
    print(f"{'='*60}")

    for link in links:
        title = link["title"]
        url = link["url"]
        kind = classify_url(url)
        print(f"\n  [{kind}] {title[:60]}")

        if kind == "local":
            src = local_path(url)
            dest = folder_dir / "pdfs" / src.name
            ok = copy_local(src, dest)
            print(f"    {'[copied]' if ok else '[failed]'} {src.name}")

        elif kind == "arxiv_abstract":
            pdf_url = to_arxiv_pdf_url(url)
            arxiv_id = url.split("/abs/")[-1].split("?")[0]
            dest = folder_dir / "pdfs" / f"arxiv_{arxiv_id.replace('/', '_')}.pdf"
            ok = download_pdf(pdf_url, dest)
            print(f"    {'[downloaded]' if ok else '[failed]'} {dest.name}")

        elif kind in ("arxiv_pdf", "direct_pdf"):
            name = urlparse(url).path.split("/")[-1] or "paper.pdf"
            dest = folder_dir / "pdfs" / name
            ok = download_pdf(url, dest)
            print(f"    {'[downloaded]' if ok else '[failed]'} {dest.name}")

        elif kind == "chrome_ext":
            real_url = strip_chrome_extension(url)
            name = urlparse(real_url).path.split("/")[-1] or "paper.pdf"
            dest = folder_dir / "pdfs" / name
            ok = download_pdf(real_url, dest)
            print(f"    {'[downloaded]' if ok else '[failed]'} {dest.name}")

        elif kind == "scihub":
            name = re.sub(r"[^\w\-.]", "_", url.split("/")[-1])[:50] + ".pdf"
            dest = folder_dir / "pdfs" / name
            ok = download_pdf(url, dest)
            print(f"    {'[downloaded]' if ok else '[failed]'} {dest.name}")

        elif kind == "webpage":
            discovered = crawl_page(url, folder_dir, crawl_depth)
            print(f"    [webpage crawled] found {len(discovered)} additional PDFs")

        time.sleep(WEB_CRAWL_DELAY_SECONDS)


def main():
    parser = argparse.ArgumentParser(description="Download PDFs and crawl web pages.")
    parser.add_argument("--urls", default=str(EXTRACTED_URLS_FILE),
                        help="Path to extracted_urls.json")
    parser.add_argument("--folder", default=None,
                        help="Process only this folder (default: all)")
    parser.add_argument("--depth", type=int, default=WEB_CRAWL_DEPTH,
                        help=f"Web crawl depth (default: {WEB_CRAWL_DEPTH})")
    args = parser.parse_args()

    with open(args.urls, encoding="utf-8") as f:
        data = json.load(f)

    folders = {args.folder: data[args.folder]} if args.folder else data

    print(f"Processing {len(folders)} folder(s) with crawl depth={args.depth}")

    for folder_name, links in folders.items():
        process_folder(folder_name, links, args.depth)

    print("\n" + "="*60)
    print("Download complete.")
    print(f"PDFs saved to: {PDFS_DIR}")
    print("="*60)


if __name__ == "__main__":
    main()
