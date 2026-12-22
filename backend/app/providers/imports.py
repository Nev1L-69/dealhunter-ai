import csv
import hashlib
import io
import json
import re
from datetime import UTC
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, field_validator
from sqlalchemy import select

from app.models import Attribute, Listing, Price
from app.providers.base import MarketplaceProvider
from app.providers.demo import PRODUCTS
from app.schemas.search import Data, Money, Term
from app.services.parser import city, flat, parse


def safe_url(url):
    if not url:
        return None
    if len(url) > 1024 or re.search(r"[\s\\\x00-\x1f\x7f]", url):
        raise ValueError("Invalid link")
    parts = urlsplit(url)
    if (
        parts.scheme != "https"
        or parts.netloc.lower() not in ("www.willhaben.at", "willhaben.at")
        or not parts.path.startswith("/iad/")
        or parts.path.startswith("/iad//")
    ):
        raise ValueError("Only Willhaben HTTPS listings")
    return "https://www.willhaben.at" + parts.path.rstrip("/")


class ImportRequest(Data):
    format: Literal["text", "JSON", "CSV", "willhaben", "json", "csv"]
    content: str = Field(min_length=1, max_length=300000)
    url: str | None = None
    _safe = field_validator("url")(safe_url)


class Entry(Data):
    title: str = Field(min_length=2, max_length=180)
    price: Money
    description: str = Field(default="", max_length=10000)
    url: str | None = None
    city: str = Field(default="", max_length=100)
    brand: str = Field(default="", max_length=100)
    model: str = Field(default="", max_length=100)
    spec: str = Field(default="", max_length=150)
    category: str = Field(default="", max_length=100)
    condition: Literal["new", "excellent", "good", "fair", "unknown"] = "unknown"
    delivery: bool | None = None
    external_id: Term | None = None
    _safe = field_validator("url")(safe_url)

    @field_validator("price", mode="before")
    @classmethod
    def euro(cls, v):
        if not isinstance(v, str):
            return v
        number = re.sub(r"(?i)€|EUR|\s|,-", "", v)
        if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?", number):
            number = number.replace(".", "")
        return number.replace(",", ".")


NUMBER = r"\d+(?:\.\d{3})*(?:[,.]\d{1,2})?"
CURRENCY = r"(?:EUR|€)"
PRICE = re.compile(rf"(?:{CURRENCY}\s*({NUMBER})|(?<!\w)({NUMBER})(?:,-)?[ \t]*{CURRENCY})", re.I)
LINK = re.compile(r"https?://[^\s<>]+", re.I)


def pasted(text, url=None):
    if match := LINK.search(text):
        url = url or match[0]
    text = LINK.sub("", text)
    price = PRICE.search(text)
    if not price:
        raise ValueError("Missing price")
    body = PRICE.sub("", text).strip(" \n\r·,-")
    lines = [line.strip(" ·,-") for line in body.splitlines() if line.strip(" ·,-")]
    if not lines:
        raise ValueError("Missing title")
    return {
        "title": lines[0],
        "price": price[1] or price[2],
        "description": "\n".join(lines[1:]),
        "city": city(text) or "",
        "url": url,
    }


