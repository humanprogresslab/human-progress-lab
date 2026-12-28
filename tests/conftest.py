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


def strip_accepted_catalog_seed(db_path):
    """Remove this release's catalog additions so older upgrade tests still apply."""
    from app.seed_accepted_catalog import (
        ACCEPTED_CATALOG_SEED_KEY,
        EXISTING_BOTTLENECK_NOTES,
        EXISTING_PROBLEM_UPDATES,
        NEW_PROBLEM_SLUGS,
    )

    conn = sqlite3.connect(db_path)
    marks = ",".join("?" for _ in NEW_PROBLEM_SLUGS)
    ids = [
        row[0]
        for row in conn.execute(
            f"SELECT id FROM problems WHERE slug IN ({marks})", NEW_PROBLEM_SLUGS
        )
    ]
    if ids:
        id_marks = ",".join("?" for _ in ids)
        conn.execute(f"DELETE FROM open_calls WHERE problem_id IN ({id_marks})", ids)
        conn.execute(f"DELETE FROM problem_media WHERE problem_id IN ({id_marks})", ids)
        conn.execute(f"DELETE FROM research_notes WHERE problem_id IN ({id_marks})", ids)
        conn.execute(f"DELETE FROM problems WHERE id IN ({id_marks})", ids)
    from app.content_review import NOTE_REWRITES, polish_text

    rewritten = {(item["slug"], item["old_title"]): item.get("new_title") for item in NOTE_REWRITES}
    for note in list(EXISTING_BOTTLENECK_NOTES) + list(EXISTING_PROBLEM_UPDATES):
        row = conn.execute("SELECT id FROM problems WHERE slug = ?", (note["slug"],)).fetchone()
        if row:
            titles = {note["title"], polish_text(note["title"])}
            new_title = rewritten.get((note["slug"], note["title"]))
            if new_title:
                titles.add(new_title)
            for title in titles:
                conn.execute(
                    "DELETE FROM research_notes WHERE problem_id = ? AND title = ?",
                    (row[0], title),
                )
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (ACCEPTED_CATALOG_SEED_KEY,))
    conn.commit()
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
