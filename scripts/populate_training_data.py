#!/usr/bin/env python3
"""
Helper script to populate gold_chunk_ids in examples.yaml by searching Qdrant.

Usage:
    uv run python scripts/populate_training_data.py

This script:
1. Loads examples.yaml
2. For each example with empty gold_chunk_ids, retrieves relevant chunks from Qdrant
3. Shows you the results
4. Generates a populated examples.yaml that you can review and commit

Instructions:
- Run this script
- Review the suggested chunk IDs for each query
- If the suggestions look good, answer 'y' to update examples.yaml
- Verify the results in src/agent/dspy/data/examples.yaml
"""

import sys
from pathlib import Path
import yaml

# Add project root to path
repo_root = Path(__file__).parent.parent
sys.path.insert(0, str(repo_root))

from src.agent.tools.lecture_retriever.qdrant_retriever import retrieve

EXAMPLES_PATH = Path(repo_root) / "src/agent/dspy/data/examples.yaml"


def populate_gold_chunks():
    """Load examples, retrieve chunks, and populate gold_chunk_ids."""
    with open(EXAMPLES_PATH) as f:
        examples = yaml.safe_load(f)

    print("=" * 80)
    print("DSPy Training Data Population Helper")
    print("=" * 80)
    print(f"\nLoaded {len(examples)} examples from {EXAMPLES_PATH}\n")

    updated = False
    for idx, example in enumerate(examples, 1):
        query = example["query"]

        if example.get("gold_chunk_ids") and len(example["gold_chunk_ids"]) > 0:
            print(f"\n[{idx}/{len(examples)}] ✓ Already populated: {query}")
            print(f"   Chunks: {example['gold_chunk_ids']}")
            continue

        print(f"\n[{idx}/{len(examples)}] Query: {query}")
        print(f"   Subqueries: {example['subqueries']}")

        # Retrieve for the main query
        try:
            results = retrieve(query, top_k=8)
            chunk_ids = [r.chunk.chunk_id for r in results]

            print(f"\n   Retrieved {len(chunk_ids)} chunks:")
            for i, r in enumerate(results, 1):
                c = r.chunk
                print(f"      {i}. {c.chunk_id} | Week {c.week_number} Video {c.video_number}")
                print(f"         Topic: {c.section}")
                print(f"         Text: {c.transcribed_text[:80]}...")

            # Ask user to confirm
            print(f"\n   Suggested gold_chunk_ids: {chunk_ids[:5]}")  # Show top 5
            user_input = input("   Accept these chunks? (y/n/custom): ").strip().lower()

            if user_input == "y":
                example["gold_chunk_ids"] = chunk_ids[:5]  # Use top 5
                updated = True
                print("   ✓ Added chunks")
            elif user_input == "n":
                print("   ✗ Skipped")
            elif user_input.startswith("["):
                # Custom list
                try:
                    custom = eval(user_input)
                    example["gold_chunk_ids"] = custom
                    updated = True
                    print(f"   ✓ Added custom: {custom}")
                except Exception as e:
                    print(f"   ✗ Invalid input: {e}")

        except Exception as e:
            print(f"   ✗ Retrieval failed: {e}")

    if updated:
        print("\n" + "=" * 80)
        print("Saving updated examples.yaml...")
        with open(EXAMPLES_PATH, "w") as f:
            yaml.dump(examples, f, default_flow_style=False, allow_unicode=True)
        print(f"✓ Saved to {EXAMPLES_PATH}")
        print("\nReview the results and run: uv run python scripts/optimize_decomposer.py")
    else:
        print("\n" + "=" * 80)
        print("No changes made.")


if __name__ == "__main__":
    try:
        populate_gold_chunks()
    except KeyboardInterrupt:
        print("\n\nAborted.")
        sys.exit(1)
