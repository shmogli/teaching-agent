#!/usr/bin/env python3
"""
Evaluate baseline system performance on test queries.

Usage:
    uv run python scripts/evaluate_baseline.py

Output:
    - evaluation/baseline_results.json — Raw results
    - evaluation/baseline_summary.txt — Human-readable summary
    - evaluation/baseline_report.csv — Spreadsheet-friendly format
"""

import sys
import json
import time
import asyncio
from pathlib import Path
from datetime import datetime
import yaml

# Add project root to path
repo_root = Path(__file__).parent.parent
sys.path.insert(0, str(repo_root))

from src.agent.orchestrator.pipeline import run_query

QUERIES_PATH = Path(repo_root) / "evaluation" / "test_queries.yaml"
RESULTS_DIR = Path(repo_root) / "evaluation" / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

TIMESTAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
RESULTS_FILE = RESULTS_DIR / f"baseline_{TIMESTAMP}.json"
SUMMARY_FILE = RESULTS_DIR / f"baseline_{TIMESTAMP}_summary.txt"
CSV_FILE = RESULTS_DIR / f"baseline_{TIMESTAMP}.csv"


def load_test_queries() -> list[dict]:
    """Load test queries from YAML."""
    if not QUERIES_PATH.exists():
        print(f"❌ Test queries not found at {QUERIES_PATH}")
        return []

    with open(QUERIES_PATH) as f:
        queries = yaml.safe_load(f)

    print(f"✓ Loaded {len(queries)} test queries")
    return queries


def extract_metrics(agent_output, response_time: float) -> dict:
    """Extract metrics from AgentOutput."""
    metrics = {
        "response_time_ms": int(response_time * 1000),
        "num_citations": len(agent_output.get("citations", [])) if agent_output else 0,
        "num_visualizations": len(agent_output.get("visualizations", [])) if agent_output else 0,
        "num_follow_up_questions": len(agent_output.get("followUpQuestions", [])) if agent_output else 0,
        "has_summary": bool(agent_output.get("summary")) if agent_output else False,
        "keywords": agent_output.get("keywords", []) if agent_output else [],
    }

    # Count unique videos in citations
    if agent_output and "citations" in agent_output:
        unique_videos = set()
        for cit in agent_output["citations"]:
            if "title" in cit:
                # Extract "Week X, Video Y" from title
                title = cit["title"]
                if "Week" in title and "Video" in title:
                    # Extract week and video numbers
                    parts = title.split(",")
                    unique_videos.add(title.split("·")[0].strip())  # Use full "Week X, Video Y"
        metrics["num_unique_videos"] = len(unique_videos)

    return metrics


async def evaluate_query(query_id: str, query_text: str) -> dict:
    """Evaluate a single query."""
    start_time = time.time()

    try:
        chat_turn = await run_query(query_text)
        response_time = time.time() - start_time

        agent_output = chat_turn.agentOutput.__dict__ if hasattr(chat_turn, 'agentOutput') else {}

        result = {
            "query_id": query_id,
            "query": query_text,
            "status": "success",
            "metrics": extract_metrics(agent_output, response_time),
            "error": None,
        }
    except Exception as e:
        response_time = time.time() - start_time
        result = {
            "query_id": query_id,
            "query": query_text,
            "status": "error",
            "metrics": {"response_time_ms": int(response_time * 1000)},
            "error": str(e),
        }

    return result


async def evaluate_all(queries: list[dict]) -> list[dict]:
    """Evaluate all queries sequentially."""
    results = []

    print(f"\n{'='*80}")
    print("BASELINE EVALUATION")
    print(f"{'='*80}\n")

    for i, q in enumerate(queries, 1):
        query_id = q["id"]
        query_text = q["query"]
        difficulty = q.get("difficulty", "unknown")

        print(f"[{i}/{len(queries)}] {query_id} ({difficulty})")
        print(f"    Query: {query_text[:70]}...")

        result = await evaluate_query(query_id, query_text)
        results.append(result)

        # Print result summary
        if result["status"] == "success":
            metrics = result["metrics"]
            print(f"    ✓ Success ({metrics['response_time_ms']}ms)")
            print(f"      Citations: {metrics['num_citations']}, "
                  f"Videos: {metrics.get('num_unique_videos', 'N/A')}, "
                  f"Follow-ups: {metrics['num_follow_up_questions']}")
        else:
            print(f"    ✗ Error: {result['error']}")
        print()

    return results


def save_results(results: list[dict]):
    """Save results to multiple formats."""
    # JSON
    with open(RESULTS_FILE, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\n✓ Results saved to {RESULTS_FILE}")

    # Summary
    successful = [r for r in results if r["status"] == "success"]
    failed = [r for r in results if r["status"] == "error"]

    with open(SUMMARY_FILE, "w") as f:
        f.write("BASELINE EVALUATION SUMMARY\n")
        f.write("=" * 80 + "\n\n")
        f.write(f"Date: {datetime.now().isoformat()}\n")
        f.write(f"Total queries: {len(results)}\n")
        f.write(f"Successful: {len(successful)}\n")
        f.write(f"Failed: {len(failed)}\n\n")

        # Aggregate metrics
        if successful:
            avg_response_time = sum(r["metrics"]["response_time_ms"] for r in successful) / len(successful)
            avg_citations = sum(r["metrics"]["num_citations"] for r in successful) / len(successful)
            avg_videos = sum(r["metrics"].get("num_unique_videos", 0) for r in successful) / len(successful)

            f.write("AVERAGE METRICS\n")
            f.write("-" * 80 + "\n")
            f.write(f"Response time: {avg_response_time:.0f}ms\n")
            f.write(f"Citations per query: {avg_citations:.1f}\n")
            f.write(f"Unique videos per query: {avg_videos:.1f}\n\n")

        if failed:
            f.write("FAILED QUERIES\n")
            f.write("-" * 80 + "\n")
            for r in failed:
                f.write(f"{r['query_id']}: {r['error']}\n")

    print(f"✓ Summary saved to {SUMMARY_FILE}")

    # CSV
    import csv
    with open(CSV_FILE, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "query_id", "status", "response_time_ms", "num_citations",
            "num_unique_videos", "num_visualizations", "num_follow_up_questions", "error"
        ])
        writer.writeheader()
        for r in results:
            row = {
                "query_id": r["query_id"],
                "status": r["status"],
                "response_time_ms": r["metrics"].get("response_time_ms", ""),
                "num_citations": r["metrics"].get("num_citations", ""),
                "num_unique_videos": r["metrics"].get("num_unique_videos", ""),
                "num_visualizations": r["metrics"].get("num_visualizations", ""),
                "num_follow_up_questions": r["metrics"].get("num_follow_up_questions", ""),
                "error": r.get("error", ""),
            }
            writer.writerow(row)

    print(f"✓ CSV saved to {CSV_FILE}")


async def main():
    queries = load_test_queries()
    if not queries:
        sys.exit(1)

    results = await evaluate_all(queries)
    save_results(results)

    print(f"\n{'='*80}")
    print("EVALUATION COMPLETE")
    print(f"{'='*80}\n")
    print("Next steps:")
    print("1. Review baseline_summary.txt for overview")
    print("2. Open baseline_*.csv in Excel for detailed analysis")
    print("3. Manually score ~5 queries (see evaluation/manual_scoring_template.yaml)")
    print("4. After implementing RLVR, run this script again and compare results\n")


if __name__ == "__main__":
    asyncio.run(main())
