"""Mailbox secrets never enter the database, client state responses or logs."""

import os
from pathlib import Path

from dotenv import dotenv_values

from app.providers.inbox import Account, InboxError

KEYS = {
    "provider": "WH_PROVIDER",
    "user": "WH_USER",
    "password": "WH_APP_PASSWORD",
    "folder": "WH_FOLDER",
}
MARKER = "# DealHunter private Suchagent environment\n"


def env_path():
    value = os.getenv("WH_NATIVE_ENV")
    return Path(value) if value else None


def settings():
    file = env_path()
    if os.getenv("WH_USER") or os.getenv("WH_APP_PASSWORD"):
        source, mode = os.environ, os.getenv("WH_MODE", "environment")
    elif file and file.is_file():
        source, mode = dotenv_values(file, interpolate=False), "device"
    else:
        return None, "off"
    try:
        return Account(**{k: source[v] for k, v in KEYS.items() if source.get(v)}), mode
    except ValueError:
        return None, "invalid"


def remember(account, save):
    values = {v: getattr(account, k) for k, v in KEYS.items()}
    values["WH_APP_PASSWORD"] = account.password.get_secret_value()
    if save:
        file = env_path()
        if not file:
            raise InboxError("configuration")

        def quote(value):
            return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"

        content = MARKER + "".join(f"{key}={quote(value)}\n" for key, value in values.items())
        file.parent.mkdir(parents=True, exist_ok=True)
        with os.fdopen(
            os.open(file, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600),
            "w",
            encoding="utf-8",
            newline="\n",
        ) as out:
            out.write(content)
    else:
        os.environ.update(**values, WH_MODE="session")


def forget(mode):
    if mode == "device":
        file = env_path()
        if not file or not file.read_text(encoding="utf-8").startswith(MARKER):
            raise InboxError("configuration")
        file.unlink()
    elif mode == "session":
        for key in [*KEYS.values(), "WH_MODE"]:
            os.environ.pop(key, None)
    else:
        raise InboxError("configuration")
