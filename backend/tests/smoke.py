"""Run against the running local stack. Creates then removes its own saved search."""

import asyncio
import uuid

import httpx

from app.mcp_client.client import connect


async def main():
    async with httpx.AsyncClient(base_url="http://127.0.0.1:8000/api/", timeout=40) as c:
        mailbox = (await c.get("willhaben")).raise_for_status().json()
        assert mailbox["interval"] == 5 and "gmail" in mailbox["providers"]
        offers = await c.post("search", json={"filters": {"source": "willhaben"}})
        assert all(x["source"] == "willhaben" for x in offers.raise_for_status().json()["items"])
        response = await c.post(
            "agent",
            json={
                "query": "Найди MacBook Air M2 до 600 евро в Вене с 16 GB RAM, без повреждений и с хорошим аккумулятором",
                "filters": {"source": "demo"},
            },
        )
        data = response.raise_for_status().json()
        assert data["mode"] == "local" and len(data["items"]) >= 1, data.get("mode")
        top = data["items"][0]
        assert top["price"] <= 600 and top["city"] == "Wien" and top["market"]["median"]
        assert sum(part[0] for part in top["parts"].values()) == top["score"]
        listing = (await c.get(f"listings/{top['id']}")).raise_for_status().json()
        assert len(listing["history"]) > 1
        saved = (
            (await c.post("saved", json={"name": str(uuid.uuid4()), "filters": data["filters"]}))
            .raise_for_status()
            .json()
        )
        try:
            async with connect() as s:
                assert len((await s.list_tools()).tools) == 12
                results = await s.call_tool("search_listings", {"filters": data["filters"]})
                assert results.structuredContent["items"][0]["id"] == top["id"]
                searches = await s.call_tool("list_saved_searches", {})
                assert any(
                    row["id"] == saved["id"] and row["filters"] == saved["filters"]
                    for row in searches.structuredContent["items"]
                )
        finally:
            (await c.delete(f"saved/{saved['id']}")).raise_for_status()
        print("HTTP agent, score, price history, saved search and MCP passed.")


if __name__ == "__main__":
    asyncio.run(main())
