"""Launch only the bundled, local Windows viewer. The API never fetches a marketplace URL."""

import os
import subprocess
from pathlib import Path
from threading import Lock

from app.schemas.search import Search

VIEWER = Path(__file__).resolve().parents[3] / "desktop/bin/Release/net8.0-windows/DealHunter.exe"
_lock = Lock()
_child: subprocess.Popen | None = None


def available():
    return os.name == "nt" and os.getenv("DH_DESKTOP") == "1" and VIEWER.is_file()


def _start():
    # Keep database, mailbox and API credentials out of the browser process.
    allowed = {
        "SYSTEMROOT",
        "WINDIR",
        "PROGRAMFILES",
        "PROGRAMFILES(X86)",
        "PROGRAMDATA",
        "LOCALAPPDATA",
        "APPDATA",
        "USERPROFILE",
        "TEMP",
        "TMP",
        "USERNAME",
        "HOMEDRIVE",
        "HOMEPATH",
        "SYSTEMDRIVE",
        "COMMONPROGRAMFILES",
    }
    return subprocess.Popen(
        [str(VIEWER)],
        cwd=VIEWER.parent,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        env={k: v for k, v in os.environ.items() if k.upper() in allowed},
    )


def show(data: Search):
    """Reuse the local window. Keep user text out of process arguments and files."""
    global _child
    if not available():
        return False
    line = data.model_dump_json(exclude_defaults=True).encode() + b"\n"
    if len(line) > 16000:
        return False
    with _lock:
        try:
            if _child is None or _child.poll() is not None:
                _child = _start()
            assert _child.stdin
            _child.stdin.write(line)
            _child.stdin.flush()
            return True
        except OSError:
            return False
