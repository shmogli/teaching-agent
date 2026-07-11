#!/usr/bin/env python
"""Evaluate RLVR (tool routing) performance on test queries."""

import json
import logging
import sys
from pathlib import Path
from datetime import datetime

# Add repo root to path
repo_root = Path(__file__).parent.parent
sys.path.insert(0, str(repo_root))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)

from src.agent.dspy.tool_router import ToolRouter
from src.agent.dspy.examples import load_examples


def evaluate_tool_router() -> dict:
    """
    Evaluate tool router on all labeled examples.
    Measure: tool selection accuracy (% of gold_tools correctly predicted).
    """
    examples = load_examples()
    labelled = [
        e for e in examples
        if hasattr(e, 'gold_tools') and e.gold_tools
        and hasattr(e, 'query_type') and e.query_type
        and hasattr(e, 'difficulty') and e.difficulty
    ]

    if not labelled:
        logger.error("No labeled examples found")
        return {"total": 0, "correct": 0, "accuracy": 0.0, "results": []}

    results = []
    correct = 0

    for i, ex in enumerate(labelled, 1):
        predicted = set(ToolRouter.select_tools(
            query=ex.query,
            query_type=ex.query_type,
            difficulty=ex.difficulty
        ))
        gold = set(ex.gold_tools)

        # Recall: how many gold tools did we predict?
        hits = len(predicted & gold)
        accuracy = hits / len(gold) if gold else 0.0
        is_correct = accuracy == 1.0

        if is_correct:
            correct += 1

        results.append({
            "query_id": f"q{i:03d}",
            "query": ex.query,
            "query_type": ex.query_type,
            "difficulty": ex.difficulty,
            "predicted_tools": sorted(list(predicted)),
            "gold_tools": sorted(list(ex.gold_tools)),
            "accuracy": accuracy,
            "correct": is_correct,
        })

        if i <= 5 or is_correct is False:
            logger.info(
                "Query %d: predicted %s, gold %s → %.1f%% %s",
                i, predicted, gold, accuracy * 100,
                "✓" if is_correct else "✗"
            )

    overall_accuracy = correct / len(labelled) if labelled else 0.0

    return {
        "total": len(labelled),
        "correct": correct,
        "accuracy": overall_accuracy,
        "results": results,
    }


def main():
    """Run evaluation and save results."""
    print("\n" + "=" * 70)
    print("RLVR Evaluation: Tool Router Accuracy")
    print("=" * 70 + "\n")

    evaluation = evaluate_tool_router()

    print(f"Total examples: {evaluation['total']}")
    print(f"Correct predictions: {evaluation['correct']}")
    print(f"Overall accuracy: {evaluation['accuracy']:.2%}\n")

    # Save results
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    results_dir = repo_root / "evaluation" / "results"
    results_dir.mkdir(parents=True, exist_ok=True)

    json_file = results_dir / f"rlvr_evaluation_{timestamp}.json"
    with open(json_file, "w") as f:
        json.dump(evaluation, f, indent=2)
    logger.info("Saved evaluation results to %s", json_file)

    # Print sample results
    print("=" * 70)
    print("Sample Results (first 5 queries)")
    print("=" * 70)
    for result in evaluation["results"][:5]:
        status = "✓" if result["correct"] else "✗"
        print(f"\n{status} Query: {result['query']}")
        print(f"  Type: {result['query_type']} | Difficulty: {result['difficulty']}")
        print(f"  Predicted: {', '.join(result['predicted_tools'])}")
        print(f"  Gold:      {', '.join(result['gold_tools'])}")
        print(f"  Accuracy:  {result['accuracy']:.1%}")

    print("\n" + "=" * 70)
    return 0 if evaluation["accuracy"] > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
