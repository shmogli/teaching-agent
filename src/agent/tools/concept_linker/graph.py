from pydantic import BaseModel

# ---------------------------------------------------------------------------
# STUB — replace with real graph queries once the knowledge graph is built.
#
# Real implementation will query a graph database (e.g. Neo4j) or a
# pre-built NetworkX graph stored alongside the Qdrant collection.
# Nodes are concepts; edges are typed: prerequisite, related, deepens, exemplifies.
# ---------------------------------------------------------------------------


class ConceptPosition(BaseModel):
    concept: str
    prerequisites: list[str]      # what to understand first
    related: list[str]            # concepts at the same depth
    deeper: list[str]             # advanced topics that build on this


def get_concept_position(concept: str) -> ConceptPosition:
    return ConceptPosition(
        concept=concept,
        prerequisites=["dot product similarity", "softmax", "neural network basics"],
        related=["metric learning", "self-supervised learning", "triplet loss"],
        deeper=["SimCLR", "MoCo", "BYOL", "DINO"],
    )
