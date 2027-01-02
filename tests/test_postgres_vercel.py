"""Postgres adapter, URL detection, Vercel production mode, and WSGI entrypoint."""
from __future__ import annotations

import importlib
import json
import os
import sys
from pathlib import Path

import pytest

from app.config import (
    database_url_from_env,
    is_postgres_url,
    is_production,
    is_serverless,
    normalize_database_url,
    redact_database_url,
)
from app.db import (
    PG_INDEX_STATEMENTS,
    PG_SCHEMA_STATEMENTS,
    adapt_sql,
    prepare_postgres_sql,
    qmark_to_percent,
    rewrite_insert_or_ignore,
)


ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------- URL / env

def test_normalize_postgres_scheme():
    assert normalize_database_url("postgres://u:p@host/db") == "postgresql://u:p@host/db"
    assert normalize_database_url("postgresql://u:p@host/db") == "postgresql://u:p@host/db"
    assert normalize_database_url("  postgres://localhost/hpl  ") == "postgresql://localhost/hpl"
    assert normalize_database_url("") is None
    assert normalize_database_url(None) is None


def test_database_url_prefers_database_url(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgres://from-database-url/hpl")
    monkeypatch.setenv("POSTGRES_URL", "postgres://from-postgres-url/hpl")
    assert database_url_from_env() == "postgresql://from-database-url/hpl"


def test_database_url_falls_back_to_postgres_url(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("POSTGRES_URL", "postgres://from-postgres-url/hpl")
    assert database_url_from_env() == "postgresql://from-postgres-url/hpl"


def test_no_postgres_url_keeps_sqlite_default(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("POSTGRES_URL", raising=False)
    assert database_url_from_env() is None
    assert is_postgres_url("instance/hpl.db") is False
    assert is_postgres_url("postgresql://localhost/hpl") is True
    assert is_postgres_url("postgres://localhost/hpl") is True


def test_redact_database_url_hides_password():
    redacted = redact_database_url("postgresql://hpl:secret@db.example:5432/hpl")
    assert "secret" not in redacted
    assert "hpl:***@db.example:5432" in redacted


def test_vercel_env_enables_production(monkeypatch):
    monkeypatch.delenv("HPL_ENV", raising=False)
    monkeypatch.delenv("FLASK_ENV", raising=False)
    monkeypatch.delenv("VERCEL_ENV", raising=False)
    monkeypatch.setenv("VERCEL", "1")
    assert is_production() is True
    assert is_serverless() is True


def test_vercel_env_production_flag(monkeypatch):
    monkeypatch.delenv("HPL_ENV", raising=False)
    monkeypatch.delenv("FLASK_ENV", raising=False)
    monkeypatch.delenv("VERCEL", raising=False)
    monkeypatch.setenv("VERCEL_ENV", "production")
    assert is_production() is True


def test_hpl_env_production(monkeypatch):
    monkeypatch.delenv("VERCEL", raising=False)
    monkeypatch.delenv("VERCEL_ENV", raising=False)
    monkeypatch.setenv("HPL_ENV", "production")
    assert is_production() is True
    monkeypatch.setenv("HPL_ENV", "development")
    assert is_production() is False


# ---------------------------------------------------------------- SQL adapter

def test_qmark_placeholders_skip_string_literals():
    sql = "SELECT * FROM problems WHERE title = ? AND note = 'why?' AND slug = ?"
    converted = qmark_to_percent(sql)
    assert converted == "SELECT * FROM problems WHERE title = %s AND note = 'why?' AND slug = %s"
    escaped = qmark_to_percent("SELECT strftime('%Y', created_at) FROM problems WHERE id = ?")
    assert escaped == "SELECT strftime('%%Y', created_at) FROM problems WHERE id = %s"


def test_insert_or_ignore_becomes_on_conflict():
    sql = "INSERT OR IGNORE INTO reactions (user_id, target_type, target_id, reaction_type, created_at) VALUES (?, 'thread', ?, 'upvote', ?)"
    rewritten = rewrite_insert_or_ignore(sql)
    assert rewritten.startswith("INSERT INTO reactions")
    assert "ON CONFLICT DO NOTHING" in rewritten
    prepared, wants_id = prepare_postgres_sql(sql)
    assert "INSERT OR IGNORE" not in prepared
    assert "ON CONFLICT DO NOTHING" in prepared
    assert "RETURNING id" in prepared
    assert "%s" in prepared
    assert wants_id is True


def test_insert_returning_id_for_lastrowid():
    prepared, wants_id = prepare_postgres_sql(
        "INSERT INTO problems (slug, title) VALUES (?, ?)"
    )
    assert prepared.endswith("RETURNING id")
    assert wants_id is True
    meta, meta_wants = prepare_postgres_sql(
        "INSERT INTO schema_meta(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value"
    )
    assert "RETURNING" not in meta
    assert meta_wants is False


def test_adapt_sql_like_collate_and_is_not():
    adapted = adapt_sql(
        "SELECT DISTINCT domain FROM problems WHERE title LIKE ? ESCAPE '\\' "
        "ORDER BY domain COLLATE NOCASE"
    )
    assert "ILIKE" in adapted
    assert "COLLATE NOCASE" not in adapted
    assert "LOWER(domain)" in adapted
    slug_sql = adapt_sql("SELECT 1 FROM problems WHERE slug = ? AND id IS NOT ?")
    assert "IS DISTINCT FROM ?" in slug_sql


def test_postgres_ddl_uses_serial_and_constraints():
    ddl = "\n".join(PG_SCHEMA_STATEMENTS)
    assert "SERIAL PRIMARY KEY" in ddl
    assert "TEXT NOT NULL" in ddl
    assert "INTEGER NOT NULL" in ddl
    assert "UNIQUE (user_id, target_type, target_id, reaction_type)" in ddl
    assert "CHECK (role_type IN" in ddl
    assert "CHECK (thread_type IN" in ddl
    indexes = "\n".join(PG_INDEX_STATEMENTS)
    assert "CREATE UNIQUE INDEX IF NOT EXISTS idx_problems_slug" in indexes
    assert "LOWER(email)" in indexes


def test_vercel_config_does_not_rewrite_path_info():
    """Rewriting to /api/index overwrites PATH_INFO and 404s every Flask route."""
    vercel_json = ROOT / "vercel.json"
    if not vercel_json.exists():
        return
    payload = json.loads(vercel_json.read_text())
    rewrites = payload.get("rewrites") or []
    routes = payload.get("routes") or []
    for rule in list(rewrites) + list(routes):
        destination = str(rule.get("destination") or rule.get("dest") or "")
        assert "/api/index" not in destination


def _load_wsgi_entry(module_name, tmp_path, monkeypatch):
    db_file = tmp_path / f"{module_name.replace('.', '_')}.db"
    from app.config import Config

    monkeypatch.setattr(Config, "DATABASE", str(db_file))
    monkeypatch.setattr(Config, "SECRET_KEY", "vercel-test-secret")
    monkeypatch.setattr(Config, "PRODUCTION", False)
    monkeypatch.setattr(Config, "SEED_SAMPLE_DATA", True)
    monkeypatch.setattr(Config, "SEED_DEMO_USERS", False)
    sys.modules.pop(module_name, None)
    if module_name.startswith("api."):
        sys.modules.pop("api", None)
    return importlib.import_module(module_name)


def _assert_flask_paths_preserved(entry):
    assert hasattr(entry, "app")
    client = entry.app.test_client()
    health = client.get("/health")
    assert health.status_code == 200
    assert health.get_json() == {"status": "ok", "database": "ok"}
    home = client.get("/")
    assert home.status_code == 200
    assert b"Problems worth solving" in home.data
    assert b"/api/index" not in home.data
    assert client.get("/login").status_code == 200
    assert client.get("/signup").status_code == 200
    assert client.get("/problems/1").status_code == 200
    static = client.get("/static/style.css")
    assert static.status_code == 200
    assert b"site-header" in static.data


def test_wsgi_entrypoint_preserves_flask_paths(tmp_path, monkeypatch):
    entry = _load_wsgi_entry("wsgi", tmp_path, monkeypatch)
    _assert_flask_paths_preserved(entry)


def test_api_index_wsgi_import(tmp_path, monkeypatch):
    entry = _load_wsgi_entry("api.index", tmp_path, monkeypatch)
    _assert_flask_paths_preserved(entry)


def test_serverless_secret_falls_back_to_tmp(monkeypatch, tmp_path):
    from app import config

    monkeypatch.setattr(config, "is_serverless", lambda: True)
    monkeypatch.setattr(config, "TMP_SECRET_KEY_PATH", tmp_path / "hpl_secret_key")
    key = config.dev_secret_key()
    assert key
    assert (tmp_path / "hpl_secret_key").read_text().strip() == key
    assert config.dev_secret_key() == key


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
        from app.config import normalize_database_url

        with psycopg.connect(normalize_database_url(url), connect_timeout=3) as conn:
            conn.execute("SELECT 1")
        return True
    except Exception:
        return False


POSTGRES_URL = _postgres_url()
POSTGRES_AVAILABLE = _postgres_available(POSTGRES_URL) if POSTGRES_URL else False


def _reset_postgres(url: str) -> None:
    import psycopg
    from app.config import normalize_database_url

    with psycopg.connect(normalize_database_url(url), autocommit=True) as conn:
        conn.execute("DROP SCHEMA public CASCADE")
        conn.execute("CREATE SCHEMA public")


@pytest.mark.skipif(not POSTGRES_AVAILABLE, reason="PostgreSQL is not available")
def test_postgres_init_health_and_insert_lastrowid(monkeypatch):
    from app import create_app
    from app.config import TestConfig, normalize_database_url
    from app.db import connect, init_db

    url = normalize_database_url(POSTGRES_URL)
    _reset_postgres(url)

    class PgTest(TestConfig):
        DATABASE = url
        SEED_SAMPLE_DATA = True
        SEED_DEMO_USERS = True

    app = create_app(PgTest, DATABASE=url)
    client = app.test_client()
    health = client.get("/health")
    assert health.status_code == 200
    assert health.get_json()["database"] == "ok"

    home = client.get("/")
    assert home.status_code == 200
    assert b"Antimicrobial resistance" in home.data

    signup = client.post("/signup", data={
        "email": "pg@example.org", "handle": "pguser", "display_name": "PG User",
        "role_type": "researcher", "password": "password123", "password_confirm": "password123",
    })
    assert signup.status_code == 302
    created = client.post("/problems", data={
        "title": "Postgres problem", "description": "Stored in Postgres",
        "domain": "Health", "status": "Open", "priority": "High",
    })
    assert created.status_code == 302
    assert "/problems/" in created.headers["Location"]

    with app.app_context():
        conn = connect(url)
        try:
            row = conn.execute("SELECT id, title FROM problems WHERE title = ?", ("Postgres problem",)).fetchone()
            assert row["title"] == "Postgres problem"
            assert row[0] == row["id"]
            cur = conn.execute(
                "INSERT OR IGNORE INTO email_subscribers (email, role_type, source_page, created_at) "
                "VALUES (?, ?, ?, ?)",
                ("news@example.org", "curious", "/", "2026-01-01T00:00:00Z"),
            )
            conn.commit()
            assert cur.rowcount == 1
            dup = conn.execute(
                "INSERT OR IGNORE INTO email_subscribers (email, role_type, source_page, created_at) "
                "VALUES (?, ?, ?, ?)",
                ("news@example.org", "curious", "/", "2026-01-01T00:00:00Z"),
            )
            conn.commit()
            assert dup.rowcount == 0
        finally:
            conn.close()
        assert init_db(url, seed_samples=True, seed_demo_users=True) == "no changes"


@pytest.mark.skipif(not POSTGRES_AVAILABLE, reason="PostgreSQL is not available")
def test_postgres_concurrent_init_is_safe():
    from concurrent.futures import ThreadPoolExecutor

    from app.config import normalize_database_url
    from app.db import connect, init_db

    url = normalize_database_url(POSTGRES_URL)
    _reset_postgres(url)

    def _init():
        return init_db(url, seed_samples=True, seed_demo_users=False)

    with ThreadPoolExecutor(max_workers=4) as pool:
        reports = list(pool.map(lambda _: _init(), range(4)))
    assert all(isinstance(r, str) for r in reports)

    conn = connect(url)
    try:
        problems = conn.execute("SELECT COUNT(*) FROM problems").fetchone()[0]
        notes = conn.execute("SELECT COUNT(*) FROM research_notes").fetchone()[0]
        from app.catalog_50 import CATALOG_PROBLEMS

        catalog_notes = sum(len(p["research_notes"]) for p in CATALOG_PROBLEMS)
        from app.seed_catalog_updates import BIOSECURITY_EXPANSION_5

        bio_notes = sum(len(p["research_notes"]) for p in BIOSECURITY_EXPANSION_5)
        from app.seed_accepted_catalog import (
            EXISTING_BOTTLENECK_NOTES,
            EXISTING_PROBLEM_UPDATES,
            NEW_PROBLEMS,
        )
        from app.seed_accepted_catalog_v2 import (
            EXISTING_BOTTLENECK_NOTES as V2_BOTTLENECK_NOTES,
            EXISTING_PROBLEM_UPDATES as V2_PROBLEM_UPDATES,
            NEW_PROBLEMS as NEW_PROBLEMS_V2,
        )
        from app.seed_accepted_catalog_batch_007 import NEW_PROBLEMS as NEW_PROBLEMS_B7
        from app.seed_accepted_catalog_obesity_glp1 import NEW_PROBLEMS as NEW_PROBLEMS_OG
        from app.seed_accepted_catalog_cancer_vaccines import NEW_PROBLEMS as NEW_PROBLEMS_CV

        extra_notes = (
            sum(len(p["research_notes"]) for p in NEW_PROBLEMS)
            + len(EXISTING_BOTTLENECK_NOTES)
            + len(EXISTING_PROBLEM_UPDATES)
            + sum(len(p["research_notes"]) for p in NEW_PROBLEMS_V2)
            + len(V2_BOTTLENECK_NOTES)
            + len(V2_PROBLEM_UPDATES)
            + sum(len(p["research_notes"]) for p in NEW_PROBLEMS_B7)
            + sum(len(p["research_notes"]) for p in NEW_PROBLEMS_OG)
            + sum(len(p["research_notes"]) for p in NEW_PROBLEMS_CV)
        )
        assert problems == (
            6 + len(CATALOG_PROBLEMS) + len(BIOSECURITY_EXPANSION_5)
            + len(NEW_PROBLEMS) + len(NEW_PROBLEMS_V2) + len(NEW_PROBLEMS_B7)
            + len(NEW_PROBLEMS_OG) + len(NEW_PROBLEMS_CV)
        )
        from app.content_review import MERGED_FRAGMENT_NOTES
        from app.page_improvements import MALARIA_GENE_DRIVE_NOTE_COUNT, NEW_NOTE_COUNT
        from app.seed_researcher_notes import RESEARCHER_EXISTING_WORK_NOTES

        assert notes == (
            14 + catalog_notes + bio_notes + extra_notes - MERGED_FRAGMENT_NOTES
            + len(RESEARCHER_EXISTING_WORK_NOTES)
            + NEW_NOTE_COUNT
            + MALARIA_GENE_DRIVE_NOTE_COUNT
        )
    finally:
        conn.close()
