"""Rate limiting, CSRF lock, constant-time login, headers, and schema v6."""
from __future__ import annotations

import os
import sqlite3

import pytest
from werkzeug.security import check_password_hash

from app import create_app
from app.auth import DUMMY_PASSWORD_HASH
from app.config import Config, TestConfig, normalize_database_url
from app.db import SCHEMA_VERSION, init_db
from app.rate_limit import LIMITS, retry_after_seconds, window_start
from conftest import query

BROWSER_UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)


def _limited_app(db_path, **overrides):
    return create_app(
        TestConfig,
        DATABASE=str(db_path),
        RATELIMIT_ENABLED=True,
        SEED_SAMPLE_DATA=True,
        SEED_DEMO_USERS=True,
        **overrides,
    )


def _signup(client, handle="writer"):
    return client.post("/signup", data={
        "email": f"{handle}@example.org",
        "handle": handle,
        "display_name": handle.title(),
        "role_type": "researcher",
        "password": "password123",
        "password_confirm": "password123",
    })


# ---------------------------------------------------------------- unit helpers

def test_schema_version_is_15():
    assert SCHEMA_VERSION == 15


def test_window_helpers():
    assert window_start(100, 60) == 60
    assert retry_after_seconds(100, 60, 60) == 20
    assert LIMITS["login"] == (10, 15 * 60)
    assert LIMITS["signup"] == (5, 60 * 60)
    assert LIMITS["subscribe"] == (5, 60 * 60)
    assert LIMITS["write"] == (30, 10 * 60)
    assert LIMITS["suggest"] == (5, 60 * 60)
    assert LIMITS["inquiry"] == (5, 60 * 60)


def test_dummy_password_hash_is_werkzeug_scrypt():
    assert DUMMY_PASSWORD_HASH.startswith("scrypt:")
    assert check_password_hash(DUMMY_PASSWORD_HASH, "hpl-dummy-password-not-a-real-account")
    assert not check_password_hash(DUMMY_PASSWORD_HASH, "wrong-password")


def test_config_rate_limit_defaults():
    assert Config.RATELIMIT_ENABLED is True
    assert TestConfig.RATELIMIT_ENABLED is False


# ---------------------------------------------------------------- schema v6

def test_fresh_db_creates_rate_limits(app, db_path):
    tables = {row[0] for row in query(db_path, "SELECT name FROM sqlite_master WHERE type='table'")}
    assert "rate_limits" in tables
    cols = {row[1] for row in query(db_path, "PRAGMA table_info(rate_limits)")}
    assert cols == {"bucket_key", "window_start", "count"}
    indexes = {row[1] for row in query(db_path, "PRAGMA index_list(rate_limits)")}
    assert "idx_rate_limits_window" in indexes
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = 'schema_version'")[0][0] == "15"


def test_v5_to_v6_upgrade_is_additive_and_idempotent(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True, SEED_DEMO_USERS=True)
    before_problems = [tuple(r) for r in query(db_path, "SELECT * FROM problems ORDER BY id")]
    before_notes = [tuple(r) for r in query(db_path, "SELECT * FROM research_notes ORDER BY id")]
    before_media = [tuple(r) for r in query(db_path, "SELECT * FROM problem_media ORDER BY id")]
    conn = sqlite3.connect(db_path)
    conn.execute(
        "INSERT INTO daily_active_visitors (day, visitor_hash, user_id, created_at) "
        "VALUES ('2026-01-01', 'abc123', NULL, '2026-01-01T00:00:00Z')"
    )
    conn.execute("DROP TABLE IF EXISTS rate_limits")
    conn.execute("UPDATE schema_meta SET value = '5' WHERE key = 'schema_version'")
    conn.commit()
    conn.close()
    assert len(before_problems) == 98
    assert len(before_media) == 144
    assert len(before_notes) == 373

    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True, SEED_DEMO_USERS=True)
    assert [tuple(r) for r in query(db_path, "SELECT * FROM problems ORDER BY id")] == before_problems
    assert [tuple(r) for r in query(db_path, "SELECT * FROM research_notes ORDER BY id")] == before_notes
    assert [tuple(r) for r in query(db_path, "SELECT * FROM problem_media ORDER BY id")] == before_media
    assert query(db_path, "SELECT COUNT(*) FROM daily_active_visitors")[0][0] == 1
    tables = {row[0] for row in query(db_path, "SELECT name FROM sqlite_master WHERE type='table'")}
    assert "rate_limits" in tables
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = 'schema_version'")[0][0] == "15"

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True, SEED_DEMO_USERS=True)
    with app.app_context():
        assert init_db() == "no changes"
    assert query(db_path, "SELECT COUNT(*) FROM problems")[0][0] == 98
    assert query(db_path, "SELECT COUNT(*) FROM daily_active_visitors")[0][0] == 1


