"""
Step 3: Extract figures and diagrams from all PDFs.

For each PDF:
  - Extracts raster images above MIN_FIGURE_WIDTH/HEIGHT thresholds
  - For pages with vector graphics (arXiv/LaTeX papers) but no raster images,
    renders vector drawing regions as PNG images
  - Extracts captions (text near images) and saves to a JSON manifest
  - Generates a visuals_manifest.json with all figure metadata

Usage:
    uv run python 3_extract_visuals.py
    uv run python 3_extract_visuals.py --folder "1_retrieval-AugmentedGenerationforKnowledge"
    uv run python 3_extract_visuals.py --dry-run
"""

import json
import argparse
import re
from pathlib import Path

import fitz  # PyMuPDF
from PIL import Image
import io

from config import (
    PDFS_DIR,
    VISUALS_DIR,
    MIN_FIGURE_WIDTH_PX,
    MIN_FIGURE_HEIGHT_PX,
    EXTRACT_FIGURES,
)

MANIFEST_FILE = VISUALS_DIR / "visuals_manifest.json"
RENDER_DPI = 150  # resolution for rendering vector figure regions


def extract_caption(page: fitz.Page, bbox: fitz.Rect, margin: float = 50) -> str:
    """Extract text near an image bbox — likely the caption."""
    caption_rect = fitz.Rect(bbox.x0, bbox.y1, bbox.x1, bbox.y1 + margin)
    caption = page.get_text("text", clip=caption_rect).strip()
    if not caption:
        caption_rect = fitz.Rect(bbox.x0, bbox.y0 - margin, bbox.x1, bbox.y0)
        caption = page.get_text("text", clip=caption_rect).strip()
    return re.sub(r"\s+", " ", caption)[:300]


def cluster_drawing_rects(drawings: list, min_w: float, min_h: float) -> list[fitz.Rect]:
    """
    Cluster nearby vector drawing bounding boxes into figure regions.
    Returns list of merged rects that are large enough to be figures.
    """
    if not drawings:
        return []

    rects = []
    for d in drawings:
        r = d.get("rect")
        if r:
            rects.append(fitz.Rect(r))

    if not rects:
        return []

    # Merge overlapping/nearby rects (within 20pt margin)
    merged = []
    used = [False] * len(rects)

    for i, r in enumerate(rects):
        if used[i]:
            continue
        group = fitz.Rect(r)
        used[i] = True
        for j, r2 in enumerate(rects):
            if used[j]:
                continue
            expanded = fitz.Rect(group.x0 - 20, group.y0 - 20,
                                 group.x1 + 20, group.y1 + 20)
            if expanded.intersects(r2):
                group = group | r2
                used[j] = True
        merged.append(group)

    # Filter by minimum size
    return [r for r in merged if r.width >= min_w and r.height >= min_h]


def extract_raster_images(doc: fitz.Document, page: fitz.Page, page_num: int,
                          out_dir: Path, pdf_path: Path, dry_run: bool) -> list[dict]:
    """Extract embedded raster images from a page."""
    figures = []
    for img_idx, img_info in enumerate(page.get_images(full=True)):
        xref = img_info[0]
        try:
            base_image = doc.extract_image(xref)
            img = Image.open(io.BytesIO(base_image["image"]))
            w, h = img.size
            if w < MIN_FIGURE_WIDTH_PX or h < MIN_FIGURE_HEIGHT_PX:
                continue

            img_rects = page.get_image_rects(xref)
            bbox = img_rects[0] if img_rects else fitz.Rect()
            caption = extract_caption(page, bbox)

            fig_name = f"fig_p{page_num:03d}_r{img_idx:02d}.png"
            fig_path = out_dir / fig_name

            if not dry_run:
                out_dir.mkdir(parents=True, exist_ok=True)
                img.save(str(fig_path), "PNG")

            figures.append({
                "pdf": str(pdf_path),
                "pdf_stem": pdf_path.stem,
                "folder": pdf_path.parent.parent.name,
                "page": page_num,
                "index": img_idx,
                "width": w,
                "height": h,
                "type": "raster",
                "saved_as": str(fig_path) if not dry_run else "(dry-run)",
                "caption": caption,
            })
        except Exception:
            continue
    return figures


