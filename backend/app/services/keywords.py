"""Interpret multilingual product phrases, keeping the marketplace query editable."""

import json
import re
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from threading import local

import snowballstemmer
from rapidfuzz.distance import DamerauLevenshtein

from app.providers import translation

_thread = local()
STOP = set("и для к с на в из под от of for the a an und für".split())
RU = re.compile("[а-яё]", re.I)
NORMAL = str.maketrans({"ё": "е", "ä": "ae", "ö": "oe", "ü": "ue"})
PREFACE = re.compile(
    r"^(?:(?:пожалуйста|найди(?:те)?|поищи|ищу|покажи(?:те)?|можешь|можно|купить|"
    r"я|бы|хотел[аи]?|хочу|мне|нуж(?:на|но|ен|ны)|себе|где|есть ли|"
    r"(?:что|како[ей]|какую|какая|какие)[ -](?:нибудь|то)|"
    r"looking for|please|show me|find|a|an|suche|finde|eine?n?)\b[ ,.!?]*)+",
    re.I,
)
CONSTRAINT = re.compile(
    r"(?<!\w)(?:(?:по цене |стоимостью )?(?:до|от|за|не дороже|не больше|максимум|"
    r"минимум|дешевле|бюджет|ab|bis(?: zu)?|from|under|up to|below|over|max(?:imum)?\.?|min|[<>])"
    r"\s*€?\s*\d+(?:[,.]\d+)?(?![\d.,])(?!\s*(?:см|мм|cm|mm|гб|gb|km|км))\s*(?:€|eur\w*|евро)?"
    r"|\d+(?:[.,]\d+)?\s*(?:€|eur\w*|евро|км|km)|€\s*\d+(?:[.,]\d+)?"
    r"|(?:только |с |без )?(?:самовывоз\w*|доставк\w*|versand|abholung|shipping|delivery|pickup only)\b"
    r"|(?:недорого|д[её]шево|пожалуйста|в хорошем состоянии|в отличном состоянии|как нов\w*|нов(?:ый|ое|ую|ая|ые)|б/у|wie neu|neu|new)\b)",
    re.I,
)
MODIFIERS = [
    (
        re.compile(r"\b(?:на колес(?:ик)?ах|с колес(?:ик)?ами|на роликах|auf rollen|on wheels)\b"),
        "Rollen",
    ),
    (re.compile(r"\b(?:черн\w*|black|schwarz\w*)\b"), "schwarz"),
    (re.compile(r"\b(?:бел(?:ый|ая|ую|ое|ые)|white|weiß\w*)\b"), "weiß"),
    (re.compile(r"\b(?:складн\w*|klappbar\w*|foldable)\b"), "klappbar"),
    (re.compile(r"\b(?:деревянн\w*|из дерева|wooden)\b"), "Holz"),
    (re.compile(r"\b(?:металлическ\w*|из металла)\b"), "Metall"),
]
RACK = "Kleiderständer"


def normalize(value):
    return value.casefold().translate(NORMAL)


def tokens(text):
    if not hasattr(_thread, "stem"):
        _thread.stem = snowballstemmer.stemmer("russian")
    return tuple(
        sorted(
            _thread.stem.stemWord(word) if RU.search(word) else normalize(word)
            for word in re.findall(r"\w+", text.lower().replace("ё", "е"))
            if word not in STOP
        )
    )


def load_products():
    products = json.loads(Path(__file__).with_name("products.json").read_text(encoding="utf-8"))
    index = {}
    vocab = defaultdict(set)
    for product in products:
        for name in product["names"] + product["de"]:
            key = tokens(name)
            index.setdefault(key, product["de"])
            for word in key:
                if RU.search(word):
                    vocab[len(word)].add(word)
    return index, vocab


_PRODUCT, _VOCAB = load_products()


