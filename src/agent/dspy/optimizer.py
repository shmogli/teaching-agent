import logging
from pathlib import Path
import dspy
from dspy.teleprompt import MIPROv2

from src.agent.dspy.lm_config import configure_dspy_lm
from src.agent.dspy.examples import load_examples
from src.agent.dspy.signatures import QueryDecomposerSignature
from src.agent.dspy.tool_router import ToolRouterSignature
from src.agent.tools.lecture_retriever.qdrant_retriever import retrieve

logger = logging.getLogger(__name__)

OPTIMIZED_PATH = Path(__file__).parent / "data/optimized_decomposer.json"
OPTIMIZED_ROUTER_PATH = Path(__file__).parent / "data/optimized_tool_router.json"


def retrieval_accuracy(example: dspy.Example, pred, trace=None) -> float:
    """
    Measure retrieval accuracy: % of gold_chunk_ids retrieved across all subqueries.

    This metric evaluates how well the decomposed subqueries help retrieve
    the relevant lecture chunks (ground truth).

    Returns: 0-1 score (recall-style: hits / total gold chunks)
    """
    if not example.gold_chunk_ids:
        return 0.0

    retrieved_ids = set()
    for sq in pred.subqueries:
        try:
            results = retrieve(sq, top_k=5)
            retrieved_ids.update(r.chunk.chunk_id for r in results)
        except Exception as e:
            logger.warning("Retrieval failed for subquery '%s': %s", sq, e)
            continue

    gold_ids = set(example.gold_chunk_ids)
    hits = len(retrieved_ids & gold_ids)
    score = hits / len(gold_ids)
    logger.debug("Query: %s -> retrieved %d/%d gold chunks (%.1f%%)", example.query, hits, len(gold_ids), score * 100)
    return score


def tool_selection_accuracy(example: dspy.Example, pred, trace=None) -> float:
    """
    Measure tool selection accuracy: % of gold_tools correctly predicted.

    This metric evaluates how well the router selects the best tools for a query.
    Implements recall: correctly_predicted_tools / total_gold_tools.

    Returns: 0-1 score
    """
    if not hasattr(example, 'gold_tools') or not example.gold_tools:
        return 0.0

    gold_tools = set(example.gold_tools)
    predicted_tools = set(pred.predicted_tools) if hasattr(pred, 'predicted_tools') else set()

    if not predicted_tools:
        return 0.0

    # Recall: how many gold tools did we predict?
    hits = len(predicted_tools & gold_tools)
    score = hits / len(gold_tools) if gold_tools else 0.0

    logger.debug(
        "Query: %s -> predicted %s, gold %s (%.1f%%)",
        example.query, predicted_tools, gold_tools, score * 100
    )
    return score


def run_optimization(save_path: str | None = None) -> dict:
    """
    Run MIPROv2 optimizer on the decomposer module.

    Trains on 80% of examples with gold_chunk_ids populated,
    tests on 20%, and measures baseline vs optimized delta.

    Returns: {"baseline": float, "optimized": float, "delta": float}
    """
    if save_path is None:
        save_path = str(OPTIMIZED_PATH)

    logger.info("Starting DSPy MIPROv2 optimization...")
    configure_dspy_lm()

    all_examples = load_examples()
    labelled = [e for e in all_examples if e.gold_chunk_ids]

    if not labelled:
        logger.error("No examples with gold_chunk_ids populated. Populate examples.yaml first.")
        return {"baseline": 0, "optimized": 0, "delta": 0}

    # Split 80/20
    split_idx = int(len(labelled) * 0.8)
    train = labelled[:split_idx]
    test = labelled[split_idx:]

    logger.info("Training on %d examples, testing on %d", len(train), len(test))

    # Create baseline and optimize
    baseline_module = dspy.ChainOfThought(QueryDecomposerSignature)
    # Use auto="light" for faster optimization (auto=None requires explicit num_candidates/num_trials)
    optimizer = MIPROv2(metric=retrieval_accuracy, num_threads=2, verbose=True, auto="light")
    optimized_module = optimizer.compile(baseline_module, trainset=train)

    # Save optimized module
    optimized_module.save(save_path)
    logger.info("Saved optimized decomposer to %s", save_path)

    # Measure delta
    if not test:
        logger.warning("No test examples, skipping delta measurement")
        return {"baseline": 0, "optimized": 0, "delta": 0}

    baseline_scores = [retrieval_accuracy(e, baseline_module(query=e.query)) for e in test]
    baseline_score = sum(baseline_scores) / len(baseline_scores) if baseline_scores else 0.0

    optimized_scores = [retrieval_accuracy(e, optimized_module(query=e.query)) for e in test]
    opt_score = sum(optimized_scores) / len(optimized_scores) if optimized_scores else 0.0

    delta = opt_score - baseline_score

    logger.info("=" * 60)
    logger.info("OPTIMIZATION RESULTS")
    logger.info("=" * 60)
    logger.info("Baseline:  %.2f%%", baseline_score * 100)
    logger.info("Optimized: %.2f%%", opt_score * 100)
    logger.info("Delta:     +%.2f%%", delta * 100)
    logger.info("=" * 60)

    return {"baseline": baseline_score, "optimized": opt_score, "delta": delta}


