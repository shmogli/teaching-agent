#!/usr/bin/env python3
"""
Run the DSPy MIPROv2 optimizer to train a better decomposition prompt.

Usage:
    uv run python scripts/optimize_decomposer.py

Before running:
    1. Populate gold_chunk_ids in src/agent/dspy/data/examples.yaml
       (leave empty [] initially, fill in after manually searching Qdrant)
    2. Need at least 5-10 examples with gold_chunk_ids populated to train

After running:
    - Saves optimized decomposer to src/agent/dspy/data/optimized_decomposer.json
    - Next time you start the agent, it will auto-load the optimized version
"""

import logging
import sys
from pathlib import Path

# Add project root to path
repo_root = Path(__file__).parent.parent
sys.path.insert(0, str(repo_root))

from src.agent.dspy.optimizer import run_optimization

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)

if __name__ == "__main__":
    results = run_optimization()
    sys.exit(0 if results["delta"] >= 0 else 1)
