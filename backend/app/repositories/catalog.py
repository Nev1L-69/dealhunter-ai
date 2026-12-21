from sqlalchemy import select

from app.models import Listing


def inventory(db):
    return db.scalars(select(Listing).order_by(Listing.id)).all()


def get(db, model, key):
    record = db.get(model, key)
    if record is None:
        raise LookupError("Not found")
    return record
