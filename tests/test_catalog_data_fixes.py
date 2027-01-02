"""Hero in-progress count, local cement image, housing note URLs, and startup migration."""
from __future__ import annotations

import os
import re
import sqlite3
from pathlib import Path

import pytest

from app import create_app
from app.catalog_50 import CATALOG_PROBLEMS
from app.config import TestConfig, normalize_database_url
from app.db import (
    CANARY_CEMENT_IMAGE_URL,
    CATALOG_DATA_FIX_KEY,
    HOUSING_ICON_NOTE_TITLE,
    HOUSING_ICON_NOTE_URL,
    HOUSING_MODULAR_NOTE_TITLE,
    HOUSING_MODULAR_NOTE_URL,
    HOUSING_SLUG,
    LOCAL_CEMENT_IMAGE_URL,
    init_db,
)
from app.media import validate_media_url
from conftest import query

CEMENT_SLUG = "producing-low-carbon-cement-and-concrete-at-commercial-scale"
CEMENT_FILE = Path(__file__).resolve().parent.parent / "app" / "static" / "media" / "low-carbon-cement.jpg"
STAT_RE = re.compile(
    r'<dt class="stat-label">In progress</dt><dd class="stat-value">(\d+)</dd>'
)


def _hero_in_progress(html: str) -> int:
    match = STAT_RE.search(html)
    assert match, "hero In progress stat missing"
    return int(match.group(1))


def _housing_notes(db_path):
    return {
        row["title"]: row["source_url"]
        for row in query(
            db_path,
            "SELECT n.title, n.source_url FROM research_notes n "
            "JOIN problems p ON p.id = n.problem_id WHERE p.slug = ?",
            (HOUSING_SLUG,),
        )
    }


def _cement_urls(db_path):
    return [
        row["url"]
        for row in query(
            db_path,
            "SELECT pm.url FROM problem_media pm "
            "JOIN problems p ON p.id = pm.problem_id "
            "WHERE p.slug = ? AND pm.media_type = 'image' ORDER BY pm.display_order, pm.id",
            (CEMENT_SLUG,),
        )
    ]


def _restore_pre_fix_catalog_rows(db_path, *, rewrite_cement=None, rewrite_icon=None, rewrite_modular=None):
    """Put a seeded DB back into the live pre-fix state."""
    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE problem_media SET url = ? WHERE url = ?",
        (CANARY_CEMENT_IMAGE_URL, LOCAL_CEMENT_IMAGE_URL),
    )
    housing_id = conn.execute("SELECT id FROM problems WHERE slug = ?", (HOUSING_SLUG,)).fetchone()[0]
    conn.execute(
        "UPDATE research_notes SET source_url = ? WHERE problem_id = ? AND title = ?",
        (HOUSING_MODULAR_NOTE_URL, housing_id, HOUSING_ICON_NOTE_TITLE),
    )
    conn.execute(
        "UPDATE research_notes SET source_url = ? WHERE problem_id = ? AND title = ?",
        (HOUSING_ICON_NOTE_URL, housing_id, HOUSING_MODULAR_NOTE_TITLE),
    )
    if rewrite_cement:
        conn.execute("UPDATE problem_media SET url = ? WHERE url = ?", (rewrite_cement, CANARY_CEMENT_IMAGE_URL))
    if rewrite_icon:
        conn.execute(
            "UPDATE research_notes SET source_url = ? WHERE problem_id = ? AND title = ?",
            (rewrite_icon, housing_id, HOUSING_ICON_NOTE_TITLE),
        )
    if rewrite_modular:
        conn.execute(
            "UPDATE research_notes SET source_url = ? WHERE problem_id = ? AND title = ?",
            (rewrite_modular, housing_id, HOUSING_MODULAR_NOTE_TITLE),
        )
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (CATALOG_DATA_FIX_KEY,))
    conn.commit()
    conn.close()


