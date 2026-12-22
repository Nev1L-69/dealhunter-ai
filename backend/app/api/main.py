import os
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sqlalchemy import select, update

from app.agents.runner import run
from app.core.db import Session
from app.mcp_server.server import mcp
from app.models import Call, Listing, Notification, Run, Saved, User
from app.providers.imports import ImportRequest, ingest
from app.providers.inbox import Account
from app.repositories.catalog import get
from app.schemas.search import Preferences, Save, Search
from app.services import alerts, desktop
from app.services import catalog as svc
from app.services.ranking import iso
from app.workers.jobs import jobs
from app.workers.monitor import scan


@asynccontextmanager
async def lifespan(app):
    async with mcp.session_manager.run(), jobs():
        yield


app = FastAPI(title="DealHunter AI", lifespan=lifespan)


@app.middleware("http")
async def local(request: Request, call_next):
    if request.url.hostname not in ("localhost", "127.0.0.1", "api", "testserver", "::1"):
        return JSONResponse({"error": "Host not allowed"}, 400)
    if request.headers.get("origin") not in (
        None,
        "http://127.0.0.1:3000",
        "http://localhost:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ):
        return JSONResponse({"error": "Invalid origin"}, 403)
    if (
        request.method in ("POST", "PUT", "PATCH")
        and request.headers.get("content-type", "").split(";")[0] != "application/json"
    ):
        return JSONResponse({"error": "Expected JSON"}, 415)
    if int(request.headers.get("content-length", 0)) > 1000000:
        return JSONResponse({"error": "Too large"}, 413)
    if request.method in ("POST", "PUT", "PATCH") and "content-length" not in request.headers:
        return JSONResponse({"error": "Content-Length required"}, 411)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(LookupError)
async def missing(_, exc):
    return JSONResponse({"error": "Not found"}, 404)


@app.exception_handler(ValueError)
@app.exception_handler(RequestValidationError)
@app.exception_handler(ValidationError)
async def invalid(_, exc):
    return JSONResponse({"error": "Invalid input"}, 422)


@app.get("/api/health")
def health():
    with Session() as db:
        return {"ready": bool(get(db, User, 1))}


@app.post("/api/search")
def search(data: Search):
    with Session() as db:
        return svc.search(db, data)


@app.post("/api/desktop")
def open_desktop(request: Request, data: Search):
    if request.headers.get("origin") not in ("http://127.0.0.1:3000", "http://localhost:3000"):
        return JSONResponse({"error": "Local UI required"}, 403)
    if not desktop.show(data):
        return JSONResponse({"error": "Desktop unavailable"}, 503)
    return {"opened": True}


@app.get("/api/listings/{key}")
def listing(key: int):
    with Session() as db:
        return svc.detail(db, key)


@app.get("/api/listings/{key}/draft")
def draft(key: int):
    with Session() as db:
        return svc.draft(db, key)


@app.get("/api/workspace")
def workspace():
    with Session() as db:
        data = svc.search(db, Search(), workspace=True)
        notifications = [
            dict(
                id=x.id,
                listing_id=x.listing_id,
                price=x.price,
                seen=x.seen,
                kind=x.kind,
                created=iso(x.created),
                status=x.status,
            )
            for x in db.scalars(select(Notification).order_by(Notification.id.desc()).limit(50))
        ]
        return dict(
            **data,
            prefs=svc.preferences(db),
            favorites=svc.favorites(db),
            saved=svc.saved(db),
            notifications=notifications,
            mailbox=alerts.status(),
            desktop_ready=desktop.available(),
            ai_ready=bool(os.getenv("OPENAI_API_KEY") and os.getenv("ENABLE_OPENAI") == "1"),
            telegram_ready=bool(
                os.getenv("TELEGRAM_CHAT_ID", "").isdecimal()
                and ":" in os.getenv("TELEGRAM_BOT_TOKEN", "")
            ),
        )


@app.get("/api/activity")
def activity():
    with Session() as db:
        return {
            "calls": [
                dict(
                    tool=x.tool,
                    run=x.run_id,
                    ms=x.duration_ms,
                    status=x.status,
                    summary=x.summary,
                    time=iso(x.created),
                )
                for x in db.scalars(select(Call).order_by(Call.id.desc()).limit(150))
            ],
            "runs": [
                dict(id=x.id, mode=x.mode, status=x.status, tokens=x.tokens, ms=x.duration_ms)
                for x in db.scalars(select(Run).order_by(Run.id.desc()).limit(50))
            ],
        }


@app.put("/api/read")
def read():
    with Session.begin() as db:
        db.execute(update(Notification).values(seen=True))
    return {"ok": True}


@app.put("/api/preferences")
def prefs(data: Preferences):
    with Session.begin() as db:
        get(db, User, 1).prefs = data.model_dump()
    return data


@app.put("/api/favorites/{key}")
def favorite(key: int, enabled: bool = True):
    with Session.begin() as db:
        return svc.favorite(db, key, enabled)


@app.post("/api/saved")
def save(data: Save):
    with Session.begin() as db:
        return svc.save(db, data)


@app.put("/api/saved/{key}")
def toggle(key: int, active: bool):
    with Session.begin() as db:
        get(db, Saved, key).active = active
    return {"active": active}


@app.delete("/api/saved/{key}")
def remove(key: int):
    with Session.begin() as db:
        return svc.remove(db, key)


@app.get("/api/willhaben")
def alert_status():
    return alerts.status()


@app.post("/api/willhaben/connect")
def connect_alerts(account: Account, persist: bool = False):
    return alerts.action("connect", account, persist)


@app.post("/api/willhaben/{command}")
def alert_action(command: Literal["sync", "pause", "resume", "disconnect"]):
    return alerts.action(command)


@app.post("/api/import")
def import_listings(data: ImportRequest):
    with Session.begin() as db:
        result = ingest(db, data)
        scan(db)
        return result


@app.post("/api/agent")
async def agent(data: Search):
    return await run(data)


@app.delete("/api/import/{key}")
def delete_import(key: int):
    with Session.begin() as db:
        x = get(db, Listing, key)
        if x.source == "demo":
            raise ValueError("Protected demo record")
        db.delete(x)
        return {"deleted": key}


app.mount("/", mcp.streamable_http_app())
