#!/usr/bin/env python3
"""
Auto-populate gold_chunk_ids in examples.yaml by searching Qdrant.

Unlike populate_training_data.py, this runs non-interactively:
- Retrieves top 5 chunks for each query with empty gold_chunk_ids
- Automatically accepts and saves them
- No user prompts

Usage:
    uv run python scripts/auto_populate_training_data.py
"""

import sys
from pathlib import Path
import yaml

# Add project root to path
repo_root = Path(__file__).parent.parent
sys.path.insert(0, str(repo_root))

from src.agent.tools.lecture_retriever.qdrant_retriever import retrieve

EXAMPLES_PATH = Path(repo_root) / "src/agent/dspy/data/examples.yaml"


def auto_populate_gold_chunks():
    """Load examples, retrieve chunks, and populate gold_chunk_ids for empty ones."""
    with open(EXAMPLES_PATH) as f:
        examples = yaml.safe_load(f)

    print("=" * 80)
    print("Auto-Populate Training Data")
    print("=" * 80)
    print(f"\nLoaded {len(examples)} examples from {EXAMPLES_PATH}\n")

    updated_count = 0
    for idx, example in enumerate(examples, 1):
        query = example["query"]

        # Skip if already populated
        if example.get("gold_chunk_ids") and len(example["gold_chunk_ids"]) > 0:
            print(f"[{idx}/{len(examples)}] ✓ Already populated: {query}")
            continue

        print(f"[{idx}/{len(examples)}] Populating: {query}")

        try:
            results = retrieve(query, top_k=5)
            chunk_ids = [r.chunk.chunk_id for r in results]

            if chunk_ids:
                example["gold_chunk_ids"] = chunk_ids
                updated_count += 1
                print(f"   ✓ Added {len(chunk_ids)} chunks: {chunk_ids}")
            else:
                print(f"   ⚠ No chunks retrieved")

        except Exception as e:
            print(f"   ✗ Retrieval failed: {e}")

    if updated_count > 0:
        print("\n" + "=" * 80)
        print(f"Saving updated examples.yaml ({updated_count} new entries populated)...")
        with open(EXAMPLES_PATH, "w") as f:
            yaml.dump(examples, f, default_flow_style=False, allow_unicode=True)
        print(f"✓ Saved to {EXAMPLES_PATH}")
        print(f"\n✓ Now run: uv run python scripts/optimize_decomposer.py")
    else:
        print("\n" + "=" * 80)
        print("No new entries to populate.")


if __name__ == "__main__":
    try:
        auto_populate_gold_chunks()
    except KeyboardInterrupt:
        print("\n\nAborted.")
        sys.exit(1)
