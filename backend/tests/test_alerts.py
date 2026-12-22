"""Synthetic alerts. No live mailbox, third-party links or credentials required."""

import imaplib
import os
import socket
import ssl
import threading
from email.message import EmailMessage
from email.policy import SMTP
from urllib.parse import quote

import pytest
from sqlalchemy import select

from app.core.db import Session
from app.models import Listing, Mailbox, Notification
from app.providers.alerts import parse_alert, product_link
from app.providers.inbox import Account
from app.services.alerts import check_mail

LINK = "https://www.willhaben.at/iad/kaufen-und-verkaufen/d/test-model-1234567/"
OTHER = LINK.replace("1234567", "7654321")
ACCOUNT = {"provider": "gmail", "user": "demo@example.test", "password": "fake-app-secret"}


def message(
    text=None, html=None, sender="test@news.willhaben.at", subject="Dein Suchagent: Neue Anzeigen"
):
    mail = EmailMessage(policy=SMTP)
    mail["Subject"] = subject
    mail["From"] = sender
    mail["To"] = "private@example.test"
    mail.set_content(text or "Demo")
    if html:
        mail.add_alternative(html, subtype="html")
    return mail.as_bytes()


def plain(amount):
    return message(f"MacBook Air M2 16 GB RAM\n€ {amount},-\n1010 Wien\n{LINK}?utm_source=test\n")


def test_multipart_and_card_boundaries():
    redirect = "https://click.willhaben.at/r?url=" + quote(OTHER, safe="")
    raw = message(
        f"Apple MacBook Air M2\n€ 525\n{LINK}",
        f"""
    <html><body><table>
    <tr><td><a href="{LINK}"><img src="https://unsafe.example/pixel"></a></td>
    <td><a href="{LINK}">Apple MacBook Air M2</a><div>€&nbsp;525,-</div><div>1010 Wien</div></td></tr>
    <tr><td><a href="{redirect}">Kamera Z5</a></td><td>1.199,50 €</td><td>Graz</td></tr>
    <tr><td><a href="https://example.test/x">Not an offer</a> € 120</td></tr>
    </table><script>alert(333)</script><p>private@example.test</p></body></html>""",
    )
    rows = parse_alert(raw)
    assert [(x.title, x.price, x.city) for x in rows] == [
        ("Apple MacBook Air M2", 525, "Wien"),
        ("Kamera Z5", 1199.5, "Graz"),
    ]
    assert all(not x.description and "?" not in x.url for x in rows)


def test_spaced_cards_and_model_numbers():
    raw = message(f"RTX 4090 Gaming\n\n900 €\n\n8010 Graz\n\n{LINK}\n\nMonitor\n\n€ 45\n\n{OTHER}")
    assert [(x.title, x.price, x.city) for x in parse_alert(raw)] == [
        ("RTX 4090 Gaming", 900, "Graz"),
        ("Monitor", 45, ""),
    ]
    html = f'<div><a href="{OTHER}"><img alt="Produktbild">Neue Kamera</a><b>90</b>€</div>'
    assert parse_alert(message(html=html))[0].title == "Neue Kamera"


def test_multiple_giveaways_without_numeric_prices():
    raw = message(
        f"Fauteuil\nZu verschenken\n1190 Wien\n{LINK}\nKleine Couch\nGratis\n1020 Wien\n{OTHER}"
    )
    assert [(x.title, x.price, x.city) for x in parse_alert(raw)] == [
        ("Fauteuil", 0, "Wien"),
        ("Kleine Couch", 0, "Wien"),
    ]
    assert not parse_alert(message(f"Schlafsofa\nGratis Versand\n{LINK}"))
    assert (
        parse_alert(message(html=f'<div><a href="{LINK}">Sessel</a><p>Zu verschenken</p></div>'))[
            0
        ].price
        == 0
    )


def test_text_and_spoofs():
    assert parse_alert(plain(520))[0].price == 520
    assert len(parse_alert(message(f"Camera Z\n€ 80\n{LINK}\nBike A\n€ 420\n{OTHER}"))) == 2
    body = f"MacBook Air\n€ 699\n{LINK}"
    for sender in ["willhaben.at@evil.test", "fake@willhaben.at.evil.test", "x@evilwillhaben.at"]:
        assert not parse_alert(message(body, sender=sender))
    assert not parse_alert(message(body, subject="Password reset"))
    assert not parse_alert(b"Authentication-Results: mx.test; dmarc=fail\r\n" + plain(390))
    assert not parse_alert(message("€ 100\n" + body))
    for url in [
        "https://willhaben.at/iad/profile",
        LINK.replace("www.", "user@"),
        LINK.replace("/d/", "/d/../"),
        "https://other.invalid/?url=" + quote(LINK),
    ]:
        assert not product_link(url)


