"""Local Wikimedia media files, URL rewrite, image attributes, and media-first catalog order."""
from __future__ import annotations

import os
import re
import sqlite3
from pathlib import Path

import pytest

from app import create_app
from app.catalog_50 import CATALOG_PROBLEMS, WIKIMEDIA_LOCAL_MEDIA
from app.config import TestConfig, normalize_database_url
from app.db import WIKIMEDIA_THUMB_KEY, init_db
from app.media import validate_media_url
from conftest import ensure_signed_in, query

MEDIA_KEY = "seed_catalog_50_media_v1"
IMG_ATTRS = ('loading="lazy"', 'decoding="async"', 'referrerpolicy="no-referrer"')
STATIC_MEDIA_DIR = Path(__file__).resolve().parent.parent / "app" / "static" / "media"
LOCAL_PATH_RE = re.compile(r"^/static/media/[a-z0-9._-]+$")


def _catalog_image_urls():
    urls = []
    for problem in CATALOG_PROBLEMS:
        for item in problem.get("media") or []:
            if item.get("media_type") == "image":
                urls.append(item.get("url") or "")
    return urls


def _homepage_titles(html: str) -> list[str]:
    return re.findall(
        r'class="problem-card-title"><a href="[^"]+">([^<]+)</a>',
        html,
    )


def _img_tags(html: str) -> list[str]:
    return re.findall(r"<img\b[^>]*>", html)


def _magic_kind(data: bytes) -> str | None:
    if data.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    return None


def test_local_wikimedia_files_are_compact_images():
    assert STATIC_MEDIA_DIR.is_dir()
    expected = {local.rsplit("/", 1)[-1] for _original, _thumb, local in WIKIMEDIA_LOCAL_MEDIA}
    present = {p.name for p in STATIC_MEDIA_DIR.iterdir() if p.is_file()}
    assert expected <= present
    for _original, _thumb, local in WIKIMEDIA_LOCAL_MEDIA:
        assert LOCAL_PATH_RE.match(local)
        safe, err = validate_media_url(local)
        assert err is None and safe == local
        path = STATIC_MEDIA_DIR / local.rsplit("/", 1)[-1]
        data = path.read_bytes()
        assert _magic_kind(data) in {"jpeg", "png"}
        assert 0 < len(data) < 300_000


def test_catalog_wikimedia_entries_use_local_static_paths():
    catalog_images = _catalog_image_urls()
    local_paths = {local for _original, _thumb, local in WIKIMEDIA_LOCAL_MEDIA}
    assert local_paths <= set(catalog_images)
    assert len(local_paths) == 10
    for url in catalog_images:
        assert "upload.wikimedia.org" not in url
        if url.startswith("/"):
            assert LOCAL_PATH_RE.match(url)


def test_fresh_seed_stores_local_media_paths_and_marker(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    stored = {row["url"] for row in query(db_path, "SELECT url FROM problem_media")}
    local_paths = {local for _original, _thumb, local in WIKIMEDIA_LOCAL_MEDIA}
    originals = {original for original, _thumb, _local in WIKIMEDIA_LOCAL_MEDIA}
    thumbs = {thumb for _original, thumb, _local in WIKIMEDIA_LOCAL_MEDIA}
    assert local_paths <= stored
    assert stored.isdisjoint(originals)
    assert stored.isdisjoint(thumbs)
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (MEDIA_KEY,))[0][0] == "done"
    assert query(
        db_path, "SELECT value FROM schema_meta WHERE key = ?", (WIKIMEDIA_THUMB_KEY,)
    )[0][0] == "done"


def _restore_pre_local_wikimedia_rows(db_path, *, delete_original=None, rewrite_original=None):
    """Put a seeded DB back into the live Neon state: original Commons URLs, media marker set."""
    conn = sqlite3.connect(db_path)
    for original, _thumb, local in WIKIMEDIA_LOCAL_MEDIA:
        conn.execute("UPDATE problem_media SET url = ? WHERE url = ?", (original, local))
    if delete_original:
        conn.execute("DELETE FROM problem_media WHERE url = ?", (delete_original,))
    if rewrite_original:
        original, replacement = rewrite_original
        conn.execute("UPDATE problem_media SET url = ? WHERE url = ?", (replacement, original))
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (WIKIMEDIA_THUMB_KEY,))
    conn.commit()
    conn.close()
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (MEDIA_KEY,))[0][0] == "done"
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (WIKIMEDIA_THUMB_KEY,)) == []


