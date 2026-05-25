from src.agent.tools.base import make_server
from src.agent.config import settings
from src.agent.tools.figure_generator.generator import make_figure

mcp = make_server("figure_generator")


@mcp.tool()
def generate_figure(concept: str, diagram_type: str = "concept_map") -> dict:
    """
    Generate a concept map or block diagram for a given concept.
    Returns structured JSON that the frontend renders as an SVG visualization.

    Args:
        concept: The concept or system to visualize (e.g. "transformer attention mechanism").
        diagram_type: "concept_map" or "block_diagram".
    """
    return make_figure(concept, diagram_type)


if __name__ == "__main__":
    mcp.run(transport="sse", port=settings.mcp_figure_generator_port)
