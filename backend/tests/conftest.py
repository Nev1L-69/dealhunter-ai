import os
import tempfile
from pathlib import Path

import pytest

temp = tempfile.TemporaryDirectory()
os.environ.update(
    DATABASE_URL="sqlite:///" + str(Path(temp.name) / "test.db"),
    ENABLE_OPENAI="0",
    TELEGRAM_CHAT_ID="",
    TELEGRAM_BOT_TOKEN="",
    TESTING="1",
    WH_NATIVE_ENV="",
    WH_APP_PASSWORD="",
    WH_USER="",
)
from app.core.db import Session, engine  # noqa: E402
from app.models import Base  # noqa: E402
from app.seed import seed  # noqa: E402


@pytest.fixture(autouse=True)
def reset():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with Session.begin() as db:
        seed(db)
    yield
    engine.dispose()


@pytest.fixture
def db():
    with Session.begin() as s:
        yield s


@pytest.fixture(scope="session")
def client():
    from fastapi.testclient import TestClient

    from app.api.main import app

    with TestClient(app) as c:
        yield c
