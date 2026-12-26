"""
MCP server that exposes search_listings, so any MCP client can call it.

    python mcp_server.py        starts the server
    python mcp_client.py        lists the tools it offers
"""

from mcp.server.fastmcp import FastMCP

from tools import search_listings as _search_listings_impl

# WARNING keeps the server from printing a line for every request.
mcp = FastMCP("fitfindr", log_level="WARNING")


@mcp.tool()
def search_listings(
    description: str,
    size: str | None = None,
    max_price: float | None = None,
) -> list[dict]:
    """
    Search FitFindr's thrifted clothing listings for items matching a
    description, optionally filtered by size and a maximum price (inclusive).
    Returns a list of matching listing dicts, best match first, each with id,
    title, description, category, style_tags, size, condition, price, colors,
    brand, and platform. Returns an empty list when nothing matches.
    """
    return _search_listings_impl(description, size, max_price)


if __name__ == "__main__":
    mcp.run()
