"""Parse trusted-format alert envelopes, never fetch a listing, link or image."""

import re
from email import policy
from email.parser import BytesParser
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit

from app.providers.imports import PRICE, Entry, safe_url
from app.services.parser import city

MAX_MAIL = 1_000_000
MAX_OFFERS = 50
SUBJECT = re.compile(
    r"suchagent|suchauftrag|neue.{0,40}(anzeige|angebot|treffer|inserat)|neue? .{0,30} für dich|search alert|new (?:ads|listings|matches)",
    re.I,
)
URL = re.compile(r"https://[^\s<>\"']+", re.I)
GIFT = re.compile(r"\bzu\s+verschenken\b|^(?:gratis|kostenlos)$", re.I | re.M)
PRODUCT = re.compile(
    r"^/iad/(?:kaufen-und-verkaufen/d|gebrauchtwagen/d|immobilien/[^/]+/[^/]+)/[^\s?#]*?(?:-|/|(?<=/))\d{6,14}$",
    re.I,
)
LOCATION = re.compile(
    r"^(?:AT[- ]|A-)?([1-9]\d{3}) +([A-ZÄÖÜ][a-zäöüß.-]+(?: +(?:am|an der|im|bei) +\w+)?)",
    re.M,
)
BOILERPLATE = re.compile(
    r"^(?:willhaben|zum (?:angebot|inserat)|zur anzeige|details?|jetzt ansehen|anzeige (?:ansehen|öffnen)|merkliste|kaufen|paylivery|versand|abholung|neu$|vor \d+|dein suchagent|mehr erfahren|alle anzeigen|anzeige$|(?:produkt|anzeigen)?bild$|foto$|hallo\b|liebe[r ]|guten tag|deine treffer)",
    re.I,
)


def accepted_envelope(raw: bytes) -> bool:
    """A narrow mailbox filter. The From header alone cannot prove authenticity."""
    message = BytesParser(policy=policy.default).parsebytes(raw, headersonly=True)
    if len(message.get_all("from", [])) != 1:
        return False
    senders = message["from"].addresses
    if len(senders) != 1 or not senders[0].username:
        return False
    host = senders[0].domain.lower()
    if host != "willhaben.at" and not host.endswith(".willhaben.at"):
        return False
    if any(
        re.search(r"\bdmarc\s*=\s*fail\b", str(a), re.I)
        for a in message.get_all("authentication-results", [])
    ):
        return False
    return (
        bool(SUBJECT.search(str(message.get("subject", ""))))
        or "suchagent" in senders[0].username.lower()
    )


def product_link(value: str) -> str | None:
    """Accept only direct product paths, including those encoded inside an official link."""
    if len(value) > 4096:
        return None
    try:
        parts = urlsplit(value)
        if parts.scheme != "https" or not parts.hostname or parts.netloc.lower() != parts.hostname:
            return None
        if parts.hostname != "willhaben.at" and not parts.hostname.endswith(".willhaben.at"):
            return None
        candidates = [value]
        if parts.query:
            candidates.extend(
                unquote(pair.partition("=")[2]) for pair in parts.query.split("&")[:16]
            )
        for url in candidates:
            try:
                direct = safe_url(url)
            except ValueError:
                continue
            if not direct:
                continue
            path = urlsplit(direct).path
            if PRODUCT.fullmatch(path) and not re.search(r"\.\.|%2e|%2f|%5c", path, re.I):
                return direct
    except ValueError:
        return None
    return None


def card(link, lines):
    """Retain four public offer fields only. Avoid storing an email body or signature."""
    lines = [" ".join(line.split()) for line in lines if line.strip()]
    if not lines or len(lines) > 60:
        return None
    if any(len(line) > 1000 or "\0" in line for line in lines):
        return None
    block = re.sub(r"(?<=\d)\n(?=€$|EUR$)", " ", "\n".join(lines), flags=re.M | re.I)
    lines = block.splitlines()
    amounts = {m[1] or m[2] for m in PRICE.finditer(block)}
    if not amounts and GIFT.search(block):
        amounts = {"0"}
    if len(amounts) != 1:
        return None
    place = city(block)
    if not place and (match := LOCATION.search(block)):
        place = match[2]
    for line in lines:
        title = PRICE.sub("", line).strip(" .,-·|:€")
        if (
            len(title) < 3
            or len(title) > 180
            or not any(c.isalpha() for c in title)
            or BOILERPLATE.search(title)
            or LOCATION.search(title)
            or "@" in title
            or "://" in title
            or title == place
            or SUBJECT.search(title)
            or GIFT.fullmatch(title)
        ):
            continue
        try:
            return Entry(title=title, price=amounts.pop(), city=place or "", url=link)
        except ValueError:
            return None
    return None


