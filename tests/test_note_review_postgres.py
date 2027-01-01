"""PostgreSQL coverage for the community review migration and pending filter."""
from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor

import pytest

from app import create_app
from app.config import TestConfig, normalize_database_url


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
pytestmark = pytest.mark.skipif(not POSTGRES_AVAILABLE, reason="PostgreSQL is not available")


def _reset_postgres(url: str) -> None:
    import psycopg

    with psycopg.connect(normalize_database_url(url), autocommit=True) as conn:
        conn.execute("DROP SCHEMA public CASCADE")
        conn.execute("CREATE SCHEMA public")


def _pg_app(url: str, **kw):
    kw.setdefault("SEED_SAMPLE_DATA", True)
    kw.setdefault("SEED_DEMO_USERS", False)
    kw.setdefault("ADMIN_HANDLES", "editor")
    return create_app(TestConfig, DATABASE=url, **kw)


def test_postgres_init_on_empty_database_adds_review_schema():
    from app.db import SCHEMA_VERSION, connect, init_db

    url = normalize_database_url(POSTGRES_URL)
    _reset_postgres(url)
    app = _pg_app(url, SEED_SAMPLE_DATA=False)
    with app.app_context():
        report = init_db(url, seed_samples=False, seed_demo_users=False)
    assert isinstance(report, str)

    conn = connect(url)
    try:
        version = conn.execute("SELECT value FROM schema_meta WHERE key = ?", ("schema_version",)).fetchone()[0]
        assert version == str(SCHEMA_VERSION)
        thread_cols = {
            row[0]
            for row in conn.execute(
                "SELECT column_name FROM information_schema.columns WHERE table_name = 'threads'"
            )
        }
        comment_cols = {
            row[0]
            for row in conn.execute(
                "SELECT column_name FROM information_schema.columns WHERE table_name = 'comments'"
            )
        }
        assert {"review_status", "review_reason", "reviewed_by_actor", "reviewed_at", "open_call_id"} <= thread_cols
        assert {"review_status", "review_reason", "reviewed_by_actor", "reviewed_at"} <= comment_cols
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'"
            )
        }
        assert "community_reviews" in tables
        assert "review_audit" in tables
    finally:
        conn.close()
    with app.app_context():
        assert init_db(url, seed_samples=False, seed_demo_users=False) == "no changes"


def test_postgres_upgrade_keeps_existing_published_threads_and_comments():
    import psycopg

    from app.db import connect

    url = normalize_database_url(POSTGRES_URL)
    _reset_postgres(url)
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute(
            """
            CREATE TABLE problems (
                id SERIAL PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                domain TEXT NOT NULL DEFAULT 'Health',
                status TEXT NOT NULL DEFAULT 'Open',
                priority TEXT NOT NULL DEFAULT 'Medium',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE users (
                id SERIAL PRIMARY KEY,
                email TEXT NOT NULL UNIQUE,
                handle TEXT NOT NULL UNIQUE,
                display_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                role_type TEXT NOT NULL DEFAULT 'curious',
                affiliation TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE threads (
                id SERIAL PRIMARY KEY,
                problem_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                thread_type TEXT NOT NULL DEFAULT 'discussion',
                title TEXT NOT NULL,
                body TEXT NOT NULL DEFAULT '',
                source_url TEXT,
                score INTEGER NOT NULL DEFAULT 0,
                comment_count INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                deleted_at TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE comments (
                id SERIAL PRIMARY KEY,
                thread_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                parent_id INTEGER,
                body TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                deleted_at TEXT
            )
            """
        )
        conn.execute(
            "INSERT INTO problems (title, description, domain, status, priority, created_at, updated_at) "
            "VALUES ('Legacy problem', 'Already public.', 'Health', 'Open', 'Medium', "
            "'2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')"
        )
        conn.execute(
            "INSERT INTO users (email, handle, display_name, password_hash, role_type, created_at, updated_at) "
            "VALUES ('legacy@example.org', 'legacy', 'Legacy Author', 'unused', 'researcher', "
            "'2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')"
        )
        conn.execute(
            "INSERT INTO threads (problem_id, user_id, thread_type, title, body, created_at, updated_at) "
            "VALUES (1, 1, 'discussion', 'Already published note', 'This was public before review.', "
            "'2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')"
        )
        conn.execute(
            "INSERT INTO comments (thread_id, user_id, body, created_at, updated_at) "
            "VALUES (1, 1, 'Already published comment', '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')"
        )

    app = _pg_app(url, SEED_SAMPLE_DATA=False)
    conn = connect(url)
    try:
        thread = conn.execute(
            "SELECT review_status, title FROM threads WHERE title = ?",
            ("Already published note",),
        ).fetchone()
        comment = conn.execute(
            "SELECT review_status, body FROM comments WHERE body = ?",
            ("Already published comment",),
        ).fetchone()
        assert thread["review_status"] == "published"
        assert comment["review_status"] == "published"
    finally:
        conn.close()

    client = app.test_client()
    problem_html = client.get("/problems/1").get_data(as_text=True)
    assert "Already published note" in problem_html
    thread_html = client.get("/problems/1/threads/1").get_data(as_text=True)
    assert "Already published comment" in thread_html