# ---------------------------------------------------------------- headers / CSRF / login

def test_security_headers_include_permissions_policy_and_object_src(client):
    response = client.get("/")
    assert response.headers["Permissions-Policy"] == "camera=(), microphone=(), geolocation=()"
    csp = response.headers["Content-Security-Policy"]
    assert "object-src 'none'" in csp
    assert "font-src 'self'" in csp
    assert "https://www.youtube-nocookie.com" in csp
    assert "https://*.substack.com" in csp
    assert "img-src 'self' data: https:" in csp


def test_production_locks_csrf_even_when_disabled(db_path, monkeypatch):
    monkeypatch.setenv("HPL_CSRF", "0")

    class Prod(Config):
        PRODUCTION = True
        SECRET_KEY = "prod-secret"
        SEED_SAMPLE_DATA = False
        CSRF_ENABLED = False
        RATELIMIT_ENABLED = False
        SESSION_COOKIE_SECURE = False

    app = create_app(Prod, DATABASE=str(db_path), CSRF_ENABLED=False)
    assert app.config["CSRF_ENABLED"] is True
    client = app.test_client()
    blocked = client.post("/login", data={"email": "x@example.org", "password": "password123"})
    assert blocked.status_code == 400


def test_unknown_login_still_verifies_dummy_hash(client, monkeypatch):
    seen = []
    real = check_password_hash

    def spy(password_hash, password):
        seen.append(password_hash)
        return real(password_hash, password)

    monkeypatch.setattr("app.auth.check_password_hash", spy)
    response = client.post("/login", data={"email": "nobody@example.org", "password": "password123"})
    assert response.status_code == 401
    assert seen == [DUMMY_PASSWORD_HASH]
    assert b"Incorrect email/handle or password." in response.data


def test_blank_user_agent_is_not_counted_as_dau(client, db_path):
    for ua in ("", "   ", "\t"):
        response = client.get("/", headers={"User-Agent": ua}, environ_base={"REMOTE_ADDR": "203.0.113.40"})
        assert response.status_code == 200
    assert query(db_path, "SELECT COUNT(*) FROM daily_active_visitors")[0][0] == 0
    counted = client.get("/", headers={"User-Agent": BROWSER_UA}, environ_base={"REMOTE_ADDR": "203.0.113.40"})
    assert counted.status_code == 200
    assert query(db_path, "SELECT COUNT(*) FROM daily_active_visitors")[0][0] == 1


# ---------------------------------------------------------------- rate limits (SQLite)

def test_login_rate_limit_returns_429(db_path, freeze_rate_limit_clock):
    app = _limited_app(db_path)
    client = app.test_client()
    _signup(client, "loginlimit")
    client.post("/logout")
    for _ in range(10):
        response = client.post("/login", data={"email": "loginlimit", "password": "wrong-password"})
        assert response.status_code == 401
    blocked = client.post("/login", data={"email": "loginlimit", "password": "wrong-password"})
    assert blocked.status_code == 429
    assert blocked.headers["Retry-After"].isdigit()
    assert int(blocked.headers["Retry-After"]) >= 1
    assert b"Too many requests" in blocked.data


