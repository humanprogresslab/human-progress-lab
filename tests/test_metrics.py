"""Schema v5 DAU table, privacy-preserving visitor recording, and /api/metrics."""
from __future__ import annotations

import csv
import os
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from app import create_app
from app.config import TestConfig, normalize_database_url
from app.db import ROLE_TYPES, SCHEMA_VERSION, init_db
from app.metrics import is_bot_user_agent, visitor_hash
from conftest import query

BROWSER_UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)


def _utc_today():
    return datetime.now(timezone.utc).date()


def _count(db_path, table):
    return query(db_path, f"SELECT COUNT(*) AS c FROM {table}")[0]["c"]


def _dau_rows(db_path):
    return query(db_path, "SELECT day, visitor_hash, user_id, created_at FROM daily_active_visitors")


def _get(client, path="/", ip="203.0.113.10", ua=BROWSER_UA, **kwargs):
    headers = dict(kwargs.pop("headers", {}) or {})
    headers.setdefault("User-Agent", ua)
    return client.get(path, headers=headers, environ_base={"REMOTE_ADDR": ip}, **kwargs)


def _insert_dau(db_path, day, visitor_hash_value, user_id=None):
    conn = sqlite3.connect(db_path)
    conn.execute(
        "INSERT INTO daily_active_visitors (day, visitor_hash, user_id, created_at) "
        "VALUES (?, ?, ?, ?)",
        (day, visitor_hash_value, user_id, f"{day}T12:00:00Z"),
    )
    conn.commit()
    conn.close()


# ---------------------------------------------------------------- schema v5

def test_schema_version_is_16():
    assert SCHEMA_VERSION == 16


def test_fresh_db_creates_daily_active_visitors(app, db_path):
    tables = {row[0] for row in query(db_path, "SELECT name FROM sqlite_master WHERE type='table'")}
    assert "daily_active_visitors" in tables
    cols = {row[1] for row in query(db_path, "PRAGMA table_info(daily_active_visitors)")}
    assert cols == {"day", "visitor_hash", "user_id", "created_at"}
    indexes = {row[1] for row in query(db_path, "PRAGMA index_list(daily_active_visitors)")}
    assert "idx_daily_active_visitors_day" in indexes
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = 'schema_version'")[0][0] == "16"
    assert _count(db_path, "daily_active_visitors") == 0


def test_v4_to_v5_upgrade_is_additive_and_idempotent(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True, SEED_DEMO_USERS=True)
    before_problems = [tuple(r) for r in query(db_path, "SELECT * FROM problems ORDER BY id")]
    before_notes = [tuple(r) for r in query(db_path, "SELECT * FROM research_notes ORDER BY id")]
    before_media = [tuple(r) for r in query(db_path, "SELECT * FROM problem_media ORDER BY id")]
    before_users = [tuple(r) for r in query(db_path, "SELECT id, email, handle FROM users ORDER BY id")]
    assert len(before_problems) == 97
    assert len(before_media) == 143

    conn = sqlite3.connect(db_path)
    conn.execute("DROP TABLE IF EXISTS daily_active_visitors")
    conn.execute("UPDATE schema_meta SET value = '4' WHERE key = 'schema_version'")
    conn.commit()
    conn.close()

    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True, SEED_DEMO_USERS=True)
    assert [tuple(r) for r in query(db_path, "SELECT * FROM problems ORDER BY id")] == before_problems
    assert [tuple(r) for r in query(db_path, "SELECT * FROM research_notes ORDER BY id")] == before_notes
    assert [tuple(r) for r in query(db_path, "SELECT * FROM problem_media ORDER BY id")] == before_media
    assert [tuple(r) for r in query(db_path, "SELECT id, email, handle FROM users ORDER BY id")] == before_users
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = 'schema_version'")[0][0] == "16"
    tables = {row[0] for row in query(db_path, "SELECT name FROM sqlite_master WHERE type='table'")}
    assert "daily_active_visitors" in tables

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True, SEED_DEMO_USERS=True)
    with app.app_context():
        assert init_db() == "no changes"
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = 'schema_version'")[0][0] == "16"
    assert [tuple(r) for r in query(db_path, "SELECT * FROM problems ORDER BY id")] == before_problems


