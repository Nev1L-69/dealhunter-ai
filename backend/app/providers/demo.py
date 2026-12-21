import json
from datetime import timedelta

from app.core.db import ROOT
from app.models import Attribute, Listing, Price, now
from app.providers.base import MarketplaceProvider

PRODUCTS = json.loads((ROOT / "fixtures/products.json").read_text(encoding="utf-8"))
CITIES = {
    "Wien": (48.21, 16.37),
    "Graz": (47.07, 15.44),
    "Linz": (48.31, 14.29),
    "Salzburg": (47.8, 13.04),
    "Innsbruck": (47.27, 11.4),
    "Klagenfurt": (46.62, 14.31),
    "St. Pölten": (48.2, 15.62),
    "Baden": (48.01, 16.23),
    "Mödling": (48.09, 16.28),
}
NOTES = [
    "Besichtigung abends nach Vereinbarung.",
    "Rechnung und Verpackung vorhanden.",
    "Privatverkauf wegen Umstieg.",
    "Abholung auch am Wochenende.",
    "Nichtraucherhaushalt. Fragen gerne per Nachricht.",
    "Vor Ort kann alles getestet werden.",
]


class DemoProvider(MarketplaceProvider):
    def listings(self):
        stamp = now()
        for i, (category, brand, model, spec, base, deal, desc) in enumerate(PRODUCTS):
            for j, factor in enumerate(
                [
                    0,
                    0.81,
                    0.9,
                    0.93,
                    0.95,
                    0.97,
                    0.99,
                    1,
                    1.02,
                    1.05,
                    1.07,
                    1.1,
                    1.14,
                    0.86,
                    0.72,
                    0.68,
                ]
            ):
                city = list(CITIES)[(i + j * 2) % len(CITIES)] if j != 1 else "Wien"
                age = (i * 3 + 1) if j == 0 else (i * 47 + j * 31) % 475 + 5
                price = round(base * factor) if j else deal
                condition = "excellent" if j < 13 else ("good" if j == 13 else "fair")
                battery = 96 - (i + j) % 9
                features = {"spec": spec, "damage": "no" if j < 14 else "yes"}
                state = (
                    "Sehr guter Zustand, keine Schäden."
                    if j < 13
                    else (
                        "Gut erhalten, normale Gebrauchsspuren."
                        if j == 13
                        else "Deutliche Kratzer am Gehäuse."
                    )
                )
                if i in (0, 2, 3, 7):
                    features["battery"] = str(battery)
                    state += f" Akkukapazität {battery} %."
                delivery = (j + i) % 4 != 3 and i != 4
                notes = NOTES[j % len(NOTES)]
                shipping = "Versand möglich." if delivery else "Nur Selbstabholung."
                changes = [(age, price)]
                if j % 3 == 0 or j == 1:
                    changes = [
                        (age + 24 * days, price + round(base * extra))
                        for days, extra in [
                            (18, 0.18),
                            (11, 0.14),
                            (7, 0.09),
                            (3, 0.07),
                            (1, 0.05),
                            (0, 0),
                        ]
                    ]
                yield Listing(
                    source="demo",
                    external_id=f"demo-{i}-{j}",
                    category=category,
                    brand=brand,
                    model=model,
                    photo=i,
                    title=f"{brand} {model}",
                    description=f"{desc} {spec}. {state} {notes} {shipping}",
                    city=city,
                    price=price,
                    condition=condition,
                    delivery=delivery,
                    created=stamp - timedelta(hours=changes[0][0]),
                    attributes=[Attribute(name=k, value=v) for k, v in features.items()],
                    history=[
                        Price(price=p, created=stamp - timedelta(hours=h)) for h, p in changes
                    ],
                )
