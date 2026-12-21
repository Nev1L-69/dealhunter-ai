import logging
import os

from aiogram import Bot, Dispatcher
from aiogram.types import Message
from aiogram.utils.token import TokenValidationError
from sqlalchemy import select

from app.core.db import Session
from app.models import Listing, Notification
from app.schemas.search import Search
from app.services.catalog import favorites, preferences, saved, search


def authorized(message, chat_id):
    return (
        message.chat.type == "private"
        and str(message.chat.id) == str(chat_id)
        and message.from_user
        and str(message.from_user.id) == str(chat_id)
    )


def reply(db, text):
    cmd, _, body = text.partition(" ")
    cmd = cmd.split("@")[0]
    if cmd == "/start":
        return "DealHunter AI · /search /saved /favorites /alerts /settings"
    if cmd == "/saved":
        return (
            "\n".join(f"{r['name']} · {'on' if r['active'] else 'off'}" for r in saved(db)) or "—"
        )
    if cmd == "/favorites":
        return (
            "\n".join(
                f"{x.title} · {x.price:g} € [{x.source}]"
                for i in favorites(db)[:20]
                if (x := db.get(Listing, i))
            )
            or "—"
        )
    if cmd == "/settings":
        p = preferences(db)
        return f"{p.language} · {p.city} · Telegram {'on' if p.telegram else 'off'} · Edit in DealHunter → Settings"
    if cmd == "/alerts":
        return (
            "\n".join(
                render(x, db.get(Listing, x.listing_id))
                for x in db.scalars(select(Notification).order_by(Notification.id.desc()).limit(10))
            )
            or "—"
        )
    if cmd == "/search" and not body:
        return "/search MacBook Air M2 bis 600 € in Wien"
    query = body if cmd == "/search" else text
    results = search(db, Search(query=query, limit=5))
    return (
        "\n\n".join(
            f"[{x['source']}] {x['title']} · {x['city']}\n{x['price']:g} € · {x['score']}/100 · #{x['id']}"
            for x in results["items"]
        )
        or "Keine Treffer / No results / Нет совпадений"
    )


def render(n, x):
    return f"[{x.source}] {n.kind.upper()} · {x.title} · {n.price:g} € · #{x.id}"


async def send_pending(bot, chat_id):
    with Session.begin() as db:
        prefs = preferences(db)
        queue = []
        for n in db.scalars(
            select(Notification)
            .filter_by(status="pending")
            .limit(20)
            .with_for_update(skip_locked=True)
        ):
            if not prefs.alerts or not prefs.telegram:
                n.status = "local"
                continue
            n.status = "sending"
            queue.append((n.id, render(n, db.get(Listing, n.listing_id))))
    for key, text in queue:
        try:
            await bot.send_message(chat_id, text, disable_web_page_preview=True)
            status = "sent"
        except Exception:
            status = "failed"
        with Session.begin() as db:
            db.get(Notification, key).status = status


async def poll(bot, chat_id):
    dispatcher = Dispatcher()

    @dispatcher.message()
    async def handle(message: Message):
        if not authorized(message, chat_id) or not message.text:
            return
        try:
            with Session() as db:
                answer = reply(db, message.text)
        except Exception:
            answer = "Invalid request"
        await message.answer(answer[:4000], disable_web_page_preview=True)

    await dispatcher.start_polling(bot, handle_signals=False, close_bot_session=False)


def configured_bot():
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "")
    if not token or not chat_id.isdecimal():
        return None, None
    logging.getLogger("aiogram").setLevel(logging.CRITICAL)
    try:
        return Bot(token), int(chat_id)
    except (ValueError, TokenValidationError):
        return None, None