def test_postgres_concurrent_init_keeps_review_schema_safe():
    from app.db import SCHEMA_VERSION, connect, init_db

    url = normalize_database_url(POSTGRES_URL)
    _reset_postgres(url)
    app = _pg_app(url, SEED_SAMPLE_DATA=False)
    _reset_postgres(url)

    def _init():
        with app.app_context():
            return init_db(url, seed_samples=False, seed_demo_users=False)

    with ThreadPoolExecutor(max_workers=4) as pool:
        reports = list(pool.map(lambda _: _init(), range(4)))
    assert all(isinstance(report, str) for report in reports)

    conn = connect(url)
    try:
        version = conn.execute("SELECT value FROM schema_meta WHERE key = ?", ("schema_version",)).fetchone()[0]
        assert version == str(SCHEMA_VERSION)
        count = conn.execute(
            "SELECT COUNT(*) FROM information_schema.columns "
            "WHERE table_name = 'threads' AND column_name = 'review_status'"
        ).fetchone()[0]
        assert count == 1
        reviews = conn.execute(
            "SELECT COUNT(*) FROM information_schema.tables "
            "WHERE table_schema = 'public' AND table_name = 'community_reviews'"
        ).fetchone()[0]
        assert reviews == 1
    finally:
        conn.close()


def test_postgres_pending_note_is_hidden_until_approved():
    from app.db import connect

    url = normalize_database_url(POSTGRES_URL)
    _reset_postgres(url)
    app = _pg_app(url)
    author = app.test_client()
    signup = author.post("/signup", data={
        "email": "pgauthor@example.org",
        "handle": "pgauthor",
        "display_name": "PG Author",
        "role_type": "researcher",
        "password": "password123",
    })
    assert signup.status_code == 302

    conn = connect(url)
    try:
        problem = conn.execute(
            "SELECT id FROM problems WHERE slug = ?",
            ("antimicrobial-resistance",),
        ).fetchone()
        assert problem is not None
        pid = problem["id"]
    finally:
        conn.close()

    posted = author.post(
        f"/problems/{pid}/threads",
        data={
            "thread_type": "discussion",
            "title": "Postgres pending note",
            "body": "This Postgres note should wait for review.",
            "source_url": "https://example.org/pg-note",
        },
        follow_redirects=True,
    )
    html = posted.get_data(as_text=True)
    assert posted.status_code == 200
    assert "Sent for review" in html
    assert "Usually within a few hours" in html
    assert "Pending review" in html
    assert "Postgres pending note" in html

    public = app.test_client().get(f"/problems/{pid}").get_data(as_text=True)
    assert "Postgres pending note" not in public
    assert "should wait for review" not in public

    conn = connect(url)
    try:
        thread = conn.execute(
            "SELECT id, review_status FROM threads WHERE title = ?",
            ("Postgres pending note",),
        ).fetchone()
        assert thread["review_status"] == "pending"
        review = conn.execute(
            "SELECT id FROM community_reviews WHERE item_type = 'thread' AND item_id = ?",
            (thread["id"],),
        ).fetchone()
    finally:
        conn.close()

    from app.db import connect as db_connect

    editor_conn = db_connect(url)
    try:
        editor_conn.execute(
            "INSERT INTO users (email, handle, display_name, password_hash, role_type, created_at, updated_at) "
            "VALUES (?, ?, ?, 'unused', 'researcher', '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')",
            ("editor@example.org", "editor", "Editor"),
        )
        editor_conn.commit()
        editor_id = editor_conn.execute("SELECT id FROM users WHERE handle = ?", ("editor",)).fetchone()["id"]
    finally:
        editor_conn.close()

    editor = app.test_client()
    with editor.session_transaction() as sess:
        sess["user_id"] = editor_id
    approved = editor.post(f"/admin/notes/{review['id']}/review", data={"action": "approve"})
    assert approved.status_code == 303
    published = app.test_client().get(f"/problems/{pid}").get_data(as_text=True)
    assert "Postgres pending note" in published
