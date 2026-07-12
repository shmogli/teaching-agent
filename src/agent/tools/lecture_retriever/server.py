from src.agent.tools.base import make_server
from src.agent.config import settings

if settings.lecture_retriever_mode == "qdrant":
    from src.agent.tools.lecture_retriever.qdrant_retriever import retrieve, verify_embedding_model
    # Fail loudly at boot if the embedding model is missing from the HF cache,
    # instead of silently returning no results at query time.
    verify_embedding_model()
else:
    from src.agent.tools.lecture_retriever.retriever import retrieve

mcp = make_server("lecture_retriever")


@mcp.tool()
def retrieve_lectures(
    query: str,
    depth_level: str | None = None,
    week_number: int | None = None,
    topic: str | None = None,
    top_k: int = 5,
) -> dict:
    """
    Retrieve relevant lecture transcript chunks from the Qdrant vector store.

    Args:
        query: The sub-query to retrieve against.
        depth_level: Optional filter — "intro", "intermediate", or "advanced".
        week_number: Optional filter by course week number.
        topic: Optional filter by concept or topic name.
        top_k: Number of results to return (default 5).

    Returns:
        A list of ranked lecture chunks with similarity scores and full metadata,
        including youtube_link and start_time for citation locators.
    """
    results = retrieve(
        query=query,
        depth_level=depth_level,
        week_number=week_number,
        topic=topic,
        top_k=top_k,
    )
    return {
        "results": [
            {
                "similarity_score": r.similarity_score,
                **r.chunk.model_dump(),
            }
            for r in results
        ]
    }


if __name__ == "__main__":
    mcp.run(transport="sse", port=settings.mcp_lecture_retriever_port)
