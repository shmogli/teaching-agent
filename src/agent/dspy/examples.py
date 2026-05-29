import logging
from pathlib import Path
import yaml
import dspy

logger = logging.getLogger(__name__)

EXAMPLES_PATH = Path(__file__).parent / "data/examples.yaml"


def load_examples() -> list[dspy.Example]:
    """Load training examples from YAML and convert to dspy.Example objects."""
    if not EXAMPLES_PATH.exists():
        logger.warning("Examples file not found at %s", EXAMPLES_PATH)
        return []

    with open(EXAMPLES_PATH) as f:
        raw = yaml.safe_load(f)

    if not raw:
        return []

    examples = []
    for ex in raw:
        example = dspy.Example(
            query=ex["query"],
            subqueries=ex["subqueries"],
            tool_hints=ex["tool_hints"],
            gold_chunk_ids=ex.get("gold_chunk_ids", []),
            # RLVR fields
            gold_tools=ex.get("gold_tools", []),
            query_type=ex.get("query_type"),
            difficulty=ex.get("difficulty"),
            requires_papers=ex.get("requires_papers", False),
            requires_visualization=ex.get("requires_visualization", False),
        ).with_inputs("query")
        examples.append(example)

    logger.info("Loaded %d examples from %s", len(examples), EXAMPLES_PATH)
    return examples
