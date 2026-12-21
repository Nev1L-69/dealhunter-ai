import asyncio
import os
import sys

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.mcp_client.client import AgentClient


def test_stdio():
    asyncio.run(scenario())


async def scenario():
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "app.mcp_server.server"],
        env={"DATABASE_URL": os.environ["DATABASE_URL"], "PYTHONUTF8": "1"},
    )
    async with stdio_client(params) as (r, w), ClientSession(r, w) as s:
        await s.initialize()
        tools = (await s.list_tools()).tools
        assert len(tools) == 12 and all(t.description and t.inputSchema for t in tools)

        async def call(name, **args):
            result = await s.call_tool(name, args)
            assert not result.isError, result.content
            return result.structuredContent

        agent = AgentClient(s)
        found = await agent.call("search_listings", query="MacBook Air M2 bis 600")
        assert found["items"][0]["price"] <= 600
        for tool, field in [
            ("get_listing", "title"),
            ("get_price_history", "history"),
            ("analyze_listing", "features"),
            ("compare_prices", "median"),
            ("calculate_deal_score", "score"),
            ("draft_seller_message", "draft"),
            ("add_to_favorites", "ids"),
        ]:
            assert (await call(tool, listing_id=1))[field]
        assert len((await call("get_favorites"))["items"]) == 1
        data = await call("save_search", search={"name": "Test", "filters": {"city": "Graz"}})
        assert data in (await call("list_saved_searches"))["items"]
        assert "error" in await call("delete_saved_search", search_id=data["id"])
        assert "deleted" in await call("delete_saved_search", search_id=data["id"], confirm=True)
        assert (await s.call_tool("get_listing", {"listing_id": -2})).isError
        assert "error" in await call("get_listing", listing_id=999)
        with pytest.raises(PermissionError):
            await agent.call("save_search")
