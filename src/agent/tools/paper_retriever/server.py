from src.agent.tools.base import make_server
from src.agent.tools.paper_retriever.retriever import retrieve_papers
from src.agent.config import settings

mcp = make_server("paper_retriever")


@mcp.tool()
def retrieve_papers_tool(
    query: str,
    week_number: int | None = None,
    top_k: int = 5,
) -> dict:
    """
    Retrieve research papers from the course paper corpus.

    Args:
        query: Topic, author, concept, or keyword to search for.
        week_number: Optional filter to papers assigned in a specific week.
        top_k: Number of results to return (default 5).

    Returns:
        Ranked list of papers with title, authors, year, URL, abstract snippet,
        and cross-references to related papers in the corpus.
    """
    results = retrieve_papers(query=query, week_number=week_number, top_k=top_k)
    return {"results": [r.model_dump() for r in results]}


if __name__ == "__main__":
    mcp.run(transport="sse", port=settings.mcp_paper_retriever_port)
