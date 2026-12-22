import pytest

from app.providers.imports import Entry, extract, store_listings
from app.schemas.search import Search
from app.services.catalog import search
from app.services.parser import parse


@pytest.mark.parametrize(
    ("query", "category"),
    [
        ("кресло в вене бесплатно", "Sessel"),
        ("Бесплатное кресло в Вене", "Sessel"),
        ("Кресло даром, Вена", "Sessel"),
        ("бесплатный маленький диван в вене", "2-Sitzer"),
        ("маленький диван или кресло в Вене бесплатно", "2-Sitzer oder Sessel"),
        ("Вена, диван за 0 евро", "Sofa"),
        ("Zweisitzer in Wien zu verschenken", "2-Sitzer"),
        ("Gratis Fauteuil Wien", "Sessel"),
        ("Free small couch or armchair in Vienna", "2-Sitzer oder Sessel"),
    ],
)
def test_free_seating(query, category):
    f = parse(query)
    assert (f.city, f.max_price, f.category, f.model) == ("Wien", 0, category, None)


def test_free_shipping_is_not_a_free_item():
    assert parse("диван с бесплатной доставкой до 50 €").max_price == 50
    assert parse("sofa with free delivery").max_price is None
    assert parse("Sofa gratis Versand").max_price is None
    assert parse("Sofa 0,50 €").max_price == 0.5


def test_free_matches_only_relevant_offers(db):
    offers = [
        ("Fauteuil zum Abholen", 0, "Wien"),
        ("IKEA Ohrensessel", 0, "Wien"),
        ("Kleine Couch", 0, "Wien"),
        ("Sofa 2-Sitzer", 0, "Wien"),
        ("Zweisitzer", 0, "Wien"),
        ("Couch 3-Sitzer", 0, "Wien"),
        ("Sessel", 1, "Wien"),
        ("Sessel", 0, "Linz"),
        ("Sesselbezug", 0, "Wien"),
        ("Sofa Bezug", 0, "Wien"),
        ("Couchtisch", 0, "Wien"),
        ("Bürosessel", 0, "Wien"),
        ("Tisch", 0, "Wien"),
    ]
    rows = [
        extract(
            Entry(
                title=title,
                price=price,
                city=city,
                url=f"https://www.willhaben.at/iad/kaufen-und-verkaufen/d/demo-{9000000 + i}/",
            )
        )
        for i, (title, price, city) in enumerate(offers)
    ]
    # A previous import can have a generic category.
    rows[0].category = "Sonstiges"
    store_listings(db, rows)

    def hits(query):
        response = search(db, Search(query=query, filters={"source": "willhaben"}))
        return {x["title"] for x in response["items"]}

    seats = {title for title, _, _ in offers[:2]}
    compact = {title for title, _, _ in offers[2:5]}
    assert hits("кресло в Вене бесплатно") == seats
    assert hits("маленький диван бесплатно в Вене") == compact
    assert hits("диван даром в Вене") == compact | {"Couch 3-Sitzer"}
    assert hits("маленький диван или кресло бесплатно в Вене") == seats | compact