# ---------------------------------------------------------------- DAU recording

def test_same_visitor_is_deduplicated_within_utc_day(client, db_path):
    first = _get(client, "/")
    second = _get(client, "/login")
    assert first.status_code == 200
    assert second.status_code == 200
    rows = _dau_rows(db_path)
    assert len(rows) == 1
    assert rows[0]["day"] == _utc_today().isoformat()
    assert len(rows[0]["visitor_hash"]) == 32
    stored = " ".join(str(v) for v in rows[0])
    assert "203.0.113.10" not in stored
    assert "Mozilla" not in stored
    assert BROWSER_UA not in stored


def test_different_visitors_are_counted_separately(client, db_path):
    _get(client, "/", ip="203.0.113.10")
    _get(client, "/", ip="203.0.113.11")
    _get(client, "/", ip="203.0.113.10", ua=BROWSER_UA + " Other")
    assert _count(db_path, "daily_active_visitors") == 3


def test_health_static_api_and_favicon_are_not_recorded(client, db_path):
    assert _get(client, "/health").status_code == 200
    assert _get(client, "/static/style.css").status_code == 200
    metrics = _get(client, "/api/metrics")
    assert metrics.status_code == 200
    _get(client, "/favicon.ico")
    assert _count(db_path, "daily_active_visitors") == 0


def test_non_200_html_is_not_recorded(client, db_path):
    missing = _get(client, "/problems/does-not-exist-xyz")
    assert missing.status_code == 404
    assert _count(db_path, "daily_active_visitors") == 0


REAL_BROWSER_UAS = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (Linux; Android 11; CUBOT KINGKONG 5) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/96.0.4664.104 Mobile Safari/537.36",
    "Mozilla/5.0 (Linux; Android 10; CUBOT_NOVA) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/96.0.4664.104 Mobile Safari/537.36",
    "Mozilla/5.0 (Linux; Android 12; RobotPad-A1) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Linux; Android 13; SAMSUNG SM-S911B) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/23.0 Chrome/115.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (Linux; Android 15; SM-S911U Build/AP3A.240905.015.A2; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/137.0.7151.115 Mobile Safari/537.36 musical_ly_2024005030 AppName/musical_ly ByteLocale/en BytedanceWebview/d8a21c6",
    "Mozilla/5.0 (Linux; Android 13; ID bot 53) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (Linux; Android 13; Spider 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (Linux; Android 13; SPIDER 10) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (Linux; Android 13; Spider_A10) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (Linux; Android 13; XBot Junior) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (Linux; Android 13; mibot) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
)
BOT_UAS = (
    "Mozilla/5.0 (compatible; Googlebot/2.1)",
    "Googlebot/2.1",
    "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)",
    "bingbot/2.0",
    "AhrefsBot/7.0",
    "facebookexternalhit/1.1",
    "Twitterbot/1.0",
    "Slackbot-LinkExpanding",
    "curl/8.0",
    "python-requests/2.32.0",
    "wget/1.21",
    "Mozilla/5.0 (Linux; Android 5.0) AppleWebKit/537.36 (KHTML, like Gecko) Mobile Safari/537.36 (compatible; Bytespider; https://zhanzhang.toutiao.com/)",
    "Mozilla/5.0 (compatible; Baiduspider/2.0; +http://www.baidu.com/search/spider.html)",
    "Mozilla/5.0 (compatible; YandexImages/3.0; +http://yandex.com/bots)",
    "Mozilla/5.0 (compatible; Yahoo! Slurp; http://help.yahoo.com/help/us/ysearch/slurp)",
)
UA_ALL = Path(__file__).with_name("fixtures") / "ua-all.csv"
INTENDED_COUNTED = {
    "CUBOT KINGKONG",
    "CUBOT underscore",
    "Robot Android RobotPad-A1",
    "Logicom ID bot 53",
    "OSCAL Spider 8",
    "OSCAL SPIDER 10",
    "Spider_A10",
    "xTouch XBot Junior",
    "KGMotors mibot",
    "TikTok Android",
    "TikTok iOS",
}
INTENDED_BOTS = {"facebookexternalhit", "wget", "Yahoo Slurp"}


