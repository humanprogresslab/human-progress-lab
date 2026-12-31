"""Verified catalog media backfill: fresh DBs, upgrade of the live 56-problem DB, idempotency, rendering."""
import sqlite3

from app import create_app
from app.catalog_50 import CATALOG_PROBLEMS
from app.config import Config, TestConfig
from app.db import init_db
from app.media import normalize_seed_media, youtube_id
from conftest import query, strip_accepted_catalog_seed

MEDIA_KEY = "seed_catalog_50_media_v1"
EXPECTED = {
    p["slug"]: normalize_seed_media({"media": p.get("media") or []})
    for p in CATALOG_PROBLEMS
}
EXPECTED_TOTAL = sum(len(v) for v in EXPECTED.values())
EXPECTED_IMAGES = sum(1 for v in EXPECTED.values() for e in v if e["media_type"] == "image")
EXPECTED_VIDEOS = sum(1 for v in EXPECTED.values() for e in v if e["media_type"] == "video")


def _count(db_path, table):
    return query(db_path, f"SELECT COUNT(*) AS c FROM {table}")[0]["c"]


def _media_by_slug(db_path):
    rows = query(
        db_path,
        "SELECT p.slug, pm.media_type, pm.url FROM problem_media pm "
        "JOIN problems p ON p.id = pm.problem_id ORDER BY p.slug, pm.display_order, pm.id",
    )
    out = {}
    for r in rows:
        out.setdefault(r["slug"], []).append((r["media_type"], r["url"]))
    return out


def _assert_catalog_media(db_path):
    got = _media_by_slug(db_path)
    for slug, entries in EXPECTED.items():
        if not entries:
            continue
        expected = [(e["media_type"], e["url"]) for e in entries]
        assert got.get(slug, [])[: len(expected)] == expected, slug


def test_catalog_media_source_has_67_verified_items():
    assert EXPECTED_TOTAL == 67
    assert EXPECTED_IMAGES == 35
    assert EXPECTED_VIDEOS == 32
    assert sum(1 for v in EXPECTED.values() if v) == 43
    for entries in EXPECTED.values():
        for e in entries:
            if e["media_type"] == "video":
                assert e["url"].startswith("https://")
                assert youtube_id(e["url"])
            else:
                assert e["url"].startswith("https://") or e["url"].startswith("/static/media/")


def test_fresh_db_seeds_56_problems_and_67_media(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    assert _count(db_path, "problems") == 97
    _assert_catalog_media(db_path)
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (MEDIA_KEY,))[0][0] == "done"
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = 'schema_version'")[0][0] == "15"


def _simulate_live_56_problem_db(db_path):
    """Turn a seeded DB into the live Neon state before this release:
    56 problems, catalog marker set, schema v3, no problem_media table."""
    strip_accepted_catalog_seed(db_path)
    conn = sqlite3.connect(db_path)
    conn.execute("DROP TABLE IF EXISTS problem_media")
    conn.execute(
        "DELETE FROM schema_meta WHERE key IN (?, 'seed_media_v1', ?, ?)",
        (MEDIA_KEY, "backfill_missing_problem_media_v1", "seed_biosecurity_expansion_v1"),
    )
    conn.execute("UPDATE schema_meta SET value = '3' WHERE key = 'schema_version'")
    conn.commit()
    conn.close()
    assert _count(db_path, "problems") == 61
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = 'seed_catalog_50_v1'")[0][0] == "done"


def test_upgrade_existing_56_problem_db_backfills_media(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    _simulate_live_56_problem_db(db_path)
    before_problems = [tuple(r) for r in query(db_path, "SELECT * FROM problems ORDER BY id")]
    before_notes = [tuple(r) for r in query(db_path, "SELECT * FROM research_notes ORDER BY id")]

    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)

    after_problems = [tuple(r) for r in query(db_path, "SELECT * FROM problems ORDER BY id")]
    after_notes = [tuple(r) for r in query(db_path, "SELECT * FROM research_notes ORDER BY id")]
    # Content review may bump updated_at so it is never older than the newest note.
    # Plain-language rewrite may also change title and description on exact originals.
    from plain_copy import (
        REWRITES,
        REWRITES_B2,
        REWRITES_B3,
        REWRITES_B4,
        shown_note_author,
        shown_note_content,
        shown_note_title,
        shown_problem_title,
    )

    rewrites = {
        item["slug"]: item
        for item in (
            REWRITES["problems"]
            + REWRITES_B2["problems"]
            + REWRITES_B3["problems"]
            + REWRITES_B4["problems"]
        )
    }
    slug_by_id = {row[0]: row[1] for row in before_problems}
    expected_problems = []
    for row in before_problems:
        item = list(row)
        item[2] = shown_problem_title(row[2])
        rewrite = rewrites.get(row[1])
        if rewrite and row[3] == rewrite["old_description"]:
            item[3] = rewrite["new_description"]
        from plain_copy import shown_problem_description

        item[3] = shown_problem_description(row[1], item[3])
        expected_problems.append(tuple(item))
    assert [row[:8] + row[9:] for row in after_problems[: len(before_problems)]] == [
        row[:8] + row[9:] for row in expected_problems
    ]
    for before, after in zip(before_problems, after_problems):
        assert after[8] >= before[8]
    expected_notes = []
    for row in before_notes:
        item = list(row)
        slug = slug_by_id[row[1]]
        item[2] = shown_note_title(slug, row[2])
        item[4] = shown_note_content(slug, row[2], row[4])
        item[6] = shown_note_author(slug, row[2], row[6])
        expected_notes.append(tuple(item))
    assert [row[:8] for row in after_notes[: len(before_notes)]] == [
        row[:8] for row in expected_notes
    ]
    for before, after in zip(expected_notes, after_notes):
        assert after[8] >= before[8]
    assert len(before_problems) == 61
    assert len(after_problems) == 97
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = 'schema_version'")[0][0] == "15"
    _assert_catalog_media(db_path)
    counts = dict(query(db_path, "SELECT media_type, COUNT(*) FROM problem_media GROUP BY media_type"))
    assert counts == {"image": 89, "video": 54}


