from fastmcp import FastMCP


def make_server(name: str) -> FastMCP:
    """Returns a FastMCP server instance. Each tool module calls this once."""
    return FastMCP(name=name)
