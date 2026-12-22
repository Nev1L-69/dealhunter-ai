import asyncio
import os
from contextlib import asynccontextmanager, suppress

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.models import now
from app.services.alerts import INTERVAL, check_mail
from app.workers.monitor import tick


@asynccontextmanager
async def jobs():
    if os.getenv("TESTING") == "1":
        yield
        return
    scheduler = AsyncIOScheduler()
    scheduler.add_job(tick, "interval", seconds=60, max_instances=1, coalesce=True)
    scheduler.add_job(
        check_mail,
        "interval",
        minutes=INTERVAL,
        next_run_time=now(),
        max_instances=1,
        coalesce=True,
    )
    task = None
    if os.getenv("TELEGRAM_BOT_TOKEN") and os.getenv("TELEGRAM_CHAT_ID"):
        from app.notifications.telegram import configured_bot, poll, send_pending

        bot, chat_id = configured_bot()
        if bot:
            task = asyncio.create_task(poll(bot, chat_id))
            scheduler.add_job(
                send_pending, "interval", seconds=30, args=(bot, chat_id), max_instances=1
            )
    scheduler.start()
    try:
        yield
    finally:
        scheduler.shutdown(wait=False)
        if task:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
            await bot.session.close()
