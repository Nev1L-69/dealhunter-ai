from sqlalchemy import select

from app.models import Favorite, Listing, Saved, User
from app.repositories.catalog import get, inventory
from app.schemas.search import Filters, Preferences
from app.services.parser import parse
from app.services.ranking import comparable, describe, iso, matches


def preferences(db):
    return Preferences.model_validate(get(db, User, 1).prefs)


def search(db, request, *, workspace=False):
    f = parse(request.query, request.filters)
    home = preferences(db).city
    pool = inventory(db)
    groups = {}
    for x in pool:
        groups.setdefault(comparable(x), []).append(x)
    rows = [describe(x, groups[comparable(x)], f, home) for x in pool if matches(x, f)]
    rows.sort(key=lambda i: (i["score"], i["updated"]), reverse=True)
    return {
        "items": rows if workspace else rows[: request.limit],
        "total": len(rows),
        "filters": f.model_dump(),
    }


def detail(db, key, f=None):
    f = f or Filters()
    x = get(db, Listing, key)
    if not matches(x, f):
        raise ValueError("Outside search constraints")
    return describe(x, inventory(db), f, preferences(db).city, True)


def draft(db, key):
    get(db, Listing, key)
    return {
        "draft": "Guten Tag! Ist der Artikel noch verfügbar? Gibt es Mängel oder Gebrauchsspuren, die ich vor einer Besichtigung kennen sollte? Vielen Dank und freundliche Grüße!",
        "sent": False,
    }


def saved(db):
    return [
        {
            "id": x.id,
            "name": x.name,
            "filters": x.filters,
            "active": x.active,
            "target": x.target,
            "created": iso(x.created),
        }
        for x in db.scalars(select(Saved).order_by(Saved.id.desc()))
    ]


def save(db, data):
    from app.workers.monitor import scan

    f = data.filters.model_dump(exclude_none=True)
    for entry in saved(db):
        if entry["filters"] == f and entry["name"] == data.name and entry["target"] == data.target:
            return entry
    x = Saved(name=data.name, filters=f, target=data.target)
    db.add(x)
    db.flush()
    scan(db, baseline=True, only=x)
    return saved(db)[0]


def remove(db, key):
    db.delete(get(db, Saved, key))
    return {"deleted": key}


def favorites(db):
    return list(db.scalars(select(Favorite.listing_id).order_by(Favorite.id.desc())))


def favorite(db, key, enabled=True):
    get(db, Listing, key)
    value = db.scalar(select(Favorite).where(Favorite.listing_id == key))
    if enabled and not value:
        db.add(Favorite(listing_id=key))
    if not enabled and value:
        db.delete(value)
    db.flush()
    return {"ids": favorites(db)}