def test_ua_all_corpus_matches_main_except_intended_diffs():
    with UA_ALL.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) >= 77
    names = {row["name"] for row in rows}
    assert INTENDED_COUNTED <= names
    assert INTENDED_BOTS <= names
    for row in rows:
        bot = is_bot_user_agent(row["user_agent"])
        if row["name"] in INTENDED_COUNTED:
            assert bot is False, row["name"]
        elif row["name"] in INTENDED_BOTS:
            assert bot is True, row["name"]
        else:
            assert bot is (row["main_dau"] == "bot"), row["name"]


def test_bot_user_agent_tokens_do_not_match_cubot():
    for ua in REAL_BROWSER_UAS:
        assert is_bot_user_agent(ua) is False
    for ua in BOT_UAS:
        assert is_bot_user_agent(ua) is True
    assert is_bot_user_agent("") is True
    assert is_bot_user_agent("   ") is True


def test_cubot_user_agent_is_recorded_as_a_visitor(client, db_path):
    cubot = next(ua for ua in REAL_BROWSER_UAS if "CUBOT KINGKONG 5" in ua)
    response = _get(client, "/", ua=cubot)
    assert response.status_code == 200
    assert _count(db_path, "daily_active_visitors") == 1
    nova = _get(client, "/privacy", ua=next(ua for ua in REAL_BROWSER_UAS if "CUBOT_NOVA" in ua), ip="203.0.113.11")
    assert nova.status_code == 200
    robotpad = _get(client, "/privacy", ua=next(ua for ua in REAL_BROWSER_UAS if "RobotPad-A1" in ua), ip="203.0.113.12")
    assert robotpad.status_code == 200
    tiktok = _get(client, "/privacy", ua=next(ua for ua in REAL_BROWSER_UAS if "BytedanceWebview" in ua), ip="203.0.113.13")
    assert tiktok.status_code == 200
    assert _count(db_path, "daily_active_visitors") == 4


def test_bot_user_agents_are_not_recorded(client, db_path):
    bots = [
        "Googlebot/2.1",
        "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)",
        "example-crawler/1.0",
        "spider-bot",
        "HeadlessChrome/120.0.0.0",
        "curl/8.5.0",
        "python-urllib/3.12",
        "python-requests/2.32.0",
        "vercel-screenshot/1.0",
        "UptimeRobot/2.0",
        "monitoring-check",
        "",
        "   ",
        "\t",
    ]
    for ua in bots:
        response = _get(client, "/", ua=ua)
        assert response.status_code == 200
    assert _count(db_path, "daily_active_visitors") == 0


def test_signed_in_user_id_is_stored_without_pii(client, db_path):
    client.post("/signup", data={
        "email": "dau@example.org", "handle": "dauuser", "display_name": "DAU User",
        "role_type": "curious", "password": "password123", "password_confirm": "password123",
    })
    _get(client, "/")
    rows = _dau_rows(db_path)
    assert len(rows) == 1
    user_id = query(db_path, "SELECT id FROM users WHERE handle = 'dauuser'")[0]["id"]
    assert rows[0]["user_id"] == user_id
    stored = query(db_path, "SELECT * FROM daily_active_visitors")[0]
    blob = " ".join(str(stored[k]) for k in stored.keys())
    assert "203.0.113.10" not in blob
    assert BROWSER_UA not in blob


