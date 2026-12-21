import asyncio
import os
from contextlib import asynccontextmanager

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

READ_ONLY = frozenset(
    {
        "search_listings",
        "get_listing",
        "compare_prices",
        "get_price_history",
        "analyze_listing",
        "calculate_deal_score",
    }
)


@asynccontextmanager
async def connect(run_id=None):
    async with (
        httpx.AsyncClient(headers={"X-Run": str(run_id)}, timeout=8, trust_env=False) as http,
        streamable_http_client(
            os.getenv("MCP_URL", "http://127.0.0.1:8000/mcp"), http_client=http
        ) as (r, w, _),
        ClientSession(r, w) as session,
    ):
        await session.initialize()
        yield session


class AgentClient:
    def __init__(self, session):
        self.session = session
        self.remaining = 9

    async def call(self, name, **args):
        if name not in READ_ONLY or self.remaining <= 0:
            raise PermissionError("Blocked tool")
        self.remaining -= 1
        async with asyncio.timeout(6):
            result = await self.session.call_tool(name, args)
        if result.isError or not result.structuredContent or "error" in result.structuredContent:
            raise ValueError("MCP call failed")
        return result.structuredContent
