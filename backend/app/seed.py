from sqlalchemy import select

from app.core.db import Session
from app.models import Listing, Saved, User
from app.providers.demo import PRODUCTS, DemoProvider
from app.workers.monitor import scan


def seed(db):
    if db.get(User, 1) is None:
        db.add(User(id=1))
        db.flush()
        for i, budget in [(0, 600), (1, 950), (3, 700)]:
            model = PRODUCTS[i][2]
            db.add(
                Saved(
                    name=model,
                    filters={"model": model, "max_price": budget, "source": "demo"},
                    target=budget - 50,
                )
            )
    if not db.scalar(select(Listing.id).where(Listing.source == "demo").limit(1)):
        db.add_all(DemoProvider().listings())
        db.flush()
        scan(db, baseline=True)
    db.flush()


if __name__ == "__main__":
    with Session.begin() as db:
        seed(db)
