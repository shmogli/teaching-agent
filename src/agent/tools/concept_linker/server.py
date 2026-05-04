from src.agent.tools.base import make_server
from src.agent.tools.concept_linker.graph import get_concept_position
from src.agent.config import settings

mcp = make_server("concept_linker")


@mcp.tool()
def link_concept(concept: str) -> dict:
    """
    Return a concept's position in the course knowledge graph.

    Args:
        concept: The concept name to look up (e.g. "contrastive learning").

    Returns:
        prerequisites — what the student must understand first.
        related       — concepts at the same depth level.
        deeper        — advanced topics that build on this concept.
    """
    position = get_concept_position(concept)
    return position.model_dump()


if __name__ == "__main__":
    mcp.run(transport="sse", port=settings.mcp_concept_linker_port)