def test_hero_in_progress_counts_status_in_progress(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    client = app.test_client()
    html = client.get("/").get_data(as_text=True)
    in_progress = query(db_path, "SELECT COUNT(*) AS c FROM problems WHERE status = 'In Progress'")[0]["c"]
    broader_active = query(
        db_path,
        "SELECT COUNT(*) AS c FROM problems WHERE status IN ('Open', 'Researching', 'In Progress', 'Blocked')",
    )[0]["c"]
    filtered = client.get("/?status=In+Progress").get_data(as_text=True)
    filtered_count = len(re.findall(r'class="problem-card-title"', filtered))

    assert in_progress == 68
    assert broader_active == 98
    assert ">All stages</option>" in html
    assert 'name="stage"' in html
    assert f"{in_progress} problems matching your filters" in filtered
    assert filtered_count == 12
    assert "sorted by priority" in html


def test_local_cement_image_is_valid_jpeg():
    data = CEMENT_FILE.read_bytes()
    assert data.startswith(b"\xff\xd8\xff")
    assert 50_000 < len(data) < 80_000
    safe, err = validate_media_url(LOCAL_CEMENT_IMAGE_URL)
    assert err is None and safe == LOCAL_CEMENT_IMAGE_URL


def test_catalog_and_fresh_seed_use_local_cement_image_and_correct_housing_urls(db_path):
    cement = next(p for p in CATALOG_PROBLEMS if p["slug"] == CEMENT_SLUG)
    housing = next(p for p in CATALOG_PROBLEMS if p["slug"] == HOUSING_SLUG)
    cement_images = [item["url"] for item in cement["media"] if item["media_type"] == "image"]
    notes = {n["title"]: n["source_url"] for n in housing["research_notes"]}

    assert cement_images == [LOCAL_CEMENT_IMAGE_URL]
    assert CANARY_CEMENT_IMAGE_URL not in cement_images
    assert notes[HOUSING_ICON_NOTE_TITLE] == HOUSING_ICON_NOTE_URL
    assert notes[HOUSING_MODULAR_NOTE_TITLE] == HOUSING_MODULAR_NOTE_URL

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    client = app.test_client()
    assert _cement_urls(db_path) == [LOCAL_CEMENT_IMAGE_URL]
    stored_notes = _housing_notes(db_path)
    assert stored_notes[HOUSING_ICON_NOTE_TITLE] == HOUSING_ICON_NOTE_URL
    assert stored_notes[HOUSING_MODULAR_NOTE_TITLE] == HOUSING_MODULAR_NOTE_URL
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (CATALOG_DATA_FIX_KEY,))[0][0] == "done"

    served = client.get(LOCAL_CEMENT_IMAGE_URL)
    assert served.status_code == 200
    assert served.mimetype == "image/jpeg"
    detail = client.get(f"/problems/{CEMENT_SLUG}").get_data(as_text=True)
    assert LOCAL_CEMENT_IMAGE_URL in detail
    housing_page = client.get(f"/problems/{HOUSING_SLUG}").get_data(as_text=True)
    assert HOUSING_ICON_NOTE_URL in housing_page
    assert HOUSING_MODULAR_NOTE_URL in housing_page


def test_fix_catalog_media_and_notes_upgrades_existing_rows_idempotently(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    before_media = query(db_path, "SELECT COUNT(*) AS c FROM problem_media")[0]["c"]
    before_notes = query(db_path, "SELECT COUNT(*) AS c FROM research_notes")[0]["c"]
    other_notes_before = [
        tuple(row)
        for row in query(
            db_path,
            "SELECT n.id, n.title, n.source_url FROM research_notes n "
            "JOIN problems p ON p.id = n.problem_id WHERE p.slug != ? ORDER BY n.id",
            (HOUSING_SLUG,),
        )
    ]
    _restore_pre_fix_catalog_rows(db_path)
    assert _cement_urls(db_path) == [CANARY_CEMENT_IMAGE_URL]
    restored = _housing_notes(db_path)
    assert restored[HOUSING_ICON_NOTE_TITLE] == HOUSING_MODULAR_NOTE_URL
    assert restored[HOUSING_MODULAR_NOTE_TITLE] == HOUSING_ICON_NOTE_URL

    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)

    assert _cement_urls(db_path) == [LOCAL_CEMENT_IMAGE_URL]
    fixed = _housing_notes(db_path)
    assert fixed[HOUSING_ICON_NOTE_TITLE] == HOUSING_ICON_NOTE_URL
    assert fixed[HOUSING_MODULAR_NOTE_TITLE] == HOUSING_MODULAR_NOTE_URL
    assert query(db_path, "SELECT COUNT(*) AS c FROM problem_media")[0]["c"] == before_media
    assert query(db_path, "SELECT COUNT(*) AS c FROM research_notes")[0]["c"] == before_notes
    other_notes_after = [
        tuple(row)
        for row in query(
            db_path,
            "SELECT n.id, n.title, n.source_url FROM research_notes n "
            "JOIN problems p ON p.id = n.problem_id WHERE p.slug != ? ORDER BY n.id",
            (HOUSING_SLUG,),
        )
    ]
    assert other_notes_after == other_notes_before
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (CATALOG_DATA_FIX_KEY,))[0][0] == "done"

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    with app.app_context():
        assert init_db() == "no changes"
    assert _cement_urls(db_path) == [LOCAL_CEMENT_IMAGE_URL]
    assert _housing_notes(db_path)[HOUSING_ICON_NOTE_TITLE] == HOUSING_ICON_NOTE_URL