class AlertHTML(HTMLParser):
    """Resolve the smallest self-contained card with a single product link."""

    cards = {"a", "div", "tr", "td", "table", "article", "li", "section", "body"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.entries = {}
        self.skip = None
        self.buffer = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        if self.skip:
            return
        if tag in {"head", "script", "style", "noscript"}:
            self.skip = tag
            return
        attrs = dict(attrs)
        if tag in self.cards:
            if len(self.stack) > 80:
                raise ValueError("Invalid nesting")
            self.stack.append((tag, len(self.buffer), len(self.links)))
        if tag == "a" and (link := product_link(attrs.get("href") or "")):
            self.links.append(link)
        if tag == "img" and attrs.get("alt"):
            self.handle_data(attrs["alt"])

    def handle_data(self, data):
        if not self.skip and data.strip():
            self.buffer.append(data.strip())

    def handle_endtag(self, tag):
        if self.skip:
            if self.skip == tag:
                self.skip = None
            return
        if tag not in self.cards:
            return
        idx = next((i for i in reversed(range(len(self.stack))) if self.stack[i][0] == tag), None)
        if idx is None:
            return
        _, start, pos = self.stack[idx]
        del self.stack[idx:]
        if len(self.buffer) - start > 60 or len(self.links) - pos > 12:
            return
        links = set(self.links[pos:])
        if len(links) != 1:
            return
        link = links.pop()
        if existing := self.entries.get(link):
            if existing.city:
                return
        if entry := card(link, self.buffer[start:]):
            if not existing or (entry.city and entry.price == existing.price):
                self.entries[link] = entry
        if len(self.entries) > MAX_OFFERS:
            raise ValueError("Too many offers")


def plain_offers(body):
    body = body.replace("\r", "")
    if any(len(line) > 8192 for line in body.splitlines()):
        return
    blocks = re.split(r"\n[ \t]*\n", body)
    # Plain text generated from HTML may separate each element with a blank line.
    # Only join blocks if *all* links are on their own, without any adjacent price.
    if not any(
        URL.search(block) and (PRICE.search(block) or GIFT.search(block)) for block in blocks
    ):
        blocks = [body]
    for block in blocks:
        hits = [
            (m, link) for m in URL.finditer(block) if (link := product_link(m[0].rstrip(").,;]")))
        ]
        if len(hits) > MAX_OFFERS:
            continue
        if not hits:
            continue
        first = hits[0][0]
        before = block[: first.start()]
        link_first = not (PRICE.search(before) or GIFT.search(before))
        for i, (m, link) in enumerate(hits):
            if link_first:
                end = hits[i + 1][0].start() if i + 1 < len(hits) else len(block)
                fragment = block[m.end() : end]
                if not i:
                    fragment = block[: m.start()] + fragment
            else:
                start = hits[i - 1][0].end() if i else 0
                fragment = block[start : m.start()]
                if len(hits) == 1:
                    fragment += block[m.end() :]
            if entry := card(link, URL.sub("", fragment).splitlines()):
                yield entry


def parse_alert(raw: bytes) -> list[Entry]:
    if len(raw) > MAX_MAIL or not accepted_envelope(raw):
        return []
    message = BytesParser(policy=policy.default).parsebytes(raw)
    offers = {}
    for subtype in ("html", "plain"):
        part = message.get_body(preferencelist=(subtype,))
        if part is None or part.is_attachment():
            continue
        body = part.get_content()
        if subtype == "html":
            html = AlertHTML()
            html.feed(body)
            html.close()
            entries = html.entries.values()
        else:
            entries = plain_offers(body)
        for entry in entries:
            offers.setdefault(entry.url, entry)
            if len(offers) >= MAX_OFFERS:
                break
    return list(offers.values())
