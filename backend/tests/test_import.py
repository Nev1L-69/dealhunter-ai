import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import select

from app.core.db import Session
from app.models import Listing, Notification, User
from app.notifications.telegram import authorized, reply, send_pending
from app.providers.imports import ImportRequest, ingest, safe_url
from app.schemas.search import Save
from app.services.catalog import save
from app.services.ranking import features
from app.workers.monitor import scan

LINK = "https://www.willhaben.at/iad/kaufen-und-verkaufen/d/macbook-1234567/"


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/",
        "file:///etc/hosts",
        "https://www.willhaben.at@localhost/iad/x",
        "https://willhaben.at.other/iad/x",
        "https://willhaben.at:8443/iad/x",
        "https://willhaben.at\\@evil.com/iad/x",
    ],
)
def test_ssrf(url):
    with pytest.raises(ValueError):
        safe_url(url)


def test_formats(db):
    data = ImportRequest(
        format="willhaben",
        content=f"Suchagent\n\nMacBook Air M2\n€ 1.150,-\nWien · Akku 94 % · 16 GB RAM · keine Schäden\n{LINK}?tracking=test",
    )
    key = ingest(db, data)["ids"][0]
    x = db.get(Listing, key)
    assert x.price == 1150 and x.source == "willhaben" and x.city == "Wien"
    assert features(x) == {"battery": "94", "damage": "no", "spec": "16 GB RAM"}
    assert ingest(db, data)["ids"] == [key]
    assert len(x.history) == 1
    csv = ImportRequest(format="CSV", content=f"title,price,url\nMacBook Air M2,780,{LINK}")
    assert ingest(db, csv)["ids"] == [key]
    assert len(x.history) == 2 and x.price == 780
    plain = ingest(
        db, ImportRequest(format="text", content="Nikon Z6\n690 €\nGraz. Display defekt")
    )
    assert features(db.get(Listing, plain["ids"][0]))["damage"] == "yes"


def test_atomic_import(client):
    c = client
    assert (
        c.post(
            "/api/import",
            json={"format": "JSON", "content": '[{"title":"Test","price":80},{"price":-1}]'},
        ).status_code
        == 422
    )
    assert c.post("/api/search", json={"filters": {"source": "import"}}).json()["total"] == 0


def test_notifications():
    with Session.begin() as db:
        db.get(User, 1).prefs = {"telegram": True, "alerts": True}
        save(db, Save(name="Watch", filters={"source": "import"}, target=500))
        for price in (620, 620, 450, 450):
            ingest(
                db,
                ImportRequest(
                    format="JSON", content='[{"title":"ThinkPad X1","price":' + str(price) + "}]"
                ),
            )
            scan(db)
        assert sorted(db.scalars(select(Notification.kind))) == ["drop", "new", "target"]
        for cmd in [
            "/start",
            "/saved",
            "/alerts",
            "/settings",
            "/favorites",
            "/search",
            "MacBook Air M2",
        ]:
            assert reply(db, cmd)
        assert not authorized(SimpleNamespace(chat=SimpleNamespace(type="group", id=4)), 4)
    bot = AsyncMock()
    asyncio.run(send_pending(bot, 7))
    asyncio.run(send_pending(bot, 7))
    assert bot.send_message.await_count == 3