class MailServer:
    """Drive the stdlib protocol over a local socket pair, substituting only TLS transport."""

    def __init__(self):
        self.mail = {
            1: plain(570),
            2: message("Unrelated", "<h1>Other</h1>", subject="Account"),
            3: message("No price"),
        }
        self.commands = []
        self.validity = 42
        self.fail = False

    def open(self, client, timeout):
        assert client.host == "imap.gmail.com" and client.port == 993
        assert (
            client.ssl_context.verify_mode == ssl.CERT_REQUIRED
            and client.ssl_context.check_hostname
        )
        a, b = socket.socketpair()
        a.settimeout(timeout)
        threading.Thread(target=self.serve, args=(b,), daemon=True).start()
        return a

    def serve(self, sock):
        with sock, sock.makefile("rb") as stream:
            sock.sendall(b"* OK IMAP4rev1 test\r\n")
            for line in stream:
                tag, cmd, *args = line.rstrip().split()
                self.commands.append((cmd, args if cmd != b"LOGIN" else []))
                if cmd == b"CAPABILITY":
                    sock.sendall(b"* CAPABILITY IMAP4rev1\r\n")
                elif cmd == b"LOGIN" and self.fail:
                    sock.sendall(tag + b" NO fake-app-secret rejected\r\n")
                    continue
                elif cmd == b"EXAMINE":
                    sock.sendall(
                        f"* 6 EXISTS\r\n* OK [UIDVALIDITY {self.validity}] Valid\r\n".encode()
                    )
                elif cmd == b"UID" and args[0].lower() == b"search":
                    sock.sendall(
                        b"* SEARCH " + b" ".join(str(i).encode() for i in self.mail) + b"\r\n"
                    )
                elif cmd == b"UID" and args[0].lower() == b"fetch":
                    uid = int(args[1])
                    raw = self.mail[uid]
                    payload = (
                        raw.split(b"\r\n\r\n")[0] + b"\r\n\r\n" if b"HEADER.FIELDS" in line else raw
                    )
                    header = f'* 1 FETCH (UID {uid} INTERNALDATE "{min(uid + 1, 28):02}-Dec-2026 10:00:00 +0100" RFC822.SIZE {len(raw)} BODY[] {{{len(payload)}}}\r\n'
                    sock.sendall(header.encode() + payload + b")\r\n")
                elif cmd == b"LOGOUT":
                    sock.sendall(b"* BYE End\r\n")
                    return
                elif cmd != b"LOGIN":
                    raise AssertionError(cmd)
                sock.sendall(tag + b" OK done\r\n")


@pytest.fixture
def mail(monkeypatch, tmp_path):
    server = MailServer()
    monkeypatch.setattr(
        imaplib.IMAP4_SSL, "_create_socket", lambda self, timeout: server.open(self, timeout)
    )
    monkeypatch.setenv("WH_NATIVE_ENV", str(tmp_path / "private.env"))
    return server


def test_full_automatic_flow(client, mail):
    client.post(
        "/api/saved",
        json={
            "name": "Test",
            "target": 500,
            "filters": {"source": "willhaben", "model": "MacBook Air M2"},
        },
    ).raise_for_status()
    reply = client.post("/api/willhaben/connect?persist=true", json=ACCOUNT).json()
    assert reply == {"ok": True}, reply
    try:
        assert any(cmd == b"EXAMINE" for cmd, _ in mail.commands)
        assert not any(cmd in [b"STORE", b"SELECT", b"EXPUNGE"] for cmd, _ in mail.commands)
        assert not any(
            cmd == b"UID" and b"2" in args and b"BODY.PEEK[]" in b" ".join(args)
            for cmd, args in mail.commands
        )
        status = client.get("/api/willhaben")
        assert "fake-app-secret" not in status.text and "example.test" not in status.text
        assert status.json()["state"]["offers"] == 1 and status.json()["state"]["skipped"] == 1
        check_mail()
        assert client.get("/api/willhaben").json()["state"]["messages"] == 0
        mail.mail[4] = plain(570)
        check_mail()
        assert client.get("/api/willhaben").json()["state"]["offers"] == 0
        client.post("/api/willhaben/pause", json={})
        mail.mail[5] = plain(475)
        check_mail()
        assert client.get("/api/willhaben").json()["paused"]
        assert client.post("/api/willhaben/resume", json={}).json() == {"ok": True}
        mail.validity += 1
        check_mail()
        data = client.post("/api/search", json={"filters": {"source": "willhaben"}}).json()
        assert data["total"] == 1 and data["items"][0]["price"] == 475
        with Session() as db:
            x = db.scalar(select(Listing).filter_by(source="willhaben"))
            assert [v.price for v in x.history] == [570, 475]
            assert db.scalar(select(Mailbox)).last_uid == 5
            assert sorted(db.scalars(select(Notification.kind))) == ["drop", "new", "target"]
    finally:
        client.post("/api/willhaben/disconnect", json={})
    assert not client.get("/api/willhaben").json()["configured"]


def test_errors_and_transient_credentials(client, mail):
    assert (
        client.post("/api/willhaben/connect", json={**ACCOUNT, "provider": "localhost"}).status_code
        == 422
    )
    assert (
        client.post(
            "/api/willhaben/connect", json={**ACCOUNT, "folder": "INBOX\\r\\nBAD"}
        ).status_code
        == 422
    )
    mail.fail = True
    assert client.post("/api/willhaben/connect", json=ACCOUNT).json() == {"error": "authentication"}
    assert not client.get("/api/willhaben").json()["configured"]
    mail.fail = False
    try:
        assert client.post("/api/willhaben/connect", json=ACCOUNT).json() == {"ok": True}
        assert client.get("/api/willhaben").json()["mode"] == "session"
        assert Account(**ACCOUNT).fingerprint not in client.get("/api/willhaben").text
    finally:
        client.post("/api/willhaben/disconnect", json={})
    assert not os.getenv("WH_APP_PASSWORD")
