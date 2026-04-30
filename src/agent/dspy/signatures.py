"""
DSPy integration seam — Pillar 2.

STUB: QueryDecomposer is a passthrough until the DSPy optimizer is wired.

Real implementation:
    import dspy

    class QueryDecomposer(dspy.Signature):
        \"\"\"Decompose a complex student query into focused sub-queries for retrieval.\"\"\"
        query: str = dspy.InputField()
        subqueries: list[str] = dspy.OutputField()
        reasoning: str = dspy.OutputField()
        tool_hints: list[str] = dspy.OutputField()

    decomposer = dspy.ChainOfThought(QueryDecomposer)

    # Optimize with DSPy:
    #   optimizer = dspy.MIPROv2(metric=retrieval_accuracy)
    #   optimized = optimizer.compile(decomposer, trainset=train_examples)

To measure the delta (Pillar 2 requirement):
    baseline_score  = evaluate(hand_written_prompt, test_set)
    optimized_score = evaluate(optimized_decomposer, test_set)
    delta = optimized_score - baseline_score
"""


class QueryDecomposer:
    """Passthrough stub — swap body for dspy.ChainOfThought(QueryDecomposerSignature)."""

    @staticmethod
    def decompose(query: str) -> str:
        # Real implementation returns structured sub-queries + tool hints.
        # For now, return the query unchanged so the agent handles decomposition
        # itself via the ReAct prompt.
        return query
