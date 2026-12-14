"""Test fixtures. Requires a PostgreSQL database (TEST_DATABASE_URL); tables are rebuilt with Alembic."""

from __future__ import annotations

import os
import socket
import threading
import time

import pytest

API_KEY = "test-api-key-0123456789abcdef"
PASSWORD = "test-teacher-pass"


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


PORT = _free_port()
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL", "postgresql://postgres@localhost:5432/uptgt_test")
os.environ["MCP_API_KEY"] = API_KEY
os.environ["TEACHER_PASSWORD"] = PASSWORD
os.environ["PUBLIC_BASE_URL"] = f"http://127.0.0.1:{PORT}"
os.environ.pop("ALLOWED_HOSTS", None)

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.db import get_engine, session_scope  # noqa: E402
from app.seed import seed  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_TABLES = ["test_items", "tests", "mistakes", "revision_items", "study_sessions", "topic_progress", "questions",
               "oauth_tokens", "oauth_codes", "oauth_pending", "oauth_clients", "students"]


def alembic_cfg() -> Config:
    cfg = Config(os.path.join(ROOT, "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(ROOT, "migrations"))
    cfg.attributes["configure_logger"] = False
    return cfg


@pytest.fixture(scope="session", autouse=True)
def database():
    cfg = alembic_cfg()
    with get_engine().begin() as conn:  # start from an empty schema
        conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "base")  # migrations must be reversible
    command.upgrade(cfg, "head")
    yield cfg


@pytest.fixture(autouse=True)
def clean_db(database):
    with get_engine().begin() as conn:
        conn.execute(text("TRUNCATE " + ", ".join(DATA_TABLES) + " RESTART IDENTITY CASCADE"))
        conn.execute(text("DELETE FROM formula_notes WHERE source <> 'seed'"))
    with session_scope() as s:
        seed(s)
    yield


@pytest.fixture
def db():
    """A session that commits at the end of the test (like a tool call)."""
    with session_scope() as s:
        yield s


@pytest.fixture(scope="session")
def live_server(database):
    import uvicorn

    from app.server import create_app

    server = uvicorn.Server(uvicorn.Config(create_app(), host="127.0.0.1", port=PORT, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.05)
    yield f"http://127.0.0.1:{PORT}"
    server.should_exit = True
    thread.join(timeout=5)


@pytest.fixture
def anyio_backend():
    return "asyncio"
