from datetime import UTC, datetime

from sqlalchemy import (
    JSON,
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def now():
    return datetime.now(UTC)


class Base(DeclarativeBase):
    id: Mapped[int] = mapped_column(primary_key=True)
    created: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class User(Base):
    __tablename__ = "users"
    prefs: Mapped[dict] = mapped_column(JSON, default=dict)


def owner():
    return mapped_column(ForeignKey("users.id", ondelete="CASCADE"), default=1, index=True)


def item():
    return mapped_column(ForeignKey("listings.id", ondelete="CASCADE"), index=True)


class Listing(Base):
    __tablename__ = "listings"
    source: Mapped[str]
    external_id: Mapped[str]
    title: Mapped[str]
    description: Mapped[str]
    price: Mapped[float] = mapped_column(Numeric(12, 2, asdecimal=False), index=True)
    url: Mapped[str | None]
    city: Mapped[str] = mapped_column(index=True)
    category: Mapped[str]
    brand: Mapped[str]
    model: Mapped[str]
    condition: Mapped[str]
    delivery: Mapped[bool]
    photo: Mapped[int | None]
    attributes: Mapped[list["Attribute"]] = relationship(
        lazy="selectin", cascade="all, delete-orphan"
    )
    history: Mapped[list["Price"]] = relationship(
        lazy="selectin", order_by="Price.created,Price.id", cascade="all, delete-orphan"
    )
    __table_args__ = (
        UniqueConstraint("source", "external_id"),
        CheckConstraint("price>=0"),
        Index("ix_similar", "model", "condition", "source"),
        Index("ix_added", "created"),
    )


class Attribute(Base):
    __tablename__ = "listing_attributes"
    listing_id: Mapped[int] = item()
    name: Mapped[str]
    value: Mapped[str]
    __table_args__ = (UniqueConstraint("listing_id", "name"),)


class Price(Base):
    __tablename__ = "price_history"
    listing_id: Mapped[int] = item()
    price: Mapped[float] = mapped_column(Numeric(12, 2, asdecimal=False))
    __table_args__ = (CheckConstraint("price>=0"), Index("ix_changes", "listing_id", "created"))


class Saved(Base):
    __tablename__ = "saved_searches"
    user_id: Mapped[int] = owner()
    name: Mapped[str]
    filters: Mapped[dict] = mapped_column(JSON)
    target: Mapped[float | None]
    active: Mapped[bool] = mapped_column(default=True)
    __table_args__ = (CheckConstraint("target>=0"),)


class Match(Base):
    __tablename__ = "search_results"
    search_id: Mapped[int] = mapped_column(ForeignKey("saved_searches.id", ondelete="CASCADE"))
    listing_id: Mapped[int] = item()
    last_price: Mapped[float]
    __table_args__ = (UniqueConstraint("search_id", "listing_id"),)


class Favorite(Base):
    __tablename__ = "favorites"
    user_id: Mapped[int] = owner()
    listing_id: Mapped[int] = item()
    __table_args__ = (UniqueConstraint("user_id", "listing_id"),)


class Analysis(Base):
    __tablename__ = "ai_analyses"
    content_hash: Mapped[str] = mapped_column(unique=True)
    data: Mapped[dict] = mapped_column(JSON)


class Mailbox(Base):
    __tablename__ = "alert_mailboxes"
    fingerprint: Mapped[str] = mapped_column(unique=True)
    validity: Mapped[str] = mapped_column(default="")
    last_uid: Mapped[int] = mapped_column(BigInteger, default=0)
    paused: Mapped[bool] = mapped_column(default=False)
    state: Mapped[dict] = mapped_column(JSON, default=dict)


class Notification(Base):
    __tablename__ = "notifications"
    user_id: Mapped[int] = owner()
    listing_id: Mapped[int] = item()
    kind: Mapped[str]
    event_key: Mapped[str] = mapped_column(unique=True)
    price: Mapped[float]
    seen: Mapped[bool] = mapped_column(default=False)
    status: Mapped[str] = mapped_column(default="local")


class Run(Base):
    __tablename__ = "agent_runs"
    user_id: Mapped[int] = owner()
    mode: Mapped[str]
    tokens: Mapped[int] = mapped_column(default=0)
    status: Mapped[str] = mapped_column(default="running")
    duration_ms: Mapped[int] = mapped_column(default=0)


class Call(Base):
    __tablename__ = "tool_calls"
    run_id: Mapped[int | None] = mapped_column(
        ForeignKey("agent_runs.id", ondelete="CASCADE"), index=True
    )
    tool: Mapped[str]
    duration_ms: Mapped[int]
    status: Mapped[str]
    summary: Mapped[dict] = mapped_column(JSON)