def extract_vector_figures(page: fitz.Page, page_num: int,
                           out_dir: Path, pdf_path: Path, dry_run: bool) -> list[dict]:
    """Render vector drawing regions on a page as PNG images."""
    figures = []
    drawings = page.get_drawings()
    if not drawings:
        return figures

    clusters = cluster_drawing_rects(
        drawings,
        min_w=MIN_FIGURE_WIDTH_PX * 0.75,
        min_h=MIN_FIGURE_HEIGHT_PX * 0.75,
    )

    scale = RENDER_DPI / 72
    mat = fitz.Matrix(scale, scale)

    for vec_idx, region in enumerate(clusters):
        try:
            # Add padding
            padded = fitz.Rect(
                region.x0 - 5, region.y0 - 5,
                region.x1 + 5, region.y1 + 5
            )
            pix = page.get_pixmap(matrix=mat, clip=padded)
            w, h = pix.width, pix.height

            if w < MIN_FIGURE_WIDTH_PX or h < MIN_FIGURE_HEIGHT_PX:
                continue

            caption = extract_caption(page, region)
            fig_name = f"fig_p{page_num:03d}_v{vec_idx:02d}.png"
            fig_path = out_dir / fig_name

            if not dry_run:
                out_dir.mkdir(parents=True, exist_ok=True)
                pix.save(str(fig_path))

            figures.append({
                "pdf": str(pdf_path),
                "pdf_stem": pdf_path.stem,
                "folder": pdf_path.parent.parent.name,
                "page": page_num,
                "index": vec_idx,
                "width": w,
                "height": h,
                "type": "vector",
                "saved_as": str(fig_path) if not dry_run else "(dry-run)",
                "caption": caption,
            })
        except Exception:
            continue
    return figures


def extract_figures_from_pdf(pdf_path: Path, out_dir: Path, dry_run: bool = False) -> list[dict]:
    """Extract all figures (raster + vector) from a PDF."""
    figures = []
    try:
        doc = fitz.open(str(pdf_path))
    except Exception as e:
        print(f"    [error opening] {pdf_path.name}: {e}")
        return figures

    for page_num, page in enumerate(doc, 1):
        raster = extract_raster_images(doc, page, page_num, out_dir, pdf_path, dry_run)
        figures.extend(raster)

        # For pages with no raster images, try vector extraction
        if not raster:
            vector = extract_vector_figures(page, page_num, out_dir, pdf_path, dry_run)
            figures.extend(vector)

    doc.close()
    return figures


def process_folder(folder_path: Path, dry_run: bool) -> list[dict]:
    all_figures = []
    pdf_files = list(folder_path.glob("pdfs/*.pdf"))

    if not pdf_files:
        print(f"  [no PDFs] {folder_path.name}")
        return []

    for pdf_path in pdf_files:
        out_dir = VISUALS_DIR / folder_path.name / pdf_path.stem
        figures = extract_figures_from_pdf(pdf_path, out_dir, dry_run)
        raster_count = sum(1 for f in figures if f["type"] == "raster")
        vector_count = sum(1 for f in figures if f["type"] == "vector")
        all_figures.extend(figures)
        print(f"  {pdf_path.name}: {len(figures)} figure(s) "
              f"[raster={raster_count}, vector={vector_count}]")

    return all_figures


def main():
    parser = argparse.ArgumentParser(description="Extract figures from PDFs.")
    parser.add_argument("--folder", default=None, help="Process only this folder.")
    parser.add_argument("--dry-run", action="store_true",
                        help="Count figures without saving images.")
    args = parser.parse_args()

    if not EXTRACT_FIGURES:
        print("EXTRACT_FIGURES=False in config.py — skipping.")
        return

    VISUALS_DIR.mkdir(parents=True, exist_ok=True)

    folder_paths = (
        [PDFS_DIR / args.folder] if args.folder
        else [p for p in PDFS_DIR.iterdir() if p.is_dir()]
    )

    all_figures = []
    total_pdfs = 0

    for folder_path in sorted(folder_paths):
        print(f"\n{'='*60}")
        print(f"Folder: {folder_path.name}")
        print(f"{'='*60}")
        figures = process_folder(folder_path, dry_run=args.dry_run)
        all_figures.extend(figures)
        total_pdfs += len(list(folder_path.glob("pdfs/*.pdf")))

    if not args.dry_run:
        MANIFEST_FILE.write_text(
            json.dumps(all_figures, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )

    raster_total = sum(1 for f in all_figures if f["type"] == "raster")
    vector_total = sum(1 for f in all_figures if f["type"] == "vector")

    print(f"\n{'='*60}")
    print(f"Done. {len(all_figures)} figures from {total_pdfs} PDFs")
    print(f"  Raster: {raster_total}  |  Vector: {vector_total}")
    if not args.dry_run:
        print(f"Manifest: {MANIFEST_FILE}")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