def test_visitor_hash_matches_hmac_design(app):
    day = "2026-12-26"
    digest = visitor_hash(app.config["SECRET_KEY"], day, "203.0.113.10", BROWSER_UA)
    assert digest == visitor_hash("test-secret", day, "203.0.113.10", BROWSER_UA)
    assert len(digest) == 32
    assert digest != visitor_hash("test-secret", day, "203.0.113.11", BROWSER_UA)


def test_dau_insert_failure_does_not_break_page(client, db_path, monkeypatch):
    def boom():
        raise RuntimeError("analytics write failed")

    monkeypatch.setattr("app.metrics.record_daily_active_visitor", boom)
    response = _get(client, "/")
    assert response.status_code == 200
    assert b"Problems worth solving" in response.data
    assert _count(db_path, "daily_active_visitors") == 0


# ---------------------------------------------------------------- /api/metrics

def test_api_metrics_returns_exact_aggregate_counts(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True, SEED_DEMO_USERS=True)
    client = app.test_client()
    today = _utc_today()
    yesterday = today - timedelta(days=1)
    six_days_ago = today - timedelta(days=6)
    eight_days_ago = today - timedelta(days=8)

    _insert_dau(db_path, today.isoformat(), "today-a")
    _insert_dau(db_path, today.isoformat(), "today-b")
    _insert_dau(db_path, yesterday.isoformat(), "yday-a")
    _insert_dau(db_path, six_days_ago.isoformat(), "week-a")
    _insert_dau(db_path, six_days_ago.isoformat(), "week-b")
    _insert_dau(db_path, six_days_ago.isoformat(), "week-c")
    _insert_dau(db_path, six_days_ago.isoformat(), "week-d")
    _insert_dau(db_path, eight_days_ago.isoformat(), "old-a")

    expected = {
        "registered_users": _count(db_path, "users"),
        "total_threads": _count(db_path, "threads"),
        "total_comments": _count(db_path, "comments"),
        "total_upvotes": query(
            db_path, "SELECT COUNT(*) AS c FROM reactions WHERE reaction_type = 'upvote'"
        )[0]["c"],
        "total_problems": _count(db_path, "problems"),
    }
    assert expected["total_problems"] == 97
    assert expected["registered_users"] > 0

    response = client.get("/api/metrics")
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    payload = response.get_json()
    assert payload["dau_today"] == 2
    assert payload["dau_yesterday"] == 1
    # 2 today + 1 yesterday + 4 from six days ago = 7 rows / 7 days = 1.0
    assert payload["dau_7d_avg"] == 1.0
    assert payload["registered_users"] == expected["registered_users"]
    assert payload["total_threads"] == expected["total_threads"]
    assert payload["total_comments"] == expected["total_comments"]
    assert payload["total_upvotes"] == expected["total_upvotes"]
    assert payload["total_problems"] == expected["total_problems"]
    assert payload["matters_to_me"] == 0
    assert payload["generated_at"].endswith("Z")
    datetime.strptime(payload["generated_at"], "%Y-%m-%dT%H:%M:%SZ")
    assert set(payload) == {
        "dau_today", "dau_yesterday", "dau_7d_avg", "registered_users",
        "signup_roles", "total_threads", "total_comments", "total_upvotes",
        "total_problems", "matters_to_me", "open_roles_pilot", "finding_of_the_day", "generated_at",
    }
    for key, value in payload.items():
        if key == "generated_at":
            continue
        if key == "dau_7d_avg":
            assert isinstance(value, float)
        elif key in ("signup_roles", "open_roles_pilot", "finding_of_the_day"):
            assert isinstance(value, dict)
            if key == "signup_roles":
                for role, count in value.items():
                    assert isinstance(role, str)
                    assert isinstance(count, int)
        else:
            assert isinstance(value, int)


