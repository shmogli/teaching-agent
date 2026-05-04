from src.agent.tools.base import make_server
from src.agent.config import settings

mcp = make_server("figure_generator")


@mcp.tool()
def generate_figure(concept: str, diagram_type: str = "concept_map") -> dict:
    """
    Generate a concept map or block diagram for a given concept or description.
    Returns structured JSON that the frontend renders directly as a visualization.

    Args:
        concept: The concept or system to visualize (e.g. "transformer attention mechanism").
        diagram_type: "concept_map" or "block_diagram".

    Returns:
        A ConceptMap or BlockDiagram JSON object matching the frontend's Visualization type.
    """
    if diagram_type == "block_diagram":
        return _block_diagram_stub(concept)
    return _concept_map_stub(concept)


def _concept_map_stub(concept: str) -> dict:
    # STUB — real implementation calls Graphviz or a vision model (GPT-4V / Claude)
    # to generate SVG/TikZ, then parses it back to this JSON schema.
    return {
        "kind": "concept_map",
        "title": f"Concept Map: {concept}",
        "nodes": [
            {"id": "n1", "label": concept},
            {"id": "n2", "label": "Prerequisites"},
            {"id": "n3", "label": "Related Concepts"},
            {"id": "n4", "label": "Advanced Topics"},
        ],
        "edges": [
            {"from": "n2", "to": "n1", "label": "required for"},
            {"from": "n1", "to": "n3", "label": "connects to"},
            {"from": "n1", "to": "n4", "label": "leads to"},
        ],
    }


def _block_diagram_stub(concept: str) -> dict:
    return {
        "kind": "block_diagram",
        "title": f"Block Diagram: {concept}",
        "blocks": [
            {"id": "b1", "title": "Input", "bullets": ["Query", "Context"]},
            {"id": "b2", "title": concept, "bullets": ["Core mechanism"]},
            {"id": "b3", "title": "Output", "bullets": ["Representation", "Score"]},
        ],
        "connections": [
            {"from": "b1", "to": "b2"},
            {"from": "b2", "to": "b3"},
        ],
    }


if __name__ == "__main__":
    mcp.run(transport="sse", port=settings.mcp_figure_generator_port)