def run_tool_router_optimization(save_path: str | None = None) -> dict:
    """
    Run MIPROv2 optimizer on the tool router module.

    Trains on 80% of examples with gold_tools populated,
    tests on 20%, and measures baseline vs optimized delta.

    Returns: {"baseline": float, "optimized": float, "delta": float}
    """
    if save_path is None:
        save_path = str(OPTIMIZED_ROUTER_PATH)

    logger.info("Starting Tool Router MIPROv2 optimization...")
    configure_dspy_lm()

    all_examples = load_examples()
    # Filter to examples with gold_tools and query_type/difficulty
    labelled = [
        e for e in all_examples
        if hasattr(e, 'gold_tools') and e.gold_tools
        and hasattr(e, 'query_type') and e.query_type
        and hasattr(e, 'difficulty') and e.difficulty
    ]

    if not labelled:
        logger.error("No examples with gold_tools, query_type, and difficulty. Populate examples.yaml first.")
        return {"baseline": 0, "optimized": 0, "delta": 0}

    # Split 80/20
    split_idx = int(len(labelled) * 0.8)
    train = labelled[:split_idx]
    test = labelled[split_idx:]

    logger.info("Training tool router on %d examples, testing on %d", len(train), len(test))

    # Create baseline and optimize
    baseline_router = dspy.ChainOfThought(ToolRouterSignature)
    optimizer = MIPROv2(metric=tool_selection_accuracy, num_threads=2, verbose=True, auto="light")
    optimized_router = optimizer.compile(baseline_router, trainset=train)

    # Save optimized router
    optimized_router.save(save_path)
    logger.info("Saved optimized tool router to %s", save_path)

    # Measure delta
    if not test:
        logger.warning("No test examples, skipping delta measurement")
        return {"baseline": 0, "optimized": 0, "delta": 0}

    baseline_scores = [
        tool_selection_accuracy(e, baseline_router(
            query=e.query,
            query_type=e.query_type,
            difficulty=e.difficulty
        ))
        for e in test
    ]
    baseline_score = sum(baseline_scores) / len(baseline_scores) if baseline_scores else 0.0

    optimized_scores = [
        tool_selection_accuracy(e, optimized_router(
            query=e.query,
            query_type=e.query_type,
            difficulty=e.difficulty
        ))
        for e in test
    ]
    opt_score = sum(optimized_scores) / len(optimized_scores) if optimized_scores else 0.0

    delta = opt_score - baseline_score

    logger.info("=" * 60)
    logger.info("TOOL ROUTER OPTIMIZATION RESULTS")
    logger.info("=" * 60)
    logger.info("Baseline:  %.2f%%", baseline_score * 100)
    logger.info("Optimized: %.2f%%", opt_score * 100)
    logger.info("Delta:     +%.2f%%", delta * 100)
    logger.info("=" * 60)

    return {"baseline": baseline_score, "optimized": opt_score, "delta": delta}


if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    results = run_optimization()
    sys.exit(0 if results["delta"] >= 0 else 1)
