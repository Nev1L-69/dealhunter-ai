import os
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

ROOT = Path(__file__).resolve().parents[3]
URL = os.getenv("DATABASE_URL", f"sqlite:///{ROOT / 'dealhunter.db'}")
engine = create_engine(URL, pool_pre_ping=True, hide_parameters=True)
if engine.dialect.name == "sqlite":

    @event.listens_for(engine, "connect")
    def enable_constraints(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=10000")


Session = sessionmaker(engine, expire_on_commit=False)
