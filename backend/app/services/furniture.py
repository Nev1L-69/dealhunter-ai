"""Map seating requests and Austrian listing titles to the same search categories."""

import re

SEATING = {"Sessel", "Sofa", "2-Sitzer", "Sofa oder Sessel", "2-Sitzer oder Sessel"}

ARMCHAIR = re.compile(
    r"\b(?:кресл(?:о|а|у|ом|е|ах)?|arm[ -]?chairs?|fauteuils?|faut[eö]ls?|po[äa]ng|"
    r"(?:ohr(?:en)?|fernseh|lese|relax|polster|schaukel|leder|club|lounge|ru[h]?e|"
    r"schlaf|schwing|massag[e]?)?[- ]?sesseln?)\b",
    re.I,
)
SOFA = re.compile(
    r"\b(?:диван\w*|соф[ауые]|кушетк\w*|love[ -]?seats?|"
    r"(?:schlaf|wohn|leder|eck|auszieh|mini|bett|klapp)?[- ]?(?:sofas?|couch(?:es)?))\b",
    re.I,
)
TWO_SEAT = re.compile(
    r"\b(?:(?:zwei|2)[\s-]*sitzer(?:sofa|couch)?|(?:two|2)[\s-]*seaters?|"
    r"love[ -]?seat[s]?|(?:двух|дву|2-?х?)[\s-]*местн\w*|мини[- ]?диван\w*)\b",
    re.I,
)
SMALL = re.compile(
    r"\b(?:маленьк\w*|небольш\w*|компактн\w*|малогабаритн\w*|мини|"
    r"klein(?:e[smnr]?)?|kompakt(?:e[smnr]?)?|mini(?:sofa|couch)?|2er|zweier|small|compact)\b",
    re.I,
)
ACCESSORY = re.compile(
    r"\b(?:bezüge?|bezug|überwurf|schonbezug|husse[n]?|kissen|überzug|"
    r"covers?|чех\w*|подушк\w*|диванный столик|couch tisch)\b",
    re.I,
)


def seating_category(text: str) -> str | None:
    if ACCESSORY.search(text):
        return None
    chair = ARMCHAIR.search(text)
    two = TWO_SEAT.search(text)
    if SOFA.search(text) or (two and not chair):
        kind = "2-Sitzer" if two or SMALL.search(text) else "Sofa"
        return kind + " oder Sessel" if chair else kind
    return "Sessel" if chair else None


def seating_matches(requested: str, title: str, category: str) -> bool:
    # Also handle offers that predate seating support or have a broad manual category.
    actual = seating_category(title)
    if not actual and category in SEATING and not ACCESSORY.search(title):
        actual = category
    possibilities = set(actual.split(" oder ")) if actual else set()
    if "2-Sitzer" in possibilities:
        possibilities.add("Sofa")
    return bool(possibilities.intersection(requested.split(" oder ")))
