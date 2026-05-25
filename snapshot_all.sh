#!/bin/bash
# Take Qdrant snapshots for all three active collections.
# Snapshots are saved to snapshots/ directory.
# Usage: ./snapshot_all.sh

cd "$(dirname "$0")"

uv run paper_pipeline/backup_collection.py --collection videotranscribe_2026_05_05 --output-dir snapshots
uv run paper_pipeline/backup_collection.py --collection paper_database --output-dir snapshots
uv run paper_pipeline/backup_collection.py --collection paper_citations --output-dir snapshots