def lookup(text):
    key = tokens(text)
    if key in _PRODUCT:
        return _PRODUCT[key]
    # Permit one typo in one sufficiently long Russian token. Never correct a SKU.
    if not 1 <= len(key) <= 6:
        return None
    alternatives = {}
    for i, word in enumerate(key):
        if len(word) < 4 or not RU.search(word) or any(c.isdigit() for c in word):
            continue
        for size in range(len(word) - 1, len(word) + 2):
            for candidate in _VOCAB.get(size, ()):
                if (
                    candidate == word
                    or DamerauLevenshtein.distance(word, candidate, score_cutoff=1) != 1
                ):
                    continue
                replacement = tuple(sorted((*key[:i], candidate, *key[i + 1 :])))
                if match := _PRODUCT.get(replacement):
                    alternatives[match[0]] = match
    return next(iter(alternatives.values())) if len(alternatives) == 1 else None


@lru_cache(maxsize=32)
def location_pattern(names):
    names = "|".join(re.escape(name) for name in names)
    return re.compile(r"\b(?:(?:в|по|из|in|около|рядом с)\s+)?(?:" + names + r")\b", re.I)


def product_words(query, locations):
    text = location_pattern(locations).sub(" ", query) if locations else query
    text = CONSTRAINT.sub(" ", text)
    text = re.sub(r"\s+", " ", text).strip(" .,/!?-")
    return PREFACE.sub("", text).strip(" .,/!?-").replace("ё", "е")


def interpreted(phrase):
    """Match the whole phrase before stripping optional product attributes."""
    if not phrase or len(phrase) > 160:
        return None
    if options := lookup(phrase):
        return options
    core = re.sub(r"\b(?:напольн\w*|отдельностоящ\w*|freestanding)\b", "", phrase)
    core = re.sub(
        r"\b(?:стойк\w*\s+)?(?:чтобы\s+)?(?:повесить|вешать|развесить|вешания)\s+(?:одежд\w*|вещи|куртк\w*|пальто)\b",
        "вешалка для одежды",
        core,
    )
    core = re.sub(r"\bригг[ауи]\b", "rigga", core)
    attributes = []
    for pattern, attribute in MODIFIERS:
        if pattern.search(core):
            core = pattern.sub(" ", core)
            attributes.append(attribute)
    if ikea := re.search(r"\b(?:ике[яаи]|ikea)(?:\s+rigga)?\b", core):
        core = core.replace(ikea[0], "")
        attributes.append("IKEA RIGGA" if "rigga" in ikea[0] else "IKEA")
    options = lookup(core)
    if "IKEA RIGGA" in attributes and not core.strip():
        return ["IKEA RIGGA", "Kleiderständer RIGGA"]
    if not options:
        return None
    if options[0] == RACK and "Rollen" in attributes:
        options = ["Kleiderständer", "Kleiderstange", "Rollgarderobe"]
    return [
        " ".join(
            [term] + [v for v in attributes if not (term == "Rollgarderobe" and v == "Rollen")]
        )
        for term in options
    ]


def translate_product(phrase):
    if not phrase or not RU.search(phrase):
        return None
    # A missing model must not silently broaden a search to every listing.
    result = translation.german(phrase)
    if not result:
        return [phrase[:100]]
    result = re.sub(r"^(?:der|die|das|eine?n?|den)\s+", "", result, flags=re.I)
    return lookup(result) or [result]


def title_words(text):
    words = re.findall(r"[^\W_]+", normalize(text))
    # Sellers use both single German compounds and separated words.
    return set(words) | {a + b for a, b in zip(words, words[1:], strict=False)}


def keyword_match(terms, title):
    words = title_words(title)
    for phrase in terms:
        parts = [
            w
            for w in re.findall(r"[^\W_]+", normalize(phrase))
            if w not in {"fuer", "mit", "zum", "von"}
        ]
        if parts and (
            "".join(parts) in words
            or all(term in words or term + "e" in words or term + "n" in words for term in parts)
        ):
            return True
    return False
