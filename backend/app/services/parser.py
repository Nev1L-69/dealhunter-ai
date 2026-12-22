import re

from app.providers.demo import CITIES, PRODUCTS
from app.schemas.search import Filters
from app.services.furniture import seating_category
from app.services.keywords import interpreted, product_words, translate_product


def flat(s):
    return re.sub(r"[\s\-·.,]+", "", s.casefold())


ALIASES = {
    "Wien": ["vienna", "вене", "вена", "вену"],
    "Graz": ["грац", "граце"],
    "Linz": ["линц", "линце"],
    "Salzburg": ["зальцбург", "зальцбурге"],
    "Innsbruck": ["инсбрук", "инсбруке"],
    "Klagenfurt": ["клагенфурт", "клагенфурте"],
    "St. Pölten": ["санкт-пёльтен", "санкт-пёльтене", "санкт-пельтен", "санкт-пельтене"],
    "Baden": ["баден", "бадене"],
    "Mödling": ["мёдлинг", "мёдлинге", "медлинг", "медлинге"],
}
TYPES = {
    "Laptop": ["ноутбук", "ноутбуки", "notebook", "laptop"],
    "Kamera": ["камера", "камеру", "camera", "фотоаппарат"],
    "Audio": ["headphones", "наушники", "kopfhörer"],
    "Smartphone": ["phone", "телефон", "смартфон"],
    "Fahrrad": ["велосипед", "bike", "gravelbike"],
    "Konsole": ["консоль", "console"],
    "Uhr": ["часы", "smartwatch"],
    "Küche": ["кофемашина", "kaffeevollautomat", "espresso"],
}
FREE = re.compile(
    r"\b(?:бесплатн(?:о|ой|ая|ую|ые|ый|ое|ых|ого|ым|ыми)|(?:за *)?даром|в дар|"
    r"zu verschenken|gratis|kostenlos(?:e[smnr]?)?|umsonst|for free|free|за 0(?![.,]\d))\b"
    r"(?![\s-]*(?:достав|пересыл|versand|lieferung|shipping|delivery|pick[ -]?up))",
    re.I,
)


def detect(s, words):
    for name, aliases in words.items():
        for w in [name.lower(), *aliases]:
            if re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", s.lower()):
                return name
    return None


def city(s):
    return detect(s, {n: ALIASES.get(n, []) for n in CITIES})


def parse(query: str, manual: Filters | None = None, *, listing=False) -> Filters:
    s = query.lower().replace("гб", "gb").replace("макбук", "macbook").replace("айфон", "iphone")
    d = {}
    if c := city(s):
        d["city"] = c
    if t := seating_category(s) or detect(s, TYPES):
        d["category"] = t
    if m := re.search(r"(\d{1,4})\s*(км|km)", s):
        d["radius_km"] = int(m[1])
    for key, prefix in [
        ("min_price", r"от|ab|from|over|mindestens|min|>"),
        (
            "max_price",
            r"до|за|не дороже|не больше|максимум|бюджет|дешевле|bis(?: zu)?|under|up to|below|max(?:imum)?\.?|<",
        ),
    ]:
        if m := re.search(
            r"(?<!\w)(?:"
            + prefix
            + r")\s*€?\s*(\d+(?:[,.]\d{1,2})?)\b(?!\s*(?:км|km|gb|см|мм|cm|mm))",
            s,
        ):
            d[key] = float(m[1].replace(",", "."))
    if "max_price" not in d and "min_price" not in d:
        if m := re.search(r"(\d+(?:[,.]\d{1,2})?)\s*(?:€|eur|евро)|€\s*(\d+(?:[,.]\d{1,2})?)", s):
            d["max_price"] = float((m[1] or m[2]).replace(",", "."))
    if FREE.search(s) and not re.search(
        r"\b(?:доставк\w*|shipping|delivery|versand) (?:бесплатно|gratis|free|kostenlos)\b", s
    ):
        d["max_price"] = 0
        s = FREE.sub(" ", s).strip()
    if re.search("самовывоз|abholung|pickup only|без доставки|kein versand", s):
        d["delivery_available"] = False
    elif re.search("достав|versand|shipping|delivery", s):
        d["delivery_available"] = True
    if re.search(r"\b(new|neu|новый|новое|новая|новую|новые)\b", s):
        d["condition"] = "new"
    if re.search("wie neu|excellent|sehr gut|отличн|как нов", s):
        d["condition"] = "excellent"
    required = []
    for n, unit in re.findall(r"(\d+)\s*gb\s*(ram|ssd)?", s):
        required.append(f"{n} GB {unit}".strip())
    if re.search(r"хорош\w* (?:аккум|батар)|good battery|gut\w* akku", s):
        required.append("battery>=85")
    if re.search(
        r"без (?:поврежд|дефект|царапин)|unbeschädigt|ohne (?:schäden|kratzer|defekt)|(?:without|no) damage",
        s,
    ):
        required.append("undamaged")
        d["excluded_features"] = ["damage"]
    for token in ["anc", "bluetooth", "gps", "oled", "5g"]:
        if re.search(r"\b" + token + r"\b", s):
            if re.search(r"(?:без|ohne|without) " + token, s):
                d.setdefault("excluded_features", []).append(token)
            else:
                required.append(token)
    if required:
        d["required_features"] = required
    for _, brand, model, *_ in PRODUCTS:
        if (
            flat(model) in flat(s)
            or (model == "PlayStation 5" and "ps5" in s)
            or (model == "Alpha 7 III" and "a7iii" in flat(s))
        ):
            d.update(brand=brand, model=model)
            break
        if brand.lower() in s:
            d["brand"] = brand
    phrase = ""
    if (
        not listing
        and s.strip()
        and not d.get("model")
        and not (manual and (manual.keywords or manual.model or manual.category))
    ):
        names = (c, *ALIASES.get(c, ())) if c else ()
        phrase = product_words(s, names)
        if words := interpreted(phrase):
            d.pop("category", None)
            d["keywords"] = words
    if not d.get("model") and not d.get("keywords") and not (manual and manual.keywords):
        if m := re.search(
            r"\b(macbook(?: air| pro)?(?: m\d)?|iphone(?: \d+(?: pro)?)?|switch|nuroad|playstation|magnifica)\b",
            s,
        ):
            d["model"] = m[1]
        elif (
            not d.get("category")
            and not d.get("brand")
            or re.search(r"\b(?:m[1-9]|galaxy|thinkpad)\b", s)
        ):
            clean = re.split(
                r"\s+(?:до|от|в|in|bis|under|up to|below|with|mit|без|с|ab|for|€|\d+ ?(?:€|eur|евро))\s*",
                s,
            )[0]
            clean = re.sub(
                r"^(?:(?:найди|ищу|покажи|find|me|a|an|suche|finde|ein|eine|пожалуйста)\s+)+",
                "",
                clean,
            ).strip()
            if words := translate_product(phrase):
                d["keywords"] = words
            elif clean and not (
                city(clean) or re.match(r"^(до|от|до |bis|under|в |in |max|ab|€|\d+)", clean)
            ):
                d["model"] = clean[:100]
    if manual:
        if manual.model or manual.category:
            d.pop("keywords", None)
        d.update(manual.model_dump(exclude_unset=True, exclude_none=True))
    return Filters.model_validate(d)
