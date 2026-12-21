import pytest
from fastapi.testclient import TestClient

from app.api.main import app
from app.repositories.catalog import inventory
from app.schemas.search import Search
from app.services.catalog import search
from app.services.ranking import benchmark


@pytest.mark.parametrize(
    "query",
    [
        "Найди MacBook Air M2 до 600 евро в Вене с 16 GB RAM, без повреждений и с хорошим аккумулятором",
        "Macbook Air M2 in Vienna under 600 with 16 GB RAM, no damage",
        "MacBook Air M2 bis 600 € in Wien mit 16 GB RAM ohne Schäden",
    ],
)
def test_query(db, query):
    result = search(db, Search(query=query))
    assert result["total"] >= 1
    assert all(
        x["price"] <= 600 and x["city"] == "Wien" and x["model"] == "MacBook Air M2"
        for x in result["items"]
    )
    first = result["items"][0]
    assert 0 < first["score"] <= 100
    assert first["score"] == sum(p[0] for p in first["parts"].values())


def test_comparison(db):
    pool = inventory(db)
    x = pool[0]
    assert benchmark(x, pool[:3])["saving"] is None
    assert benchmark(x, pool)["count"] == 12
    pool[1].price = 10000
    assert benchmark(x, pool)["count"] == 11
    assert benchmark(x, pool)["median"] < 800


def test_filter(db):
    assert search(db, Search(query="MacBook Air M2 32 GB RAM"))["total"] == 0
    assert search(db, Search(query="MacBook Air M3"))["total"] == 0
    assert (
        search(
            db,
            Search(
                filters={
                    "city": "Wien",
                    "radius_km": 25,
                    "excluded_features": ["ANC"],
                    "brand": "Sony",
                    "category": "Audio",
                }
            ),
        )["total"]
        == 0
    )


def test_rest():
    with TestClient(app) as c:
        assert c.get("/api/health").json()["ready"]
        assert (
            c.post("/api/search", json={"filters": {"min_price": 50, "max_price": 10}}).status_code
            == 422
        )
        assert c.get("/api/listings/10000").status_code == 404
        assert len(c.get("/api/listings/1").json()["history"]) > 1
        assert c.put("/api/favorites/1", json={}).json()["ids"] == [1]
        assert c.put("/api/favorites/1", json={}).json()["ids"] == [1]
        key = c.post("/api/saved", json={"name": "Test", "filters": {}}).json()["id"]
        assert c.delete(f"/api/saved/{key}").json()["deleted"] == key
        assert c.get("/api/workspace").json()["total"] == 144
        assert c.get("/api/workspace", headers={"Origin": "http://evil.example"}).status_code == 403