def test_signup_rate_limit_returns_429(db_path, freeze_rate_limit_clock):
    app = _limited_app(db_path)
    client = app.test_client()
    for i in range(5):
        response = _signup(client, f"signup{i}")
        assert response.status_code == 302
        client.post("/logout")
    blocked = _signup(client, "signupx")
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers


def test_subscribe_rate_limit_returns_429(db_path, freeze_rate_limit_clock):
    app = _limited_app(db_path)
    client = app.test_client()
    for i in range(5):
        response = client.post("/subscribe", data={"email": f"reader{i}@example.org"})
        assert response.status_code == 302
    blocked = client.post("/subscribe", data={"email": "readerx@example.org"})
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers


def test_write_rate_limit_returns_429(db_path, freeze_rate_limit_clock):
    app = _limited_app(db_path)
    client = app.test_client()
    _signup(client, "ratelimitwriter")
    created = client.post("/problems", data={"title": "Rate limit host"})
    pid = int(created.headers["Location"].rstrip("/").split("/")[-1])
    thread = client.post(f"/problems/{pid}/threads", data={
        "title": "Host thread", "body": "Body", "thread_type": "discussion",
    })
    assert thread.status_code == 302
    tid = query(db_path, "SELECT id FROM threads WHERE problem_id = ? ORDER BY id DESC", (pid,))[0]["id"]
    import sqlite3
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("UPDATE threads SET review_status = 'published' WHERE id = ?", (tid,))
        conn.commit()
    finally:
        conn.close()
    # One write already used creating the thread. 29 more upvotes stay under 30.
    for _ in range(29):
        assert client.post(f"/problems/{pid}/threads/{tid}/upvote").status_code == 302
    blocked = client.post(f"/problems/{pid}/threads/{tid}/upvote")
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers


def test_rate_limit_allows_requests_after_window_boundary(db_path, freeze_rate_limit_clock):
    app = _limited_app(db_path)
    client = app.test_client()
    for _ in range(10):
        response = client.post("/login", data={"email": "nobody@example.org", "password": "wrong-password"})
        assert response.status_code == 401
    blocked = client.post("/login", data={"email": "nobody@example.org", "password": "wrong-password"})
    assert blocked.status_code == 429

    window_seconds = LIMITS["login"][1]
    start = window_start(int(freeze_rate_limit_clock["now"]), window_seconds)
    freeze_rate_limit_clock["now"] = float(start + window_seconds)
    allowed = client.post("/login", data={"email": "nobody@example.org", "password": "wrong-password"})
    assert allowed.status_code == 401
    assert b"Incorrect email/handle or password." in allowed.data


def test_rate_limit_prunes_expired_windows(db_path, freeze_rate_limit_clock):
    app = _limited_app(db_path)
    client = app.test_client()
    conn = sqlite3.connect(db_path)
    conn.execute(
        "INSERT INTO rate_limits (bucket_key, window_start, count) VALUES (?, ?, ?)",
        ("login:ip:expired", 1, 99),
    )
    conn.commit()
    conn.close()
    client.post("/login", data={"email": "nobody@example.org", "password": "password123"})
    remaining = query(db_path, "SELECT bucket_key FROM rate_limits WHERE bucket_key = 'login:ip:expired'")
    assert remaining == []


def test_rate_limit_db_errors_fail_open(db_path, monkeypatch, freeze_rate_limit_clock):
    app = _limited_app(db_path)
    client = app.test_client()

    def boom(*args, **kwargs):
        raise RuntimeError("rate limit store unavailable")

    monkeypatch.setattr("app.rate_limit.get_db", boom)
    response = client.post("/login", data={"email": "nobody@example.org", "password": "password123"})
    assert response.status_code == 401
    assert b"Incorrect email/handle or password." in response.data


def test_rate_limit_disabled_in_default_tests(client, freeze_rate_limit_clock):
    for _ in range(12):
        response = client.post("/login", data={"email": "nobody@example.org", "password": "password123"})
        assert response.status_code == 401


