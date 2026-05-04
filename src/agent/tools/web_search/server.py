from src.agent.tools.base import make_server
from src.agent.config import settings

mcp = make_server("web_search")


@mcp.tool()
def search_web(query: str, num_results: int = 5) -> dict:
    """
    Search the web for domain-specific context not covered in course lectures.
    Use this for real-world applications, current industry practices, or
    topics the lectures explicitly point beyond (e.g. pharma, clinical settings).
    Always flag content from this tool with general_knowledge_flag in your response.

    Args:
        query: The search query.
        num_results: Number of results to return (default 5).

    Returns:
        List of search results with title, url, and snippet.
    """
    # STUB — swap for real provider call based on settings.web_search_provider.
    #
    # Tavily example:
    #   from tavily import TavilyClient
    #   client = TavilyClient(api_key=settings.web_search_api_key)
    #   response = client.search(query=query, max_results=num_results)
    #   return {"results": response["results"]}
    #
    # SerpAPI example:
    #   params = {"q": query, "api_key": settings.web_search_api_key, "num": num_results}
    #   response = httpx.get("https://serpapi.com/search", params=params).json()
    #   return {"results": response.get("organic_results", [])}

    return {
        "results": [
            {
                "title": "Contrastive Learning in Pharmaceutical Literature Search (stub)",
                "url": "https://example.com/pharma-contrastive-learning",
                "snippet": (
                    "Recent work applies contrastive fine-tuning to biomedical retrievers, "
                    "training on (query, relevant abstract) pairs using InfoNCE loss to "
                    "improve retrieval of drug-disease associations."
                ),
            }
        ]
    }


if __name__ == "__main__":
    mcp.run(transport="sse", port=settings.mcp_web_search_port)
