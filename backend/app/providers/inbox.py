"""Read bounded Suchagent deliveries over IMAPS. Only headers are requested for non-alerts."""

import hashlib
import imaplib
import re
import ssl
import time
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from typing import Literal

from pydantic import Field, SecretStr, field_validator

from app.providers.alerts import MAX_MAIL, accepted_envelope, parse_alert
from app.providers.imports import extract
from app.schemas.search import Data

SERVERS = {
    "gmail": "imap.gmail.com",
    "icloud": "imap.mail.me.com",
    "gmx": "imap.gmx.net",
    "web.de": "imap.web.de",
    "yahoo": "imap.mail.yahoo.com",
    "fastmail": "imap.fastmail.com",
    "posteo": "posteo.de",
}
BATCH = 20
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


class Account(Data):
    provider: Literal["gmail", "icloud", "gmx", "web.de", "yahoo", "fastmail", "posteo"] = "gmail"
    user: str = Field(min_length=3, max_length=254, pattern=r"^[a-zA-Z0-9_.+'-]+@[a-zA-Z0-9.-]+$")
    password: SecretStr = Field(min_length=1, max_length=256)
    folder: str = Field(default="INBOX", pattern=r"^[a-zA-Z0-9_ ./-]{1,80}$")

    @field_validator("password")
    @classmethod
    def printable(cls, value):
        if not re.fullmatch(r"[ -~]+", value.get_secret_value()):
            raise ValueError("Invalid app password")
        return value

    @property
    def fingerprint(self):
        return hashlib.sha256(
            f"{self.provider}\0{self.user.lower()}\0{self.folder}".encode()
        ).hexdigest()


class InboxError(Exception):
    """Only predefined short error codes may cross the provider boundary."""


def ok(result):
    tag, data = result
    if tag != "OK" or not data:
        raise InboxError("protocol")
    return data


def fetch(client, uid, command):
    packets = ok(client.uid("fetch", str(uid), command))
    for part in packets:
        if isinstance(part, tuple) and len(part) == 2 and isinstance(part[1], bytes):
            return part
    raise InboxError("protocol")


def read_alert(client, uid):
    info, headers = fetch(
        client,
        uid,
        "(RFC822.SIZE INTERNALDATE BODY.PEEK[HEADER.FIELDS (FROM SUBJECT AUTHENTICATION-RESULTS)]<0.16384>)",
    )
    size = re.search(rb"RFC822\.SIZE (\d+)", info, re.I)
    if not size:
        raise InboxError("protocol")
    if int(size[1]) > MAX_MAIL:
        return "skipped", None, []
    try:
        if not accepted_envelope(headers):
            return "ignored", None, []
    except (ValueError, TypeError, AttributeError, IndexError):
        return "skipped", None, []
    stamp = re.search(rb'INTERNALDATE "([^"]+)"', info, re.I)
    if not stamp:
        raise InboxError("protocol")
    received = parsedate_to_datetime(stamp[1].decode("ascii").replace("-", " ", 2)).astimezone(UTC)
    _, body = fetch(client, uid, f"(BODY.PEEK[]<0.{MAX_MAIL}>)")
    if len(body) != int(size[1]):
        raise InboxError("incomplete")
    try:
        offers = []
        for entry in parse_alert(body):
            try:
                offers.append(extract(entry))
            except ValueError:
                # A malformed listing must not discard the other listings in this digest.
                continue
    except (
        ValueError,
        TypeError,
        LookupError,
        RecursionError,
        AttributeError,
        AssertionError,
        OverflowError,
    ):
        return "skipped", received, []
    return "parsed" if offers else "skipped", received, offers


def deliveries(account, validity, last_uid):
    """Yield in UID order. Caller commits each batch item before advancing its cursor."""
    deadline = time.monotonic() + 18
    try:
        with imaplib.IMAP4_SSL(
            SERVERS[account.provider], 993, ssl_context=ssl.create_default_context(), timeout=10
        ) as client:
            client.debug = 0
            pwd = account.password.get_secret_value()
            if account.provider == "gmail":
                pwd = pwd.replace(" ", "")
            try:
                client.login(account.user, pwd)
            except imaplib.IMAP4.error:
                raise InboxError("authentication") from None
            if client.select(f'"{account.folder}"', readonly=True)[0] != "OK":
                raise InboxError("folder")
            marker = client.response("UIDVALIDITY")[1][0]
            if not marker or not marker.isdigit():
                raise InboxError("protocol")
            current = marker.decode("ascii")
            start = last_uid if current == validity else 0
            if start:
                criteria = ["UID", f"{start + 1}:*"]
            else:
                since = datetime.now(UTC) - timedelta(days=30)
                criteria = ["SINCE", f"{since.day:02}-{MONTHS[since.month - 1]}-{since.year}"]
            data = ok(client.uid("search", None, *criteria, "FROM", '"willhaben.at"'))
            ids = sorted(
                {int(uid) for uid in (data[0] or b"").split() if uid.isdigit() and int(uid) > start}
            )
            for uid in ids[:BATCH]:
                if time.monotonic() >= deadline:
                    break
                yield current, uid, *read_alert(client, uid)
    except InboxError:
        raise
    except (OSError, imaplib.IMAP4.error, EOFError) as exc:
        raise InboxError("connection") from exc
