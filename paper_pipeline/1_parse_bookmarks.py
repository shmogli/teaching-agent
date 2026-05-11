"""
Step 1: Parse Chrome bookmarks HTML and extract URLs from
        EssentialReadingResearchPapers subfolders.

Usage:
    python 1_parse_bookmarks.py
    python 1_parse_bookmarks.py --bookmarks /path/to/bookmarks.html
    python 1_parse_bookmarks.py --output extracted_urls.json

Output:
    extracted_urls.json — dict of { folder_name: [ {title, url} ] }
"""

import json
import argparse
from html.parser import HTMLParser
from pathlib import Path


TARGET_FOLDER = "EssentialReadingResearchPapers"


class BookmarkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.folder_stack = []
        self.current_url = None
        self.current_title = None
        self.in_target = False
        self.results = {}
        self._pending_folder = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "h3":
            self._pending_folder = True
        if tag == "a":
            self.current_url = attrs.get("href", "")
            self.current_title = None

    def handle_endtag(self, tag):
        if tag == "dl" and self.folder_stack:
            removed = self.folder_stack.pop()
            if removed == TARGET_FOLDER:
                self.in_target = False

    def handle_data(self, data):
        data = data.strip()
        if not data:
            return

        if self._pending_folder:
            self._pending_folder = False
            self.folder_stack.append(data)
            if data == TARGET_FOLDER:
                self.in_target = True
            return

        if self.current_url is not None:
            self.current_title = data
            if self.in_target and self.folder_stack:
                # Current folder is the last item on stack that isn't the parent
                folder = self.folder_stack[-1]
                if folder == TARGET_FOLDER:
                    folder = "_root"
                if folder not in self.results:
                    self.results[folder] = []
                self.results[folder].append({
                    "title": self.current_title,
                    "url": self.current_url,
                })
            self.current_url = None
            self.current_title = None


def main():
    parser = argparse.ArgumentParser(description="Parse Chrome bookmarks for research papers.")
    parser.add_argument(
        "--bookmarks",
        default="/Users/shilpasarode/SupportVector/TeachingAgent/bookmarks_5_7_26.html",
        help="Path to exported Chrome bookmarks HTML file.",
    )
    parser.add_argument(
        "--output",
        default="/Users/shilpasarode/SupportVector/TeachingAgent/paper_pipeline/extracted_urls.json",
        help="Output JSON file path.",
    )
    args = parser.parse_args()

    bookmarks_path = Path(args.bookmarks)
    if not bookmarks_path.exists():
        print(f"ERROR: Bookmarks file not found: {bookmarks_path}")
        return

    print(f"Parsing: {bookmarks_path}")
    with open(bookmarks_path, encoding="utf-8") as f:
        content = f.read()

    bp = BookmarkParser()
    bp.feed(content)

    results = bp.results
    total = sum(len(v) for v in results.values())

    print(f"\nFound {len(results)} folders with {total} total links:\n")
    for folder, links in results.items():
        print(f"  [{len(links):2d} links] {folder}")
        for link in links:
            print(f"            - {link['title'][:60]}")
            print(f"              {link['url'][:80]}")

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"\nSaved to: {args.output}")


if __name__ == "__main__":
    main()
