"""Exercise the window handoff with an in-memory pipe and no external navigation."""

import io
import json
from types import SimpleNamespace

from app.services import desktop

ORIGIN = {"Origin": "http://127.0.0.1:3000"}


def test_desktop_unavailable(client, monkeypatch):
    monkeypatch.setenv("DH_DESKTOP", "0")
    assert client.get("/api/workspace").json()["desktop_ready"] is False
    assert client.post("/api/desktop", headers=ORIGIN, json={}).status_code == 503


def test_local_window_has_no_url_or_shell_input(client, monkeypatch):
    monkeypatch.setattr(desktop, "available", lambda: True)
    calls = []
    output = io.BytesIO()

    def launch(args, **options):
        calls.append((args, options))
        return SimpleNamespace(stdin=output, poll=lambda: None)

    monkeypatch.setattr(desktop, "_child", None)
    monkeypatch.setattr(desktop.subprocess, "Popen", launch)
    monkeypatch.setenv("WH_APP_PASSWORD", "synthetic")
    monkeypatch.setenv("DATABASE_URL", "synthetic")
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic")
    assert client.get("/api/workspace").json()["desktop_ready"] is True
    assert client.post("/api/desktop", json={}).status_code == 403
    assert (
        client.post("/api/desktop", headers={"Origin": "https://example.test"}, json={}).status_code
        == 403
    )
    assert (
        client.post(
            "/api/desktop", headers=ORIGIN, json={"url": "https://example.test/"}
        ).status_code
        == 422
    )
    assert not calls
    assert client.post("/api/desktop", headers=ORIGIN, json={}).status_code == 200
    query = "DEMO стойка для одежды в Вене"
    payload = {
        "query": query,
        "filters": {"keywords": ["Kleiderständer"], "city": "Wien", "max_price": 0},
    }
    assert client.post("/api/desktop", headers=ORIGIN, json=payload).status_code == 200
    assert [json.loads(row) for row in output.getvalue().splitlines()] == [{}, payload]
    assert len(calls) == 1
    args, options = calls[0]
    assert args == [str(desktop.VIEWER)]
    assert not options.get("shell")
    assert not {"WH_APP_PASSWORD", "OPENAI_API_KEY", "DATABASE_URL"}.intersection(options["env"])