def test_fix_catalog_media_and_notes_respects_curator_edits(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    curator_image = "https://example.com/curator-cement.jpg"
    curator_icon = "https://example.com/curator-icon"
    curator_modular = "https://example.com/curator-modular"
    _restore_pre_fix_catalog_rows(
        db_path,
        rewrite_cement=curator_image,
        rewrite_icon=curator_icon,
        rewrite_modular=curator_modular,
    )

    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)

    assert _cement_urls(db_path) == [curator_image]
    notes = _housing_notes(db_path)
    assert notes[HOUSING_ICON_NOTE_TITLE] == curator_icon
    assert notes[HOUSING_MODULAR_NOTE_TITLE] == curator_modular
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (CATALOG_DATA_FIX_KEY,))[0][0] == "done"


def _postgres_url() -> str | None:
    return (
        os.environ.get("HPL_TEST_POSTGRES_URL")
        or os.environ.get("TEST_DATABASE_URL")
        or os.environ.get("DATABASE_URL")
        or os.environ.get("POSTGRES_URL")
        or "postgresql://hpl:hpl@127.0.0.1:5432/hpl"
    )


def _postgres_available(url: str) -> bool:
    try:
        import psycopg

        with psycopg.connect(normalize_database_url(url), connect_timeout=3) as conn:
            conn.execute("SELECT 1")
        return True
    except Exception:
        return False


POSTGRES_URL = _postgres_url()
POSTGRES_AVAILABLE = _postgres_available(POSTGRES_URL) if POSTGRES_URL else False


def _reset_postgres(url: str) -> None:
    import psycopg

    with psycopg.connect(normalize_database_url(url), autocommit=True) as conn:
        conn.execute("DROP SCHEMA public CASCADE")
        conn.execute("CREATE SCHEMA public")


@pytest.mark.skipif(not POSTGRES_AVAILABLE, reason="PostgreSQL is not available")
def test_postgres_startup_fixes_cement_image_and_housing_note_urls():
    from app.db import connect

    url = normalize_database_url(POSTGRES_URL)
    _reset_postgres(url)

    class PgTest(TestConfig):
        DATABASE = url
        SEED_SAMPLE_DATA = True
        SEED_DEMO_USERS = False

    create_app(PgTest, DATABASE=url)

    conn = connect(url)
    try:
        conn.execute(
            "UPDATE problem_media SET url = ? WHERE url = ?",
            (CANARY_CEMENT_IMAGE_URL, LOCAL_CEMENT_IMAGE_URL),
        )
        housing_id = conn.execute("SELECT id FROM problems WHERE slug = ?", (HOUSING_SLUG,)).fetchone()[0]
        conn.execute(
            "UPDATE research_notes SET source_url = ? WHERE problem_id = ? AND title = ?",
            (HOUSING_MODULAR_NOTE_URL, housing_id, HOUSING_ICON_NOTE_TITLE),
        )
        conn.execute(
            "UPDATE research_notes SET source_url = ? WHERE problem_id = ? AND title = ?",
            (HOUSING_ICON_NOTE_URL, housing_id, HOUSING_MODULAR_NOTE_TITLE),
        )
        conn.execute("DELETE FROM schema_meta WHERE key = ?", (CATALOG_DATA_FIX_KEY,))
        media_count = conn.execute("SELECT COUNT(*) FROM problem_media").fetchone()[0]
        note_count = conn.execute("SELECT COUNT(*) FROM research_notes").fetchone()[0]
        conn.commit()
    finally:
        conn.close()

    create_app(PgTest, DATABASE=url)

    conn = connect(url)
    try:
        cement = conn.execute(
            "SELECT pm.url FROM problem_media pm JOIN problems p ON p.id = pm.problem_id "
            "WHERE p.slug = ? AND pm.media_type = 'image'",
            (CEMENT_SLUG,),
        ).fetchone()
        notes = {
            row["title"]: row["source_url"]
            for row in conn.execute(
                "SELECT n.title, n.source_url FROM research_notes n "
                "JOIN problems p ON p.id = n.problem_id WHERE p.slug = ?",
                (HOUSING_SLUG,),
            )
        }
        marker = conn.execute(
            "SELECT value FROM schema_meta WHERE key = ?", (CATALOG_DATA_FIX_KEY,)
        ).fetchone()
        assert cement[0] == LOCAL_CEMENT_IMAGE_URL
        assert notes[HOUSING_ICON_NOTE_TITLE] == HOUSING_ICON_NOTE_URL
        assert notes[HOUSING_MODULAR_NOTE_TITLE] == HOUSING_MODULAR_NOTE_URL
        assert marker[0] == "done"
        assert conn.execute("SELECT COUNT(*) FROM problem_media").fetchone()[0] == media_count
        assert conn.execute("SELECT COUNT(*) FROM research_notes").fetchone()[0] == note_count
        leftover = conn.execute(
            "SELECT COUNT(*) FROM problem_media WHERE url = ?", (CANARY_CEMENT_IMAGE_URL,)
        ).fetchone()[0]
        assert leftover == 0
    finally:
        conn.close()
