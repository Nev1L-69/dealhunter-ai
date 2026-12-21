from sqlalchemy import select

from app.models import Listing
from app.seed import seed


def test_demo_inventory(db):
    seed(db)
    rows = db.scalars(select(Listing)).all()
    assert len(rows) == 144
    assert all(x.source == "demo" and x.history[-1].price == x.price for x in rows)
    assert len(rows[0].history) > 1
