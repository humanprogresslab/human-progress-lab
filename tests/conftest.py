import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app  # noqa: E402
from app.config import TestConfig  # noqa: E402

# Mid-window Unix time so rate-limit loops cannot straddle a fixed-window edge.
# 1_700_000_400 is 300s into login's 900s window and inside the other windows.
RATE_LIMIT_FROZEN_NOW = 1_700_000_400


@pytest.fixture
def freeze_rate_limit_clock(monkeypatch):
    """Pin the limiter clock for one test. monkeypatch restores time.time after.

    Returns a mutable mapping so a test can advance ``clock["now"]`` past a
    window boundary without leaking the freeze into later tests.
    """
    clock = {"now": float(RATE_LIMIT_FROZEN_NOW)}
    monkeypatch.setattr("app.rate_limit.time.time", lambda: clock["now"])
    return clock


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
    """Remove accepted catalog draft additions so older upgrade tests still apply."""
    from plain_copy import rewind_plain_language
    from app.page_improvements import rewind_page_improvements

    rewind_plain_language(db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    from app.mustfix_copy import rewind_mustfix_copy

    rewind_mustfix_copy(conn)
    rewind_page_improvements(conn)
    conn.commit()
    conn.close()
    from app.content_review import NOTE_REWRITES, polish_text
    from app.seed_accepted_catalog import (
        ACCEPTED_CATALOG_SEED_KEY,
        EXISTING_BOTTLENECK_NOTES,
        EXISTING_PROBLEM_UPDATES,
        NEW_PROBLEM_SLUGS,
    )
    from app.seed_accepted_catalog_v2 import (
        ACCEPTED_CATALOG_SEED_V2_KEY,
        EXISTING_BOTTLENECK_NOTES as V2_BOTTLENECK_NOTES,
        EXISTING_PROBLEM_UPDATES as V2_PROBLEM_UPDATES,
        MEDIA_UPDATES,
        NEW_PROBLEM_SLUGS as V2_NEW_PROBLEM_SLUGS,
    )
    from app.seed_accepted_catalog_batch_007 import (
        ACCEPTED_CATALOG_BATCH_007_COPY_KEY,
        ACCEPTED_CATALOG_BATCH_007_KEY,
        ACCEPTED_CATALOG_BATCH_007_R3_KEY,
        NEW_PROBLEM_SLUGS as BATCH_007_SLUGS,
    )
    from app.seed_accepted_catalog_obesity_glp1 import (
        ACCEPTED_CATALOG_OBESITY_GLP1_KEY,
        ACCEPTED_CATALOG_OBESITY_GLP1_V2_KEY,
        NEW_PROBLEM_SLUGS as OBESITY_GLP1_SLUGS,
    )
    from app.seed_accepted_catalog_cancer_vaccines import (
        ACCEPTED_CATALOG_CANCER_VACCINES_KEY,
        NEW_PROBLEM_SLUGS as CANCER_VACCINES_SLUGS,
    )

    conn = sqlite3.connect(db_path)
    slugs = (
        tuple(NEW_PROBLEM_SLUGS)
        + tuple(V2_NEW_PROBLEM_SLUGS)
        + tuple(BATCH_007_SLUGS)
        + tuple(OBESITY_GLP1_SLUGS)
        + tuple(CANCER_VACCINES_SLUGS)
    )
    marks = ",".join("?" for _ in slugs)
    ids = [
        row[0]
        for row in conn.execute(
            f"SELECT id FROM problems WHERE slug IN ({marks})", slugs
        )
    ]
    if ids:
        id_marks = ",".join("?" for _ in ids)
        conn.execute(f"DELETE FROM open_calls WHERE problem_id IN ({id_marks})", ids)
        conn.execute(f"DELETE FROM problem_media WHERE problem_id IN ({id_marks})", ids)
        conn.execute(f"DELETE FROM research_notes WHERE problem_id IN ({id_marks})", ids)
        conn.execute(f"DELETE FROM problems WHERE id IN ({id_marks})", ids)
    rewritten = {(item["slug"], item["old_title"]): item.get("new_title") for item in NOTE_REWRITES}
    notes = (
        list(EXISTING_BOTTLENECK_NOTES)
        + list(EXISTING_PROBLEM_UPDATES)
        + list(V2_BOTTLENECK_NOTES)
        + list(V2_PROBLEM_UPDATES)
    )
    for note in notes:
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
    for item in MEDIA_UPDATES:
        row = conn.execute("SELECT id FROM problems WHERE slug = ?", (item["slug"],)).fetchone()
        if not row:
            continue
        for media in item.get("media") or []:
            conn.execute(
                "DELETE FROM problem_media WHERE problem_id = ? AND url = ?",
                (row[0], media["url"]),
            )
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if "grants" in tables:
        conn.execute("DELETE FROM grants")
    conn.execute(
        "DELETE FROM schema_meta WHERE key IN (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            ACCEPTED_CATALOG_SEED_KEY,
            ACCEPTED_CATALOG_SEED_V2_KEY,
            ACCEPTED_CATALOG_BATCH_007_KEY,
            ACCEPTED_CATALOG_BATCH_007_R3_KEY,
            ACCEPTED_CATALOG_BATCH_007_COPY_KEY,
            ACCEPTED_CATALOG_OBESITY_GLP1_KEY,
            ACCEPTED_CATALOG_OBESITY_GLP1_V2_KEY,
            ACCEPTED_CATALOG_CANCER_VACCINES_KEY,
        ),
    )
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