def test_upgrade_keeps_media_already_imported(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    _simulate_live_56_problem_db(db_path)
    # Simulate the v4 table already existing with one imported media row.
    slug = next(s for s, v in EXPECTED.items() if v)
    conn = sqlite3.connect(db_path)
    conn.execute(
        "CREATE TABLE problem_media (id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "problem_id INTEGER NOT NULL REFERENCES problems(id) ON DELETE CASCADE, "
        "media_type TEXT NOT NULL, url TEXT NOT NULL, caption TEXT DEFAULT '', "
        "display_order INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL)"
    )
    pid = conn.execute("SELECT id FROM problems WHERE slug = ?", (slug,)).fetchone()[0]
    conn.execute(
        "INSERT INTO problem_media (problem_id, media_type, url, caption, display_order, created_at) "
        "VALUES (?, ?, ?, 'imported', 0, '2026-01-01T00:00:00Z')",
        (pid, EXPECTED[slug][0]["media_type"], EXPECTED[slug][0]["url"]),
    )
    conn.commit()
    conn.close()

    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    _assert_catalog_media(db_path)
    dupes = query(
        db_path,
        "SELECT problem_id, url FROM problem_media GROUP BY problem_id, url HAVING COUNT(*) > 1",
    )
    assert dupes == []


def test_rerunning_startup_is_noop_and_respects_curator_deletes(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    with app.app_context():
        for _ in range(3):
            assert init_db() == "no changes"
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    _assert_catalog_media(db_path)

    conn = sqlite3.connect(db_path)
    victim = conn.execute("SELECT id FROM problem_media ORDER BY id LIMIT 1").fetchone()[0]
    conn.execute("DELETE FROM problem_media WHERE id = ?", (victim,))
    conn.commit()
    conn.close()
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    assert _count(db_path, "problem_media") == 143 - 1
    dupes = query(
        db_path,
        "SELECT problem_id, url FROM problem_media GROUP BY problem_id, url HAVING COUNT(*) > 1",
    )
    assert dupes == []


def test_media_not_backfilled_when_sample_seeding_disabled(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=False)
    assert _count(db_path, "problem_media") == 0
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (MEDIA_KEY,)) == []


def _live_default_app(db_path, monkeypatch):
    monkeypatch.delenv("SUBSTACK_URL", raising=False)
    monkeypatch.delenv("SUBSTACK_MODE", raising=False)

    class LiveDefault(Config):
        TESTING = True
        PRODUCTION = False
        SECRET_KEY = "test-secret"
        SEED_SAMPLE_DATA = True
        SEED_DEMO_USERS = True
        CSRF_ENABLED = False
        SESSION_COOKIE_SECURE = False
        DATABASE = str(db_path)
        SUBSTACK_URL = Config.SUBSTACK_URL
        SUBSTACK_MODE = Config.SUBSTACK_MODE

    return create_app(LiveDefault, DATABASE=str(db_path))


def test_problem_pages_render_media_and_footer_substack_embed(db_path, monkeypatch):
    app = _live_default_app(db_path, monkeypatch)
    client = app.test_client()
    ids = {
        r["slug"]: r["id"]
        for r in query(db_path, "SELECT id, slug FROM problems")
    }
    checked_img = checked_video = 0
    for slug, entries in EXPECTED.items():
        if not entries:
            continue
        r = client.get(f"/problems/{ids[slug]}")
        assert r.status_code == 200
        html = r.data.decode()
        for e in entries:
            if e["media_type"] == "image":
                assert f'<img src="{e["url"]}"' in html.replace("&amp;", "&") or \
                    f'<img src="{e["url"].replace("&", "&amp;")}"' in html, (slug, e["url"])
                checked_img += 1
            else:
                assert f"https://www.youtube-nocookie.com/embed/{youtube_id(e['url'])}" in html, slug
                checked_video += 1
        assert 'id="progress-brief"' in html
        assert "<iframe" not in html.split("<footer", 1)[-1]
    assert checked_img == 35 and checked_video == 32

    home = client.get("/")
    assert home.status_code == 200
    assert 'id="progress-brief"' in home.data.decode()
    assert "substack.com/embed" not in home.data.decode()
    csp = home.headers["Content-Security-Policy"]
    assert "img-src 'self' data: https:" in csp
    frame = csp.split("frame-src", 1)[1].split(";", 1)[0]
    assert "https://www.youtube-nocookie.com" in frame and "https://*.substack.com" in frame
    assert home.headers["X-Frame-Options"] == "DENY"
    assert home.headers["X-Content-Type-Options"] == "nosniff"
