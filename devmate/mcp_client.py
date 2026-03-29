"""MCP Client for connecting to MCP servers."""

import asyncio
import logging
import os
from collections.abc import Awaitable, Callable
from typing import Any
from urllib.parse import urlparse

from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_core.tools import BaseTool

logger = logging.getLogger(__name__)


class DevMateMCPClient:
    """MCP Client wrapper for DevMate."""

    def __init__(
        self,
        server_url: str = "http://localhost:3000/mcp",
        max_retries: int = 3,
        retry_delay_seconds: float = 1.0,
    ) -> None:
        """Initialize MCP client."""
        self.server_url = server_url
        self.max_retries = max_retries
        self.retry_delay_seconds = retry_delay_seconds
        self._client: MultiServerMCPClient | None = None
        self._tools: list[BaseTool] = []

    async def connect(self) -> None:
        """Connect to MCP server."""
        logger.info("Connecting to MCP server at %s", self.server_url)
        self._configure_no_proxy_for_local_mcp()
        self._client = MultiServerMCPClient(
            {
                "devmate-mcp": {
                    "transport": "streamable_http",
                    "url": self.server_url,
                }
            }
        )
        self._tools = await self._retry_async(self._client.get_tools)
        logger.info(
            "Connected. Available tools: %s",
            [tool.name for tool in self._tools],
        )

    async def disconnect(self) -> None:
        """Disconnect from MCP server."""
        if self._client:
            # MultiServerMCPClient in this adapter version does not expose
            # explicit close/disconnect APIs for externally managed sessions.
            self._client = None
            self._tools = []

    @property
    def tools(self) -> list[BaseTool]:
        """Get available tools."""
        return self._tools

    async def search_web(self, query: str, max_results: int = 5) -> str:
        """Search the web using MCP tool with retries."""
        if not self._tools:
            raise RuntimeError("Not connected to MCP server")

        search_tool = next((t for t in self._tools if t.name == "search_web"), None)
        if not search_tool:
            raise RuntimeError("search_web tool not available")

        async def _invoke() -> str:
            result = await search_tool.ainvoke(
                {"query": query, "max_results": max_results}
            )
            return result if isinstance(result, str) else str(result)

        return await self._retry_async(_invoke)

    async def _retry_async(
        self,
        func: Callable[[], Awaitable[Any]],
    ) -> Any:
        """Retry async function and log failures with context."""
        last_error: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            try:
                return await func()
            except Exception as exc:  # pragma: no cover - network dependent
                last_error = exc
                logger.warning(
                    "MCP call failed on attempt %d/%d: %s",
                    attempt,
                    self.max_retries,
                    exc,
                )
                if attempt < self.max_retries:
                    await asyncio.sleep(self.retry_delay_seconds * attempt)

        raise RuntimeError(f"MCP call failed after retries: {last_error}")

    def _configure_no_proxy_for_local_mcp(self) -> None:
        """Avoid routing localhost MCP traffic through global proxy."""
        host = (urlparse(self.server_url).hostname or "").lower()
        if host not in {"localhost", "127.0.0.1"}:
            return

        no_proxy_items = {"localhost", "127.0.0.1"}
        existing = os.environ.get("NO_PROXY") or os.environ.get("no_proxy") or ""
        for item in existing.split(","):
            item = item.strip()
            if item:
                no_proxy_items.add(item)

        value = ",".join(sorted(no_proxy_items))
        os.environ["NO_PROXY"] = value
        os.environ["no_proxy"] = value
