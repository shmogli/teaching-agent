"""Tool Router — DSPy module for selecting best tools for queries."""

import dspy
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class ToolRouterSignature(dspy.Signature):
    """Select the best tools for answering a student's AI/ML question."""

    query: str = dspy.InputField(
        desc="Student's question about AI/ML concepts"
    )
    query_type: str = dspy.InputField(
        desc="Type of question: definition, explanation, or comparison"
    )
    difficulty: str = dspy.InputField(
        desc="Question difficulty: basic, intermediate, or advanced"
    )
    predicted_tools: list[str] = dspy.OutputField(
        desc="Best tools to use from: lecture_retriever, concept_linker, paper_retriever, web_search"
    )
    reasoning: str = dspy.OutputField(
        desc="Why these tools are best for this query"
    )


OPTIMIZED_ROUTER_PATH = Path(__file__).parent / "data/optimized_tool_router.json"


class ToolRouter:
    """Router that predicts best tools for a query."""

    _module = None

    @classmethod
    def _get_module(cls):
        """Lazy load the tool router module."""
        if cls._module is None:
            from src.agent.dspy.lm_config import configure_dspy_lm
            configure_dspy_lm()

            m = dspy.ChainOfThought(ToolRouterSignature)

            if OPTIMIZED_ROUTER_PATH.exists():
                m.load(str(OPTIMIZED_ROUTER_PATH))
                logger.info("Loaded optimized tool router from %s", OPTIMIZED_ROUTER_PATH)
            else:
                logger.info("No optimized tool router found, using baseline ChainOfThought")

            cls._module = m
        return cls._module

    @classmethod
    def select_tools(cls, query: str, query_type: str | None = None, difficulty: str | None = None) -> list[str]:
        """
        Predict best tools for a query.

        Args:
            query: The student's question
            query_type: Type of question (definition, explanation, comparison). Auto-inferred if None.
            difficulty: Difficulty level (basic, intermediate, advanced). Auto-inferred if None.

        Returns:
            List of best tools to use for this query
        """
        # Infer query_type and difficulty if not provided
        if query_type is None:
            query_type = _infer_query_type(query)
        if difficulty is None:
            difficulty = _infer_difficulty(query)

        try:
            result = cls._get_module()(
                query=query,
                query_type=query_type,
                difficulty=difficulty
            )
            tools = result.predicted_tools
            if not isinstance(tools, list):
                tools = [tools] if tools else ["lecture_retriever"]
            return tools
        except Exception as e:
            logger.warning("Tool routing failed, falling back to lecture_retriever: %s", e)
            return ["lecture_retriever"]


def _infer_query_type(query: str) -> str:
    """Infer query type from keywords in the question."""
    query_lower = query.lower()

    # Comparison keywords
    if any(kw in query_lower for kw in ["compare", "difference between", "vs", "versus", "contrast", "similarities", "distinguish"]):
        return "comparison"

    # Definition keywords
    if any(kw in query_lower for kw in ["what is", "define", "meaning of", "explain what"]):
        return "definition"

    # Default to explanation
    return "explanation"


def _infer_difficulty(query: str) -> str:
    """Infer difficulty from query length and keywords."""
    query_lower = query.lower()

    # Advanced keywords
    if any(kw in query_lower for kw in ["implement", "architecture", "design", "trade-off", "scalability", "optimization", "advanced"]):
        return "advanced"

    # Basic keywords
    if any(kw in query_lower for kw in ["what is", "explain", "how", "basic", "simple", "fundamentals"]):
        if len(query.split()) < 15:  # Short and simple
            return "basic"

    # Default to intermediate
    return "intermediate"