def extract(e: Entry):
    text = e.title + " " + e.description
    lower = text.lower()
    fields = parse(e.title, listing=True)
    brand = e.brand or fields.brand or ""
    model = e.model or fields.model or e.title
    category = (
        e.category
        or fields.category
        or next((p[0] for p in PRODUCTS if p[2] == model), "Sonstiges")
    )
    delivery = (
        e.delivery
        if e.delivery is not None
        else "kein versand" not in lower
        and bool(
            re.search(r"versand möglich|lieferung möglich|inkl\. versand|shipping available", lower)
        )
    )
    negative = re.sub(
        r"\b(?:keine?|ohne) (?:schäden|kratzer|mängel|defekte?)|nicht beschädigt|unbeschädigt",
        "",
        lower,
    )
    damage = (
        "yes"
        if re.search(r"defekt|beschädigt|kratzer|gebrochen|riss|kaputt|schäden", negative)
        else ("no" if negative != lower or "unbeschädigt" in lower else "unknown")
    )
    cond = e.condition
    if damage == "yes":
        cond = "fair"
    elif cond == "unknown":
        if re.search(r"wie neu|sehr gut|neuwertig", lower):
            cond = "excellent"
        elif "guter zustand" in lower:
            cond = "good"
        elif re.search(r"\bneu\b|originalverpackt", lower):
            cond = "new"
    attrs = {"damage": damage}
    specs = re.findall(r"\b\d+\s*(?:GB|TB|MP|mm)(?:\s*(?:SSD|RAM))?\b", text, re.I)
    if spec := e.spec or " · ".join(specs):
        attrs["spec"] = spec
    if m := re.search(r"(?:akku\w*|batter\w*|battery)\D{0,15}(\d{1,3})\s*%", lower):
        if int(m[1]) <= 100:
            attrs["battery"] = m[1]
    source = "willhaben" if e.url else "manual"
    canonical = re.search(r"(\d{6,})$", e.url or "")
    identity = (
        (canonical[1] if canonical else e.url)
        or e.external_id
        or flat(e.title + "|" + e.city + "|" + attrs.get("spec", ""))
    )
    return Listing(
        source=source,
        external_id=hashlib.sha256(identity.encode()).hexdigest(),
        title=e.title,
        description=e.description,
        price=round(e.price, 2),
        url=e.url,
        city=e.city or city(text) or "",
        category=category,
        brand=brand,
        model=model,
        condition=cond,
        delivery=delivery,
        attributes=[Attribute(name=k, value=v) for k, v in attrs.items()],
    )


class ManualImportProvider(MarketplaceProvider):
    def __init__(self, data: ImportRequest):
        self.data = data

    def rows(self):
        text = self.data.content.lstrip("\ufeff")
        if self.data.format.lower() == "json":
            rows = json.loads(text)
            return rows if isinstance(rows, list) else [rows]
        if self.data.format.lower() == "csv":
            try:
                delimiter = ";" if ";" in text.splitlines()[0] else ","
                return list(csv.DictReader(io.StringIO(text), delimiter=delimiter))
            except (csv.Error, IndexError) as exc:
                raise ValueError("CSV error") from exc
        return [pasted(text, self.data.url)]

    def listings(self):
        rows = self.rows()
        if not 1 <= len(rows) <= 100:
            raise ValueError("Import 1 to 100 offers")
        for raw in rows:
            if not isinstance(raw, dict):
                raise ValueError("Expected object")
            if len(rows) == 1 and self.data.url:
                raw["url"] = self.data.url
            yield extract(Entry.model_validate(raw))


class WillhabenProvider(ManualImportProvider):
    """Parse user-supplied Suchagent snippets, separated by blank lines. Never fetch a page."""

    def rows(self):
        chunks = re.split(r"\r?\n\s*\r?\n", self.data.content)
        records = [
            pasted(c, self.data.url if len(chunks) == 1 else None)
            for c in chunks
            if PRICE.search(c)
        ]
        if not records or not all(r["url"] for r in records):
            raise ValueError("Each item needs a link")
        return records


def ingest(db, data):
    provider = WillhabenProvider(data) if data.format == "willhaben" else ManualImportProvider(data)
    return store_listings(db, provider.listings())


def store_listings(db, listings, *, received=None):
    ids = []
    for new in listings:
        x = db.scalar(
            select(Listing)
            .filter_by(source=new.source, external_id=new.external_id)
            .with_for_update()
        )
        if not x:
            x = new
            if received:
                x.created = received
            db.add(x)
        elif received:
            # Brief alerts can refresh prices but must not erase richer manual details.
            if x.history:
                latest = x.history[-1].created
                if (latest if latest.tzinfo else latest.replace(tzinfo=UTC)) >= received:
                    continue
            if x.price == new.price and (x.city or not new.city):
                continue
            x.price = new.price
            x.city = x.city or new.city
        else:
            for field in (
                "title",
                "description",
                "category",
                "brand",
                "model",
                "condition",
                "delivery",
                "price",
                "city",
                "url",
            ):
                setattr(x, field, getattr(new, field))
            x.attributes.clear()
            db.flush()
            x.attributes = list(new.attributes)
        if not x.history or x.history[-1].price != x.price:
            x.history.append(Price(price=x.price, **({"created": received} if received else {})))
        db.flush()
        ids.append(x.id)
    return {"ids": list(dict.fromkeys(ids))}
