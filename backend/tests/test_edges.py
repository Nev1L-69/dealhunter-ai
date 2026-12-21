import asyncio
import json
from unittest.mock import AsyncMock

import httpx
import pytest
from openai import AsyncOpenAI

from app.agents.llm import Criteria, Extractor
from app.mcp_client.client import AgentClient
from app.notifications.telegram import configured_bot
from app.providers.imports import ImportRequest, ingest
from app.schemas.search import Search
from app.services.catalog import search


def test_no_cross_contamination(db):
    ingest(
        db,
        ImportRequest(
            format="text",
            content="MacBook Air M2\n€ 510\nWien. 16 GB RAM · 256 GB SSD. Sehr guter Zustand. Unbeschädigt. Akku 92 %. Kein Versand möglich.",
        ),
    )
    data = search(
        db,
        Search(
            query="MacBook Air M2 in Wien with good battery and no damage",
            filters={"source": "import"},
        ),
    )
    assert data["total"] == 1
    x = data["items"][0]
    assert x["market"]["median"] is None and x["market"]["saving"] is None
    assert x["delivery"] is False
    assert search(db, Search(query="MacBook Air M2 6 GB RAM"))["total"] == 0


def test_delete_import_only(client):
    data = {"format": "text", "content": "Test projector\n480 €\nGraz"}
    key = client.post("/api/import", json=data).json()["ids"][0]
    assert client.delete("/api/import/1").status_code == 422
    assert client.delete(f"/api/import/{key}").json() == {"deleted": key}
    assert client.get(f"/api/listings/{key}").status_code == 404


def test_malformed_bot_config(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "invalid")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "99")
    assert configured_bot() == (None, None)


def test_sdk_wire_contract():
    def handle(request):
        body = json.loads(request.content)
        assert request.url.path == "/v1/responses"
        assert not body["store"] and body["max_output_tokens"] == 500
        if "tools" in body:
            assert body["tools"][0]["strict"] and not body["parallel_tool_calls"]
            args = dict.fromkeys(Criteria.model_fields)
            args.update(model="Nikon Z6", required_features=[], excluded_features=[])
            output = {
                "type": "function_call",
                "name": "search_listings",
                "arguments": json.dumps(args),
                "call_id": "c1",
            }
        else:
            assert body["text"]["format"]["type"] == "json_schema"
            output = {
                "type": "message",
                "role": "assistant",
                "content": [
                    {
                        "type": "output_text",
                        "text": json.dumps({"features": ["24 MP"], "defects": []}),
                    }
                ],
            }
        return httpx.Response(
            200,
            json={
                "id": "response",
                "object": "response",
                "model": "test",
                "created_at": 1,
                "output": [output],
                "usage": {"total_tokens": 6},
            },
        )

    async def exercise():
        transport = httpx.MockTransport(handle)
        async with AsyncOpenAI(
            base_url="https://example.invalid/v1",
            api_key="test",
            http_client=httpx.AsyncClient(transport=transport),
        ) as sdk:
            ai = Extractor(sdk)
            assert (await ai.criteria("Nikon")).model == "Nikon Z6"
            assert (await ai.insights({"title": "Nikon", "description": "24 MP"}))["features"] == [
                "24 MP"
            ]
            assert ai.tokens == 12
        tools = AgentClient(AsyncMock())
        tools.remaining = 0
        with pytest.raises(PermissionError):
            await tools.call("search_listings")

    asyncio.run(exercise())
