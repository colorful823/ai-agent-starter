"""MCP Server with Tavily search tool — Streamable HTTP transport."""

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Any

from mcp.server import Server
from mcp.server.streamable_http import StreamableHTTPServerTransport
from mcp.types import TextContent, Tool
from starlette.applications import Starlette
from starlette.routing import Route
from tavily import TavilyClient

from devmate.config import load_config

logger = logging.getLogger(__name__)

# ── MCP server & tool definitions ────────────────────────────────────────

server = Server("devmate-mcp")


@server.list_tools()
async def list_tools() -> list[Tool]:
    """List available MCP tools."""
    return [
        Tool(
            name="search_web",
            description="Search the web for information using Tavily API",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query",
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "Maximum number of results",
                        "default": 5,
                    },
                },
                "required": ["query"],
            },
        )
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    """Execute a tool call."""
    if name != "search_web":
        raise ValueError(f"Unknown tool: {name}")

    config = load_config()
    tavily_client = TavilyClient(api_key=config.search.tavily_api_key)

    query = arguments["query"]
    max_results = arguments.get("max_results", 5)
    logger.info("Searching web for: %s", query)

    try:
        response = tavily_client.search(query=query, max_results=max_results)
        results = response.get("results", [])

        formatted = []
        for r in results:
            formatted.append(f"**{r['title']}**\n{r['url']}\n{r['content']}\n")

        return [TextContent(type="text", text="\n---\n".join(formatted))]
    except Exception as e:
        logger.exception("Search failed")
        return [TextContent(type="text", text=f"Search failed: {e}")]


# ── Starlette app factory ────────────────────────────────────────────────

def create_app() -> Starlette:
    """Create Starlette app with streamable-HTTP MCP transport."""

    transport = StreamableHTTPServerTransport("/mcp")

    @asynccontextmanager
    async def lifespan(app: Starlette):
        """Start MCP server in a background task so lifespan can yield."""
        connection = await transport.connect().__aenter__()  # noqa: we manage exit below
        task = asyncio.create_task(server.run(connection))
        logger.info("MCP server background task started")

        try:
            yield
        finally:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
            # Close the transport connection
            try:
                await transport.connect().__aexit__(None, None, None)
            except Exception:
                pass
            logger.info("MCP server background task stopped")

    return Starlette(
        routes=[Route("/mcp", transport.handle_request, methods=["POST"])],
        lifespan=lifespan,
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(create_app(), host="0.0.0.0", port=8001)
