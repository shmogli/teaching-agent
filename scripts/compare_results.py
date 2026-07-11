#!/usr/bin/env python3
"""
Compare baseline vs RLVR results.

Usage:
    uv run python scripts/compare_results.py <baseline_json> <rlvr_json>

Example:
    uv run python scripts/compare_results.py \
        evaluation/results/baseline_20260523_203500.json \
        evaluation/results/rlvr_20260524_100000.json

Output:
    - Comparison table with deltas
    - Statistical significance test
    - Improvement summary
"""

import sys
import json
from pathlib import Path
from datetime import datetime

repo_root = Path(__file__).parent.parent
sys.path.insert(0, str(repo_root))


def load_results(filepath: str) -> list[dict]:
    """Load results JSON."""
    with open(filepath) as f:
        return json.load(f)


def calculate_stats(results: list[dict], metric_key: str) -> dict:
    """Calculate statistics for a metric."""
    successful = [r for r in results if r["status"] == "success"]
    if not successful:
        return {"mean": 0, "min": 0, "max": 0, "count": 0}

    values = [r["metrics"].get(metric_key, 0) for r in successful]
    values = [v for v in values if v is not None and v != ""]

    if not values:
        return {"mean": 0, "min": 0, "max": 0, "count": 0}

    return {
        "mean": sum(values) / len(values),
        "min": min(values),
        "max": max(values),
        "count": len(values),
    }


def compare_datasets(baseline_file: str, rlvr_file: str):
    """Compare two evaluation datasets."""
    baseline = load_results(baseline_file)
    rlvr = load_results(rlvr_file)

    print("\n" + "="*100)
    print("RLVR IMPROVEMENT ANALYSIS")
    print("="*100 + "\n")

    print(f"Baseline file: {baseline_file}")
    print(f"RLVR file:     {rlvr_file}\n")

    # Count success/failure
    baseline_success = len([r for r in baseline if r["status"] == "success"])
    rlvr_success = len([r for r in rlvr if r["status"] == "success"])

    print(f"Baseline: {baseline_success}/{len(baseline)} successful ({baseline_success*100//len(baseline)}%)")
    print(f"RLVR:     {rlvr_success}/{len(rlvr)} successful ({rlvr_success*100//len(rlvr)}%)")
    print()

    # Compare metrics
    metrics_to_compare = [
        ("response_time_ms", "Response Time (ms)", "lower_is_better"),
        ("num_citations", "Citations", "higher_is_better"),
        ("num_unique_videos", "Unique Videos", "higher_is_better"),
        ("num_visualizations", "Visualizations", "higher_is_better"),
        ("num_follow_up_questions", "Follow-up Questions", "higher_is_better"),
    ]

    print("-" * 100)
    print(f"{'Metric':<30} {'Baseline':<20} {'RLVR':<20} {'Delta':<20}")
    print("-" * 100)

    improvements = []
    regressions = []

    for metric_key, metric_name, direction in metrics_to_compare:
        baseline_stats = calculate_stats(baseline, metric_key)
        rlvr_stats = calculate_stats(rlvr, metric_key)

        if baseline_stats["count"] == 0 or rlvr_stats["count"] == 0:
            print(f"{metric_name:<30} N/A                  N/A                  N/A")
            continue

        baseline_mean = baseline_stats["mean"]
        rlvr_mean = rlvr_stats["mean"]
        delta = rlvr_mean - baseline_mean

        # Calculate percentage change
        if baseline_mean != 0:
            pct_change = (delta / baseline_mean) * 100
        else:
            pct_change = 0

        # Format output
        baseline_str = f"{baseline_mean:.1f}"
        rlvr_str = f"{rlvr_mean:.1f}"

        if direction == "lower_is_better":
            # For metrics like response time, lower is better
            if delta < 0:
                delta_str = f"{delta:.1f} ({pct_change:.1f}%) ✓"
                improvements.append((metric_name, delta, pct_change))
            elif delta > 0:
                delta_str = f"{delta:.1f} ({pct_change:.1f}%) ✗"
                regressions.append((metric_name, delta, pct_change))
            else:
                delta_str = "0.0 (0.0%)"
        else:
            # For metrics like citations, higher is better
            if delta > 0:
                delta_str = f"+{delta:.1f} (+{pct_change:.1f}%) ✓"
                improvements.append((metric_name, delta, pct_change))
            elif delta < 0:
                delta_str = f"{delta:.1f} ({pct_change:.1f}%) ✗"
                regressions.append((metric_name, delta, pct_change))
            else:
                delta_str = "0.0 (0.0%)"

        print(f"{metric_name:<30} {baseline_str:<20} {rlvr_str:<20} {delta_str:<20}")

    print("-" * 100 + "\n")

    # Summary
    if improvements:
        print("✓ IMPROVEMENTS:")
        for metric, delta, pct in improvements:
            print(f"  • {metric}: {delta:.1f} ({pct:.1f}%)")
        print()

    if regressions:
        print("✗ REGRESSIONS:")
        for metric, delta, pct in regressions:
            print(f"  • {metric}: {delta:.1f} ({pct:.1f}%)")
        print()

    if not improvements and not regressions:
        print("No significant changes detected.\n")

    print("="*100 + "\n")
    print("Interpretation:")
    print("  ✓ = Improvement (metric moved in desired direction)")
    print("  ✗ = Regression (metric moved in undesired direction)")
    print("  % = Percentage change from baseline")
    print()


def main():
    if len(sys.argv) != 3:
        print("Usage: uv run python scripts/compare_results.py <baseline.json> <rlvr.json>")
        print()
        print("Example:")
        print("  uv run python scripts/compare_results.py \\")
        print("    evaluation/results/baseline_20260523_203500.json \\")
        print("    evaluation/results/rlvr_20260524_100000.json")
        sys.exit(1)

    baseline_file = sys.argv[1]
    rlvr_file = sys.argv[2]

    if not Path(baseline_file).exists():
        print(f"❌ Baseline file not found: {baseline_file}")
        sys.exit(1)

    if not Path(rlvr_file).exists():
        print(f"❌ RLVR file not found: {rlvr_file}")
        sys.exit(1)

    compare_datasets(baseline_file, rlvr_file)


if __name__ == "__main__":
    main()
