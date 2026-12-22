"""Start the personal workspace without Docker. Run with Python 3.12+ from the checkout."""

import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
API = ROOT / "backend"
WEB = ROOT / "frontend"
PY = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
BUNDLE = WEB / ".next/standalone"


def ready(port):
    with socket.socket() as test:
        test.settimeout(1)
        return test.connect_ex(("127.0.0.1", port)) == 0


def check(cmd, folder):
    subprocess.run(cmd, cwd=folder, check=True)


def database(env):
    # Reuse an existing, dedicated Windows development cluster when provisioned.
    # No system service settings, global database users or existing databases are changed.
    if "DATABASE_URL" in env or os.name != "nt":
        return
    folder = Path(env["LOCALAPPDATA"]) / "DealHunterAI"
    pg = folder / "pgdata"
    if not (pg / "PG_VERSION").exists() or not (folder / "pass").exists():
        return
    version = (pg / "PG_VERSION").read_text().strip()
    ctl = Path(env["PROGRAMFILES"]) / "PostgreSQL" / version / "bin/pg_ctl.exe"
    if not ready(55473):
        check(
            [
                ctl,
                "-D",
                pg,
                "-l",
                folder / "pg.log",
                "-o",
                "-h 127.0.0.1 -p 55473",
                "start",
            ],
            folder,
        )
    password = (folder / "pass").read_text().strip()
    env["DATABASE_URL"] = (
        f"postgresql+psycopg://dealhunter:{password}@127.0.0.1:55473/postgres"
    )


def setup():
    if not PY.exists():
        venv.create(ROOT / ".venv", with_pip=True)
    check([PY, "-m", "pip", "install", "-q", "-r", "requirements.txt"], API)
    if os.getenv("DH_INSTALL_TRANSLATOR", "1") != "0":
        check([PY, "-m", "app.providers.translation", "--optional"], API)
    npm = shutil.which("npm")
    check([npm, "ci", "--no-audit", "--no-fund"], WEB)
    check([npm, "run", "build"], WEB)


def main():
    if (
        sys.version_info < (3, 12)
        or not shutil.which("node")
        or not shutil.which("npm")
    ):
        raise SystemExit("Install Python 3.12+ and Node.js 24 with npm.")
    if ready(3000) or ready(8000):
        raise SystemExit(
            "Port 3000 or 8000 already in use. If running, open http://127.0.0.1:3000"
        )
    os.environ["NEXT_TELEMETRY_DISABLED"] = "1"
    if "--build" in sys.argv or not PY.exists() or not (BUNDLE / "server.js").exists():
        setup()
    shutil.copytree(WEB / "public", BUNDLE / "public", dirs_exist_ok=True)
    shutil.copytree(WEB / ".next/static", BUNDLE / ".next/static", dirs_exist_ok=True)
    env = dict(os.environ, PYTHONUTF8="1", MCP_URL="http://127.0.0.1:8000/mcp")
    if os.name == "nt":
        env["WH_NATIVE_ENV"] = str(
            Path(env["LOCALAPPDATA"]) / "DealHunterAI" / "willhaben.env"
        )
    database(env)
    for cmd in [["alembic", "upgrade", "head"], ["app.seed"]]:
        subprocess.run([PY, "-m", *cmd], cwd=API, check=True, env=env)
    children = []
    try:
        children.append(
            subprocess.Popen(
                [
                    PY,
                    "-m",
                    "uvicorn",
                    "app.api.main:app",
                    "--no-access-log",
                    "--port",
                    "8000",
                ],
                cwd=API,
                env=env,
            )
        )
        children.append(
            subprocess.Popen(
                ["node", "server.js"],
                cwd=BUNDLE,
                env=dict(os.environ, HOSTNAME="127.0.0.1", PORT="3000"),
            )
        )
        for _ in range(90):
            if all(ready(p) for p in (3000, 8000)):
                with urllib.request.urlopen(
                    "http://127.0.0.1:3000/api/health", timeout=10
                ) as response:
                    if response.status == 200:
                        break
            time.sleep(0.5)
        else:
            raise SystemExit("Application failed to start.")
        print(
            "DealHunter AI is ready at http://127.0.0.1:3000. Press Ctrl+C to stop.",
            flush=True,
        )
        while all(child.poll() is None for child in children):
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for child in children:
            if child.poll() is None:
                child.terminate()


if __name__ == "__main__":
    main()
