import asyncio
import os
from datetime import timedelta
from time import perf_counter

from openai import AsyncOpenAI
from sqlalchemy import func, select

from app.agents.llm import Extractor
from app.core.db import Session
from app.mcp_client.client import AgentClient, connect
from app.models import Run, now
from app.providers.demo import PRODUCTS
from app.schemas.search import Filters, Search
from app.services.catalog import preferences, search
from app.services.furniture import SEATING
from app.services.parser import parse


async def workflow(req, session, parsed, ai=None):
    tools = AgentClient(session)
    if ai and req.query and parsed.category not in SEATING and not parsed.keywords:
        remote = await ai.criteria(req.query)
        values = remote.model_dump(exclude_none=True)
        if parsed.model in {row[2] for row in PRODUCTS}:
            values.update(brand=parsed.brand, model=parsed.model)
        # Hard price/location and user-selected filters remain authoritative.
        for key in [
            "min_price",
            "max_price",
            "city",
            "radius_km",
            "delivery_available",
            "condition",
        ]:
            if getattr(parsed, key) is not None:
                values[key] = getattr(parsed, key)
        for key in ["required_features", "excluded_features"]:
            values[key] = list(dict.fromkeys(getattr(parsed, key) + getattr(remote, key)))
        values.update(req.filters.model_dump(exclude_unset=True, exclude_none=True))
        parsed = Filters.model_validate(values)
    result = await tools.call("search_listings", filters=parsed.model_dump(), limit=req.limit)
    for row in result["items"][:2]:
        params = {"listing_id": row["id"]}
        listing = await tools.call("get_listing", **params)
        analysis = await tools.call("analyze_listing", **params)
        row["attributes"] = analysis["features"]
        row["market"] = await tools.call("compare_prices", **params)
        row.update(await tools.call("calculate_deal_score", **params, filters=parsed.model_dump()))
        if ai:
            row["insights"] = await ai.insights(listing)
    return result


budget_lock = asyncio.Lock()


async def run(req: Search):
    start = perf_counter()
    parsed = await asyncio.to_thread(parse, req.query, req.filters)
    with Session.begin() as db:
        enabled = bool(
            os.getenv("OPENAI_API_KEY") and os.getenv("ENABLE_OPENAI") == "1" and preferences(db).ai
        )
        entry = Run(mode="local")
        db.add(entry)
        db.flush()
    status = "ok"
    mode = "local"
    ai = None
    try:
        async with asyncio.timeout(30):
            if enabled and not budget_lock.locked():
                async with budget_lock:
                    with Session() as db:
                        used = db.scalar(
                            select(func.count(Run.id)).where(
                                Run.created > now() - timedelta(days=1), Run.mode.like("OpenAI%")
                            )
                        )
                    if used < 25:
                        mode = "OpenAI"
                        async with (
                            AsyncOpenAI(timeout=7, max_retries=0) as remote,
                            connect(entry.id) as session,
                        ):
                            ai = Extractor(remote)
                            return dict(await workflow(req, session, parsed, ai), mode=mode)
            async with connect(entry.id) as session:
                return dict(await workflow(req, session, parsed), mode=mode)
    except Exception:
        status = "fallback"
        if ai:
            mode = "OpenAI fallback"
        with Session() as db:
            return dict(search(db, Search(filters=parsed, limit=req.limit)), mode="local fallback")
    finally:
        with Session.begin() as db:
            record = db.get(Run, entry.id)
            record.mode = mode
            record.status = status
            record.tokens = ai.tokens if ai else 0
            record.duration_ms = round((perf_counter() - start) * 1000)
