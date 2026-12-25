import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app  # noqa: E402
from app.config import TestConfig  # noqa: E402


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "test.db"


@pytest.fixture
def app(db_path):
    return create_app(TestConfig, DATABASE=str(db_path))


@pytest.fixture
def client(app):
    return app.test_client()


def query(db_path, sql, params=()):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def ensure_signed_in(client, handle="curator"):
    """Catalog writes require a signed-in curator; sign one in if nobody is."""
    with client.session_transaction() as sess:
        if sess.get("user_id"):
            return
    client.post("/signup", data={
        "email": f"{handle}@example.org", "handle": handle, "display_name": handle.title(),
        "role_type": "researcher", "password": "password123", "password_confirm": "password123",
    })
    with client.session_transaction() as sess:
        if not sess.get("user_id"):
            client.post("/login", data={"email": handle, "password": "password123"})
