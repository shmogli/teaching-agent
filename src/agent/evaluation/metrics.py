"""
Evaluation metrics — Pillar eval.

Targets (from capstone spec):
    Precision@5       >= 0.7   — relevant chunks in top 5
    Recall@20         >= 1     — at least 1 relevant chunk in top 20
    MRR               tracked  — mean reciprocal rank
    Tool-call accuracy >= 0.85  — RLVR fine-tuning target
    Lecture grounding  60-80%  — % answer grounded in course material
    Citation accuracy  >= 0.95 — claims backed by valid citations
"""


class Precision:
    """Precision@k: fraction of top-k results that are relevant."""

    @staticmethod
    def at_k(retrieved: list[str], relevant: set[str], k: int = 5) -> float:
        top_k = retrieved[:k]
        hits = sum(1 for r in top_k if r in relevant)
        return hits / k if k > 0 else 0.0


class Recall:
    """Recall@k: whether at least one relevant result appears in top-k."""

    @staticmethod
    def at_k(retrieved: list[str], relevant: set[str], k: int = 20) -> float:
        top_k = set(retrieved[:k])
        return float(bool(top_k & relevant))


class MeanReciprocalRank:
    """MRR: average of 1/rank for the first relevant result per query."""

    @staticmethod
    def compute(queries_results: list[tuple[list[str], set[str]]]) -> float:
        reciprocal_ranks = []
        for retrieved, relevant in queries_results:
            rr = 0.0
            for rank, item in enumerate(retrieved, start=1):
                if item in relevant:
                    rr = 1.0 / rank
                    break
            reciprocal_ranks.append(rr)
        return sum(reciprocal_ranks) / len(reciprocal_ranks) if reciprocal_ranks else 0.0


class ToolCallAccuracy:
    """Binary accuracy: did the agent call the correct tool(s) for the query?"""

    @staticmethod
    def compute(predicted_tools: list[str], expected_tools: list[str]) -> float:
        return float(set(predicted_tools) == set(expected_tools))
