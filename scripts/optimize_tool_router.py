#!/usr/bin/env python
"""Optimize tool router using MIPROv2."""

import logging
import sys
from pathlib import Path

# Add repo root to path
repo_root = Path(__file__).parent.parent
sys.path.insert(0, str(repo_root))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)

from src.agent.dspy.optimizer import run_tool_router_optimization

if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("RLVR: Tool Router Optimization")
    print("=" * 70 + "\n")

    results = run_tool_router_optimization()

    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"Baseline accuracy:  {results['baseline']:.2%}")
    print(f"Optimized accuracy: {results['optimized']:.2%}")
    print(f"Improvement:        {results['delta']:.2%}")
    print("=" * 70 + "\n")

    if results["delta"] > 0:
        print("✓ Tool router optimized successfully!")
        sys.exit(0)
    elif results["delta"] == 0:
        print("→ No improvement, but router is ready")
        sys.exit(0)
    else:
        print("✗ Tool router optimization had negative delta")
        sys.exit(1)