def test_api_metrics_is_open_when_token_unset(client):
    response = client.get("/api/metrics")
    assert response.status_code == 200
    assert response.get_json()["dau_today"] == 0


def test_api_metrics_token_gate(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), METRICS_TOKEN="secret-metrics-token")
    client = app.test_client()

    missing = client.get("/api/metrics")
    assert missing.status_code == 401
    assert missing.get_json()["error"] == "unauthorized"
    assert missing.headers["Cache-Control"] == "no-store"

    wrong = client.get("/api/metrics", headers={"Authorization": "Bearer wrong-token"})
    assert wrong.status_code == 401

    wrong_header = client.get("/api/metrics", headers={"X-Metrics-Token": "nope"})
    assert wrong_header.status_code == 401

    bearer = client.get("/api/metrics", headers={"Authorization": "Bearer secret-metrics-token"})
    assert bearer.status_code == 200
    assert "dau_today" in bearer.get_json()

    alt = client.get("/api/metrics", headers={"X-Metrics-Token": "secret-metrics-token"})
    assert alt.status_code == 200
    assert alt.headers["Cache-Control"] == "no-store"


def test_api_metrics_signup_roles_include_zeros_and_no_pii(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=False, SEED_DEMO_USERS=False)
    client = app.test_client()

    empty = client.get("/api/metrics").get_json()
    assert empty["registered_users"] == 0
    assert empty["signup_roles"] == {role: 0 for role in ROLE_TYPES}
    assert set(empty["signup_roles"]) == set(ROLE_TYPES)

    signups = [
        ("maya.chen@example.org", "maya_chen", "Maya Chen", "researcher"),
        ("diego.alvarez@example.org", "diego_builds", "Diego Alvarez", "builder"),
        ("priya.nair@example.org", "priya_funds", "Priya Nair", "funder"),
        ("sam.okafor@example.org", "sam_curious", "Sam Okafor", "just_following"),
        ("lena.fischer@example.org", "lena_reports", "Lena Fischer", "practitioner"),
        ("second.funder@example.org", "second_funder", "Second Funder", "funder"),
    ]
    for email, handle, name, role in signups:
        response = client.post("/signup", data={
            "email": email, "handle": handle, "display_name": name,
            "role_type": role, "password": "password123",
        })
        assert response.status_code == 302
        client.post("/logout")

    payload = client.get("/api/metrics").get_json()
    assert payload["registered_users"] == 6
    assert payload["signup_roles"] == {
        "researcher": 1,
        "builder": 1,
        "funder": 2,
        "practitioner": 1,
        "just_following": 1,
    }
    blob = str(payload)
    for email, handle, name, _role in signups:
        assert email not in blob
        assert handle not in blob
        assert name not in blob
    for forbidden in ("email", "handle", "display_name", "user_id", "password"):
        assert forbidden not in payload
        assert forbidden not in payload["signup_roles"]
    user_ids = [str(row["id"]) for row in query(db_path, "SELECT id FROM users")]
    # Role counts are small integers; they must not be confused with leaking ids
    # by embedding user records. The payload keys stay aggregate-only.
    assert "users" not in payload
    assert all(isinstance(v, int) for v in payload["signup_roles"].values())
    assert sum(payload["signup_roles"].values()) == payload["registered_users"]
    assert user_ids  # accounts exist, but none of their identifiers are returned
    for uid in user_ids:
        assert uid not in payload["signup_roles"]


