from sqlalchemy import select

from app.core.db import Session
from app.models import Match, Notification, Saved, User
from app.repositories.catalog import inventory
from app.schemas.search import Filters
from app.services.catalog import preferences
from app.services.ranking import matches


def scan(db, baseline=False, only=None):
    # Serialize monitor ticks and concurrent imports on PostgreSQL.
    db.scalar(select(User).where(User.id == 1).with_for_update())
    active = [only] if only else db.scalars(select(Saved).where(Saved.active)).all()
    prefs = preferences(db)
    pool = inventory(db)
    seen = set(db.scalars(select(Notification.event_key)))
    for saved in active:
        prior = {m.listing_id: m for m in db.scalars(select(Match).filter_by(search_id=saved.id))}
        f = Filters.model_validate(saved.filters)
        for x in pool:
            previous = prior.get(x.id)
            if not matches(x, f):
                if previous:
                    previous.last_price = x.price
                continue
            was = previous.last_price if previous else None
            if previous:
                previous.last_price = x.price
            else:
                db.add(Match(search_id=saved.id, listing_id=x.id, last_price=x.price))
            if baseline or not prefs.alerts:
                continue
            kinds = []
            if was is None:
                kinds.append("new")
            elif x.price < was:
                kinds.append("drop")
            if (
                saved.target is not None
                and x.price <= saved.target
                and (was is None or was > saved.target)
            ):
                kinds.append("target")
            for kind in kinds:
                key = f"{kind}:{x.id}:" + ("first" if kind == "new" else str(x.history[-1].id))
                if key in seen:
                    continue
                db.add(
                    Notification(
                        listing_id=x.id,
                        kind=kind,
                        event_key=key,
                        price=x.price,
                        status="pending" if prefs.telegram else "local",
                    )
                )
                seen.add(key)
    db.flush()


def tick():
    with Session.begin() as db:
        scan(db)
