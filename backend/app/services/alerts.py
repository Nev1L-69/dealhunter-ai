from threading import Lock

from sqlalchemy import select

from app.core.alert_config import env_path, forget, remember, settings
from app.core.db import Session
from app.models import Mailbox, now
from app.providers import inbox
from app.providers.imports import store_listings
from app.workers.monitor import scan

INTERVAL = 5
guard = Lock()


def mailbox(db, account):
    return db.scalar(select(Mailbox).filter_by(fingerprint=account.fingerprint))


def status():
    account, mode = settings()
    result = {
        "configured": bool(account),
        "mode": mode,
        "can_remember": bool(env_path()),
        "busy": guard.locked(),
        "interval": INTERVAL,
        "providers": list(inbox.SERVERS),
        "paused": False,
        "state": {},
    }
    if account:
        result["provider"] = account.provider
        with Session() as db:
            if box := mailbox(db, account):
                result.update(paused=box.paused, state=box.state)
    return result


def _sync(account, connecting=False):
    with Session.begin() as db:
        box = mailbox(db, account)
        if not box:
            box = Mailbox(fingerprint=account.fingerprint)
            db.add(box)
            db.flush()
        if box.paused and not connecting:
            return "paused"
        validity, last_uid = box.validity, box.last_uid
    report = {"checked": now().isoformat(), "messages": 0, "offers": 0, "skipped": 0, "error": None}
    try:
        for marker, uid, kind, received, rows in inbox.deliveries(account, validity, last_uid):
            with Session.begin() as db:
                # The offer, price history, notifications and checkpoint commit together.
                box = mailbox(db, account)
                if box.validity == marker and box.last_uid >= uid:
                    continue
                if rows:
                    stored = store_listings(db, rows, received=received)
                    if stored["ids"]:
                        scan(db)
                    report["offers"] += len(stored["ids"])
                if kind != "ignored":
                    report["messages"] += 1
                if kind == "skipped":
                    report["skipped"] += 1
                box.validity, box.last_uid = marker, uid
    except inbox.InboxError as exc:
        report["error"] = str(exc)
    except Exception:
        # Never pass IMAP exception text, mail contents or account details to logs.
        report["error"] = "internal"
    with Session.begin() as db:
        box = mailbox(db, account)
        if report["offers"]:
            report["last_offer"] = report["checked"]
        elif box.state.get("last_offer"):
            report["last_offer"] = box.state["last_offer"]
        box.state = report
        if connecting and not report["error"]:
            box.paused = False
    return report["error"]


def action(command, account=None, persist=False):
    if not guard.acquire(blocking=False):
        return {"error": "busy"}
    try:
        current, mode = settings()
        if command == "connect":
            if mode != "off":
                return {"error": "configuration"}
            if error := _sync(account, connecting=True):
                return {"error": error}
            remember(account, persist)
        elif not current:
            return {"error": "configuration"}
        elif command == "disconnect":
            forget(mode)
        elif command == "pause":
            with Session.begin() as db:
                box = mailbox(db, current)
                if box:
                    box.paused = True
                else:
                    db.add(Mailbox(fingerprint=current.fingerprint, paused=True))
        elif command in ("sync", "resume"):
            if error := _sync(current, connecting=command == "resume"):
                return {"error": error}
        else:
            raise ValueError("Invalid action")
        return {"ok": True}
    except (OSError, inbox.InboxError):
        return {"error": "configuration"}
    finally:
        guard.release()


def check_mail():
    action("sync")