def test_optimize_wikimedia_thumbs_upgrades_existing_originals_idempotently(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    _restore_pre_local_wikimedia_rows(db_path)
    originals = {original for original, _thumb, _local in WIKIMEDIA_LOCAL_MEDIA}
    before = {
        row["url"]
        for row in query(db_path, "SELECT url FROM problem_media")
        if row["url"] in originals
    }
    assert before == originals

    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)

    stored = {row["url"] for row in query(db_path, "SELECT url FROM problem_media")}
    local_paths = {local for _original, _thumb, local in WIKIMEDIA_LOCAL_MEDIA}
    assert originals.isdisjoint(stored)
    assert local_paths <= stored
    assert query(
        db_path, "SELECT value FROM schema_meta WHERE key = ?", (WIKIMEDIA_THUMB_KEY,)
    )[0][0] == "done"

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    with app.app_context():
        assert init_db() == "no changes"
    stored_again = {row["url"] for row in query(db_path, "SELECT url FROM problem_media")}
    assert stored_again == stored


def test_optimize_wikimedia_thumbs_respects_deleted_and_rewritten_rows(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    deleted_original = WIKIMEDIA_LOCAL_MEDIA[0][0]
    rewritten_original = WIKIMEDIA_LOCAL_MEDIA[1][0]
    rewritten_local = WIKIMEDIA_LOCAL_MEDIA[1][2]
    curator_url = "https://example.com/curator-replacement.jpg"
    _restore_pre_local_wikimedia_rows(
        db_path,
        delete_original=deleted_original,
        rewrite_original=(rewritten_original, curator_url),
    )
    before_count = query(db_path, "SELECT COUNT(*) AS c FROM problem_media")[0]["c"]

    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)

    urls = [row["url"] for row in query(db_path, "SELECT url FROM problem_media")]
    assert deleted_original not in urls
    assert WIKIMEDIA_LOCAL_MEDIA[0][2] not in urls
    assert rewritten_original not in urls
    assert rewritten_local not in urls
    assert curator_url in urls
    remaining_originals = {original for original, _thumb, _local in WIKIMEDIA_LOCAL_MEDIA[2:]}
    remaining_local = {local for _original, _thumb, local in WIKIMEDIA_LOCAL_MEDIA[2:]}
    assert remaining_originals.isdisjoint(urls)
    assert remaining_local <= set(urls)
    assert query(db_path, "SELECT COUNT(*) AS c FROM problem_media")[0]["c"] == before_count
    assert query(
        db_path, "SELECT value FROM schema_meta WHERE key = ?", (WIKIMEDIA_THUMB_KEY,)
    )[0][0] == "done"


