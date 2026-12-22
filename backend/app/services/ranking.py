import math
import re
from datetime import UTC
from statistics import median

from app.models import now
from app.providers.demo import CITIES
from app.services.furniture import SEATING, seating_matches
from app.services.keywords import keyword_match
from app.services.parser import flat


def iso(value):
    return (
        value.replace(tzinfo=UTC).isoformat()
        if not value.tzinfo
        else value.astimezone(UTC).isoformat()
    )


def features(x):
    return {f.name: f.value for f in x.attributes}


def distance(a, b):
    if not a or not b:
        return None
    if a.casefold() == b.casefold():
        return 0
    if a not in CITIES or b not in CITIES:
        return None
    lat, lon = map(math.radians, CITIES[a])
    y, z = map(math.radians, CITIES[b])
    return round(
        12742
        * math.asin(
            math.sqrt(
                math.sin((y - lat) / 2) ** 2
                + math.cos(lat) * math.cos(y) * math.sin((z - lon) / 2) ** 2
            )
        ),
        1,
    )


def matches(x, f):
    if f.source == "willhaben" and x.source != "willhaben":
        return False
    if f.source != "all" and (f.source == "demo") != (x.source == "demo"):
        return False
    if (
        f.min_price is not None
        and x.price < f.min_price
        or f.max_price is not None
        and x.price > f.max_price
    ):
        return False
    if f.city and ((km := distance(f.city, x.city)) is None or km > (f.radius_km or 0)):
        return False
    if f.delivery_available is not None and x.delivery != f.delivery_available:
        return False
    if f.condition and f.condition != x.condition:
        return False
    if f.category in SEATING:
        if not seating_matches(f.category, x.title, x.category):
            return False
    elif f.category and flat(f.category) != flat(x.category):
        return False
    if f.brand and flat(f.brand) != flat(x.brand):
        return False
    if f.keywords and not keyword_match(f.keywords, x.title):
        return False
    if f.model and flat(f.model) not in flat(x.title + " " + x.model):
        return False
    a = features(x)

    def has(key):
        k = flat(key)
        if k in ("battery>=85", "goodbattery"):
            return int(a.get("battery", 0)) >= 85
        if k == "undamaged":
            return a.get("damage") == "no"
        if k == "damage":
            return a.get("damage") == "yes"
        if re.fullmatch(r"\d+(?:gb|tb)(?:ram|ssd)?", k):
            sizes = re.findall(
                r"(?<!\d)\d+\s*(?:gb|tb)(?:\s*(?:ram|ssd))?",
                (x.title + " " + a.get("spec", "") + " " + x.description).lower(),
            )
            return any(flat(size).startswith(k) for size in sizes)
        return k in flat(x.title + " " + a.get("spec", "") + " " + x.description)

    return all(map(has, f.required_features)) and not any(map(has, f.excluded_features))


def comparable(x):
    a = features(x)
    return (
        x.source == "demo",
        flat(x.brand),
        flat(x.model),
        flat(a.get("spec", "")),
        x.condition,
        a.get("damage"),
        int(a.get("battery", 0)) >= 85,
    )


def benchmark(x, pool):
    key = comparable(x)
    candidates = (
        [p for p in pool if p.id != x.id and p.price > 0 and comparable(p) == key]
        if key[2] and key[3] and x.condition != "unknown"
        else []
    )
    values = [p.price for p in candidates]
    if len(values) >= 4:
        mid = median(values)
        mad = median(abs(p - mid) for p in values)
        candidates = [p for p in candidates if abs(p.price - mid) <= max(3.5 * mad, mid * 0.1)]
    n = len(candidates)
    price = median(p.price for p in candidates) if n >= 3 else None
    return {
        "count": n,
        "median": price,
        "saving": round(price - x.price, 2) if price else None,
        "confidence": "high" if n >= 8 else "medium" if n >= 3 else "low",
        "as_of": now().isoformat(),
        "basis": "asking_prices",
        "peers": [p.id for p in candidates[:8]],
    }


def describe(x, pool, filters, home="Wien", full=False):
    market = benchmark(x, pool)
    km = distance(filters.city or home, x.city)
    a = features(x)
    discount = market["saving"] / market["median"] if market["median"] else None
    info = sum(
        [
            bool(x.city),
            bool(x.brand and x.model),
            bool(a.get("spec")),
            len(x.description) > 70,
            x.condition != "unknown",
        ]
    )
    # All the strict constraints were verified before a score is assigned.
    parts = {
        "price": (
            20 if discount is None else round(max(0, min(40, 20 + discount * 80))),
            40,
            {"discount": discount, "peers": market["count"]},
        ),
        "match": (25, 25, {"matched": True}),
        "condition": (
            {"new": 15, "excellent": 14, "good": 11, "fair": 6, "unknown": 3}[x.condition],
            15,
            {"state": x.condition},
        ),
        "distance": (
            5 if km is None else round(10 / (1 + km / 220)),
            10,
            {"km": km, "origin": filters.city or home},
        ),
        "confidence": (
            min(info * 2, {"low": 5, "medium": 8, "high": 10}[market["confidence"]]),
            10,
            {"fields": info, "confidence": market["confidence"]},
        ),
    }
    prev = x.history[-2].price if len(x.history) > 1 else None
    result = dict(
        id=x.id,
        title=x.title,
        price=x.price,
        previous=prev,
        city=x.city,
        condition=x.condition,
        source=x.source,
        delivery=x.delivery,
        category=x.category,
        brand=x.brand,
        model=x.model,
        photo=x.photo,
        attributes=a,
        created=iso(x.created),
        updated=iso(x.history[-1].created),
        score=sum(v[0] for v in parts.values()),
        parts=parts,
        market=market,
    )
    if full:
        result.update(
            description=x.description,
            url=x.url,
            history=[{"time": iso(p.created), "price": p.price} for p in x.history],
        )
    return result
