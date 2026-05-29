"""
DSPy integration — Pillar 2: Query Decomposition with ChainOfThought + MIPROv2.

QueryDecomposer uses dspy.ChainOfThought to break student questions into
focused sub-queries for more targeted retrieval. Auto-loads optimized prompt
if available (trained via MIPROv2).
"""

import logging
from pathlib import Path
import dspy

from src.agent.dspy.lm_config import configure_dspy_lm

logger = logging.getLogger(__name__)

OPTIMIZED_PATH = Path(__file__).parent / "data/optimized_decomposer.json"


class QueryDecomposerSignature(dspy.Signature):
    """Decompose a student AI question into focused sub-queries for targeted retrieval."""

    query: str = dspy.InputField(desc="Student's original question about AI/ML")
    subqueries: list[str] = dspy.OutputField(
        desc="2-3 focused sub-queries that fully cover the original question"
    )
    reasoning: str = dspy.OutputField(
        desc="Brief explanation: why these sub-queries cover the original question"
    )
    tool_hints: list[str] = dspy.OutputField(
        desc="MCP tools to use: lecture_retriever, concept_linker, paper_retriever, web_search, figure_generator"
    )


class QueryDecomposer:
    """Wraps dspy.ChainOfThought for query decomposition with optional MIPROv2 optimization."""

    _module = None

    @classmethod
    def _get_module(cls):
        """Lazy-load and cache the DSPy module. Load optimized version if available."""
        if cls._module is None:
            try:
                configure_dspy_lm()
                m = dspy.ChainOfThought(QueryDecomposerSignature)

                # Load optimized version if it exists
                if OPTIMIZED_PATH.exists():
                    m.load(str(OPTIMIZED_PATH))
                    logger.info("✓ Loaded optimized decomposer from %s", OPTIMIZED_PATH)
                else:
                    logger.info("✓ Using baseline (non-optimized) decomposer")

                cls._module = m
            except Exception as e:
                logger.error("Failed to initialize DSPy decomposer: %s", e)
                cls._module = None

        return cls._module

    @classmethod
    def decompose(cls, query: str) -> tuple[list[str], list[str]]:
        """
        Decompose a query into sub-queries and tool hints.

        Returns:
            (subqueries: list[str], tool_hints: list[str])

        Falls back to passthrough (single query, lecture_retriever only) on error.
        """
        module = cls._get_module()

        if module is None:
            logger.warning("DSPy module unavailable, falling back to passthrough decomposition")
            return [query], ["lecture_retriever"]

        try:
            result = module(query=query)
            logger.debug("Decomposed query: %s → %d subqueries", query, len(result.subqueries))
            return result.subqueries, result.tool_hints
        except Exception as e:
            logger.warning("DSPy decomposition failed, falling back to passthrough: %s", e)
            return [query], ["lecture_retriever"]