def test_card_and_detail_images_set_referrerpolicy_and_async_decoding(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    client = app.test_client()
    home = client.get("/").get_data(as_text=True)
    card_imgs = [tag for tag in _img_tags(home) if "/static/media/" in tag or "https://" in tag]
    assert card_imgs, "expected homepage card thumbnails"
    for tag in card_imgs:
        for attr in IMG_ATTRS:
            assert attr in tag, tag
    assert any("/static/media/" in tag for tag in card_imgs)

    slug = next(
        p["slug"]
        for p in CATALOG_PROBLEMS
        if any(
            (item.get("media_type") == "image" and str(item.get("url") or "").startswith("/static/media/"))
            for item in (p.get("media") or [])
        )
    )
    detail = client.get(f"/problems/{slug}").get_data(as_text=True)
    detail_imgs = [tag for tag in _img_tags(detail) if "/static/media/" in tag]
    assert detail_imgs
    for tag in detail_imgs:
        for attr in IMG_ATTRS:
            assert attr in tag, tag
    local = detail_imgs[0].split('src="', 1)[1].split('"', 1)[0]
    served = client.get(local)
    assert served.status_code == 200
    assert served.mimetype.startswith("image/")


def test_homepage_sorts_by_priority_then_media_within_tier(client, db_path):
    ensure_signed_in(client)
    specs = [
        ("No media critical", "Critical", None),
        ("Media high", "High", "https://example.com/high.jpg"),
        ("Media critical", "Critical", "https://example.com/critical.jpg"),
        ("No media high", "High", None),
        ("Media medium later", "Medium", "https://example.com/medium.jpg"),
    ]
    for title, priority, image in specs:
        data = {
            "title": title,
            "description": "Ordering check.",
            "domain": "Health",
            "status": "Open",
            "priority": priority,
        }
        if image:
            data["image_url"] = image
        response = client.post("/problems", data=data)
        assert response.status_code == 302

    html = client.get("/").get_data(as_text=True)
    titles = _homepage_titles(html)
    created = [
        "Media critical",
        "No media critical",
        "Media high",
        "No media high",
        "Media medium later",
    ]
    positions = [titles.index(title) for title in created]
    assert positions == sorted(positions)
    assert titles.index("Media critical") < titles.index("No media critical")
    assert titles.index("No media critical") < titles.index("Media high")
    assert titles.index("Media high") < titles.index("No media high")
    assert titles.index("No media high") < titles.index("Media medium later")

    rank = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
    media_ids = {
        row["id"]
        for row in query(
            db_path,
            "SELECT DISTINCT p.id FROM problems p "
            "JOIN problem_media pm ON pm.problem_id = p.id",
        )
    }
    previous_rank = -1
    seen_no_media_in_tier = False
    current_rank = None
    for title in titles:
        row = query(db_path, "SELECT id, priority FROM problems WHERE title = ?", (title,))[0]
        this_rank = rank[row["priority"]]
        assert this_rank >= previous_rank
        if this_rank != current_rank:
            current_rank = this_rank
            seen_no_media_in_tier = False
        has_media = row["id"] in media_ids
        if not has_media:
            seen_no_media_in_tier = True
        elif seen_no_media_in_tier:
            raise AssertionError(
                f"media problem {title!r} appeared after a no-media problem in the same priority tier"
            )
        previous_rank = this_rank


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
def test_postgres_startup_rewrites_preexisting_wikimedia_originals():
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
        for original, _thumb, local in WIKIMEDIA_LOCAL_MEDIA:
            conn.execute("UPDATE problem_media SET url = ? WHERE url = ?", (original, local))
        deleted_original = WIKIMEDIA_LOCAL_MEDIA[0][0]
        conn.execute("DELETE FROM problem_media WHERE url = ?", (deleted_original,))
        conn.execute("DELETE FROM schema_meta WHERE key = ?", (WIKIMEDIA_THUMB_KEY,))
        conn.commit()
        marker = conn.execute(
            "SELECT value FROM schema_meta WHERE key = ?", (MEDIA_KEY,)
        ).fetchone()
        assert marker[0] == "done"
        leftover = conn.execute(
            "SELECT COUNT(*) FROM problem_media WHERE url = ?",
            (WIKIMEDIA_LOCAL_MEDIA[1][0],),
        ).fetchone()[0]
        assert leftover == 1
    finally:
        conn.close()

    create_app(PgTest, DATABASE=url)

    conn = connect(url)
    try:
        urls = [row[0] for row in conn.execute("SELECT url FROM problem_media").fetchall()]
        assert all("upload.wikimedia.org" not in url for url in urls)
        originals = {original for original, _thumb, _local in WIKIMEDIA_LOCAL_MEDIA}
        thumbs = {thumb for _original, thumb, _local in WIKIMEDIA_LOCAL_MEDIA}
        assert originals.isdisjoint(urls)
        assert thumbs.isdisjoint(urls)
        assert WIKIMEDIA_LOCAL_MEDIA[0][2] not in urls
        for _original, _thumb, local in WIKIMEDIA_LOCAL_MEDIA[1:]:
            assert local in urls
            assert local.startswith("/static/media/")
        done = conn.execute(
            "SELECT value FROM schema_meta WHERE key = ?", (WIKIMEDIA_THUMB_KEY,)
        ).fetchone()
        assert done[0] == "done"
        media_done = conn.execute(
            "SELECT value FROM schema_meta WHERE key = ?", (MEDIA_KEY,)
        ).fetchone()
        assert media_done[0] == "done"
    finally:
        conn.close()