# ---------------------------------------------------------------- live Postgres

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
def test_postgres_schema_v6_rate_limits_and_429(freeze_rate_limit_clock):
    from app.db import connect

    url = normalize_database_url(POSTGRES_URL)
    _reset_postgres(url)

    class PgTest(TestConfig):
        DATABASE = url
        SEED_SAMPLE_DATA = True
        SEED_DEMO_USERS = True
        RATELIMIT_ENABLED = True

    app = create_app(PgTest, DATABASE=url)
    client = app.test_client()
    conn = connect(url)
    try:
        version = conn.execute(
            "SELECT value FROM schema_meta WHERE key = ?", ("schema_version",)
        ).fetchone()[0]
        assert version == "15"
        tables = {
            r[0] for r in conn.execute(
                "SELECT tablename FROM pg_catalog.pg_tables WHERE schemaname = 'public'"
            ).fetchall()
        }
        assert "rate_limits" in tables
        assert conn.execute("SELECT COUNT(*) FROM problems").fetchone()[0] == 98
        assert conn.execute("SELECT COUNT(*) FROM problem_media").fetchone()[0] == 144
        assert conn.execute("SELECT COUNT(*) FROM research_notes").fetchone()[0] == 373
    finally:
        conn.close()

    for i in range(5):
        assert client.post("/subscribe", data={"email": f"pg{i}@example.org"}).status_code == 302
    blocked = client.post("/subscribe", data={"email": "pgx@example.org"})
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers

    with app.app_context():
        assert init_db(url, seed_samples=True, seed_demo_users=True) == "no changes"


@pytest.mark.skipif(not POSTGRES_AVAILABLE, reason="PostgreSQL is not available")
def test_postgres_v5_to_v6_upgrade_preserves_catalog():
    from app.db import connect

    url = normalize_database_url(POSTGRES_URL)
    _reset_postgres(url)

    class PgTest(TestConfig):
        DATABASE = url
        SEED_SAMPLE_DATA = True
        SEED_DEMO_USERS = True

    create_app(PgTest, DATABASE=url)
    conn = connect(url)
    try:
        conn.execute(
            "INSERT INTO daily_active_visitors (day, visitor_hash, user_id, created_at) "
            "VALUES (?, ?, ?, ?)",
            ("2026-01-01", "pgvisitorhash000000000000000001", None, "2026-01-01T00:00:00Z"),
        )
        conn.execute("DROP TABLE rate_limits")
        conn.execute(
            "UPDATE schema_meta SET value = ? WHERE key = ?",
            ("5", "schema_version"),
        )
        conn.commit()
        problem_ids = [r[0] for r in conn.execute("SELECT id FROM problems ORDER BY id").fetchall()]
    finally:
        conn.close()

    app = create_app(PgTest, DATABASE=url)
    conn = connect(url)
    try:
        assert conn.execute("SELECT COUNT(*) FROM problems").fetchone()[0] == 98
        assert conn.execute("SELECT COUNT(*) FROM research_notes").fetchone()[0] == 373
        assert conn.execute("SELECT COUNT(*) FROM problem_media").fetchone()[0] == 144
        after_ids = [r[0] for r in conn.execute("SELECT id FROM problems ORDER BY id").fetchall()]
        assert after_ids == problem_ids
        assert conn.execute("SELECT COUNT(*) FROM daily_active_visitors").fetchone()[0] == 1
        version = conn.execute(
            "SELECT value FROM schema_meta WHERE key = ?", ("schema_version",)
        ).fetchone()[0]
        assert version == "15"
        tables = {
            r[0] for r in conn.execute(
                "SELECT tablename FROM pg_catalog.pg_tables WHERE schemaname = 'public'"
            ).fetchall()
        }
        assert "rate_limits" in tables
    finally:
        conn.close()

    with app.app_context():
        assert init_db(url, seed_samples=True, seed_demo_users=True) == "no changes"