def test_api_metrics_omits_partner_inquiries(client, db_path):
    client.post("/partner", data={
        "organization": "Secret Pilot Org",
        "contact_name": "Hidden Contact",
        "email": "hidden-inquiry@example.org",
        "inquiry_type": "funder",
        "message": "We want to fund a private pilot.",
    })
    assert query(db_path, "SELECT COUNT(*) FROM partner_inquiries")[0][0] == 1
    payload = client.get("/api/metrics").get_json()
    blob = str(payload)
    assert "Secret Pilot Org" not in blob
    assert "Hidden Contact" not in blob
    assert "hidden-inquiry@example.org" not in blob
    assert "partner_inquiries" not in payload
    assert "inquiries" not in payload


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
def test_postgres_schema_v5_dau_and_metrics():
    from app.db import connect

    url = normalize_database_url(POSTGRES_URL)
    _reset_postgres(url)

    class PgTest(TestConfig):
        DATABASE = url
        SEED_SAMPLE_DATA = True
        SEED_DEMO_USERS = True

    app = create_app(PgTest, DATABASE=url)
    client = app.test_client()
    home = _get(client, "/")
    assert home.status_code == 200
    metrics = client.get("/api/metrics")
    assert metrics.status_code == 200
    payload = metrics.get_json()
    assert payload["dau_today"] == 1
    assert payload["total_problems"] == 97
    assert metrics.headers["Cache-Control"] == "no-store"

    conn = connect(url)
    try:
        version = conn.execute(
            "SELECT value FROM schema_meta WHERE key = ?", ("schema_version",)
        ).fetchone()[0]
        assert version == "16"
        rows = conn.execute(
            "SELECT day, visitor_hash, user_id FROM daily_active_visitors"
        ).fetchall()
        assert len(rows) == 1
        assert len(rows[0]["visitor_hash"]) == 32
        notes = conn.execute("SELECT COUNT(*) FROM research_notes").fetchone()[0]
        media = conn.execute("SELECT COUNT(*) FROM problem_media").fetchone()[0]
        problems = conn.execute("SELECT COUNT(*) FROM problems").fetchone()[0]
        assert problems == 97
        assert media == 143
        assert notes == 356
        _get(client, "/")
        again = conn.execute("SELECT COUNT(*) FROM daily_active_visitors").fetchone()[0]
        assert again == 1
    finally:
        conn.close()


@pytest.mark.skipif(not POSTGRES_AVAILABLE, reason="PostgreSQL is not available")
def test_postgres_v4_to_v5_upgrade_preserves_catalog():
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
        before_problems = conn.execute("SELECT COUNT(*) FROM problems").fetchone()[0]
        before_notes = conn.execute("SELECT COUNT(*) FROM research_notes").fetchone()[0]
        before_media = conn.execute("SELECT COUNT(*) FROM problem_media").fetchone()[0]
        problem_ids = [r[0] for r in conn.execute("SELECT id FROM problems ORDER BY id").fetchall()]
        conn.execute("DROP TABLE daily_active_visitors")
        conn.execute(
            "UPDATE schema_meta SET value = ? WHERE key = ?",
            ("4", "schema_version"),
        )
        conn.commit()
    finally:
        conn.close()

    assert before_problems == 97
    assert before_media == 143
    assert before_notes == 356

    app = create_app(PgTest, DATABASE=url)
    client = app.test_client()
    conn = connect(url)
    try:
        assert conn.execute("SELECT COUNT(*) FROM problems").fetchone()[0] == 97
        assert conn.execute("SELECT COUNT(*) FROM research_notes").fetchone()[0] == 356
        assert conn.execute("SELECT COUNT(*) FROM problem_media").fetchone()[0] == 143
        after_ids = [r[0] for r in conn.execute("SELECT id FROM problems ORDER BY id").fetchall()]
        assert after_ids == problem_ids
        version = conn.execute(
            "SELECT value FROM schema_meta WHERE key = ?", ("schema_version",)
        ).fetchone()[0]
        assert version == "16"
        tables = {
            r[0] for r in conn.execute(
                "SELECT tablename FROM pg_catalog.pg_tables WHERE schemaname = 'public'"
            ).fetchall()
        }
        assert "daily_active_visitors" in tables
    finally:
        conn.close()

    home = _get(client, "/")
    assert home.status_code == 200
    payload = client.get("/api/metrics").get_json()
    assert payload["dau_today"] == 1
    assert payload["total_problems"] == 97
