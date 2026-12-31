"""Preview deployments must never open the production Postgres database."""
from __future__ import annotations

import sqlite3
from pathlib import Path

from app import create_app
from app.config import (
    PREVIEW_SQLITE_LOG,
    PREVIEW_SQLITE_PATH,
    Config,
    default_sqlite_path,
    resolve_database_target,
)
from app.db import connect, connect_postgres, init_db


BOGUS_POSTGRES = "postgresql://preview:secret@127.0.0.1:1/production-neon"
OTHER_POSTGRES_VARS = (
    "POSTGRES_URL",
    "POSTGRES_URL_NON_POOLING",
    "POSTGRES_PRISMA_URL",
    "POSTGRES_URL_NO_SSL",
    "DATABASE_URL_UNPOOLED",
    "NEON_DATABASE_URL",
)


def _forbid_postgres(monkeypatch):
    def boom(*_args, **_kwargs):
        raise AssertionError("preview must not attempt a Postgres connection")

    monkeypatch.setattr("psycopg.connect", boom)
    monkeypatch.setattr("app.db.connect_postgres", boom)


def _preview_env(monkeypatch, db_path, **extra):
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("VERCEL_ENV", "preview")
    monkeypatch.setenv("SECRET_KEY", "preview-test-secret")
    monkeypatch.setenv("DATABASE_URL", BOGUS_POSTGRES)
    monkeypatch.setenv("POSTGRES_URL", BOGUS_POSTGRES)
    for name in OTHER_POSTGRES_VARS:
        monkeypatch.setenv(name, BOGUS_POSTGRES)
    monkeypatch.delenv("PREVIEW_DATABASE_URL", raising=False)
    monkeypatch.setattr("app.config.PREVIEW_SQLITE_PATH", str(db_path))
    for key, value in extra.items():
        if value is None:
            monkeypatch.delenv(key, raising=False)
        else:
            monkeypatch.setenv(key, value)


def test_preview_resolve_ignores_production_postgres_urls(monkeypatch, tmp_path):
    db_path = tmp_path / "hpl-preview.db"
    _preview_env(monkeypatch, db_path)
    assert resolve_database_target() == str(db_path)
    assert PREVIEW_SQLITE_PATH == "/tmp/hpl-preview.db"


def test_preview_boots_sqlite_catalog_and_writes(monkeypatch, tmp_path, caplog):
    db_path = tmp_path / "hpl-preview.db"
    _preview_env(monkeypatch, db_path)
    _forbid_postgres(monkeypatch)

    class PreviewConfig(Config):
        PRODUCTION = True
        SECRET_KEY = "preview-test-secret"
        SEED_SAMPLE_DATA = True
        SEED_DEMO_USERS = False
        CSRF_ENABLED = True
        RATELIMIT_ENABLED = False
        SESSION_COOKIE_SECURE = False

    with caplog.at_level("INFO"):
        app = create_app(PreviewConfig)

    assert app.config["DATABASE"] == str(db_path)
    assert app.config["DATABASE_URL"] in (None, "")
    assert Path(app.config["DATABASE"]).exists()
    assert PREVIEW_SQLITE_LOG in caplog.text
    assert BOGUS_POSTGRES not in caplog.text
    assert "preview:secret@" not in caplog.text

    client = app.test_client()
    health = client.get("/health")
    assert health.status_code == 200
    assert health.get_json() == {"status": "ok", "database": "ok"}

    home = client.get("/")
    assert home.status_code == 200
    html = home.get_data(as_text=True)
    assert "Preview build: test data" in html
    assert "97 problems" in html
    assert home.headers["Content-Security-Policy"] == (
        "default-src 'self'; img-src 'self' data: https:; "
        "frame-src https://www.youtube-nocookie.com https://*.substack.com; "
        "style-src 'self' 'unsafe-inline'; script-src 'self'; font-src 'self'; "
        "object-src 'none'; form-action 'self' https://humanprogresslab.substack.com; frame-ancestors 'none'; base-uri 'self'"
    )

    metrics = client.get("/api/metrics")
    assert metrics.status_code == 200
    assert metrics.get_json()["total_problems"] == 97

    token_page = client.get("/signup")
    csrf = token_page.get_data(as_text=True).split('name="csrf_token" value="', 1)[1].split('"', 1)[0]
    signup = client.post("/signup", data={
        "email": "preview@example.org",
        "handle": "previewqa",
        "display_name": "Preview QA",
        "role_type": "researcher",
        "password": "password123",
        "password_confirm": "password123",
        "csrf_token": csrf,
    })
    assert signup.status_code == 302

    conn = sqlite3.connect(db_path)
    try:
        problems = conn.execute("SELECT COUNT(*) FROM problems").fetchone()[0]
        users = conn.execute(
            "SELECT handle FROM users WHERE handle = ?", ("previewqa",)
        ).fetchone()
    finally:
        conn.close()
    assert problems == 97
    assert users is not None

    with app.app_context():
        report = init_db()
        assert isinstance(report, str)
        opened = connect(BOGUS_POSTGRES)
        try:
            opened.execute("SELECT 1").fetchone()
            assert not hasattr(opened, "engine") or getattr(opened, "engine", "sqlite") != "postgres"
        finally:
            opened.close()


def test_preview_sqlite_seeds_and_migrates_open_roles(monkeypatch, tmp_path):
    db_path = tmp_path / "preview-open-roles.db"
    _preview_env(monkeypatch, db_path)
    _forbid_postgres(monkeypatch)

    class PreviewConfig(Config):
        PRODUCTION = True
        SECRET_KEY = "preview-test-secret"
        SEED_SAMPLE_DATA = True
        SEED_DEMO_USERS = False
        CSRF_ENABLED = True
        RATELIMIT_ENABLED = False
        SESSION_COOKIE_SECURE = False
        OPEN_ROLES_FETCH = False

    app = create_app(PreviewConfig)
    assert app.config["DATABASE"] == str(db_path)

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        maps = conn.execute("SELECT COUNT(*) FROM problem_opportunity_sources").fetchone()[0]
        seed_marker = conn.execute(
            "SELECT value FROM schema_meta WHERE key = 'open_roles_seed_v1'"
        ).fetchone()
        defaults_marker = conn.execute(
            "SELECT value FROM schema_meta WHERE key = 'open_roles_defaults_v2'"
        ).fetchone()
        filters_marker = conn.execute(
            "SELECT value FROM schema_meta WHERE key = 'open_roles_filters_v3'"
        ).fetchone()
        afresh_filters = conn.execute(
            "SELECT filters_json FROM problem_opportunity_sources "
            "WHERE source_id = (SELECT id FROM opportunity_sources WHERE token = 'afresh')"
        ).fetchone()[0]
        form_url = conn.execute(
            "SELECT board_url FROM opportunity_sources WHERE token = 'formenergy'"
        ).fetchone()[0]
        conn.execute("DELETE FROM opportunity_sources WHERE token = 'helion'")
        conn.execute(
            "DELETE FROM problem_opportunity_sources WHERE source_id = "
            "(SELECT id FROM opportunity_sources WHERE token = 'planetlabs')"
        )
        conn.commit()
    finally:
        conn.close()

    assert maps == 15
    assert seed_marker is not None and seed_marker[0] == "done"
    assert defaults_marker is not None and defaults_marker[0] == "done"
    assert filters_marker is not None and filters_marker[0] == "done"
    assert "customer success" in afresh_filters
    assert form_url == "https://formenergy.com/careers/open-jobs/"

    with app.app_context():
        init_db()
        opened = connect(app.config["DATABASE"])
        try:
            opened.execute("SELECT 1").fetchone()
        finally:
            opened.close()

    conn = sqlite3.connect(db_path)
    try:
        helion = conn.execute(
            "SELECT id FROM opportunity_sources WHERE token = 'helion'"
        ).fetchall()
        planet_maps = conn.execute(
            "SELECT m.id FROM problem_opportunity_sources m "
            "JOIN opportunity_sources s ON s.id = m.source_id WHERE s.token = 'planetlabs'"
        ).fetchall()
        remaining = conn.execute("SELECT COUNT(*) FROM problem_opportunity_sources").fetchone()[0]
    finally:
        conn.close()
    assert helion == []
    assert planet_maps == []
    assert remaining == 13


def test_preview_cli_init_db_stays_on_sqlite(monkeypatch, tmp_path):
    db_path = tmp_path / "cli-preview.db"
    _preview_env(monkeypatch, db_path)
    _forbid_postgres(monkeypatch)

    class PreviewConfig(Config):
        PRODUCTION = False
        SECRET_KEY = "preview-test-secret"
        SEED_SAMPLE_DATA = True
        SEED_DEMO_USERS = False

    app = create_app(PreviewConfig)
    runner = app.test_cli_runner()
    result = runner.invoke(args=["init-db"])
    assert result.exit_code == 0, result.output
    assert str(db_path) in result.output
    assert "postgresql://" not in result.output
    conn = sqlite3.connect(db_path)
    try:
        assert conn.execute("SELECT COUNT(*) FROM problems").fetchone()[0] == 97
    finally:
        conn.close()


def test_preview_connect_postgres_refuses_production_url(monkeypatch, tmp_path):
    db_path = tmp_path / "refuse.db"
    _preview_env(monkeypatch, db_path)
    _forbid_postgres(monkeypatch)
    try:
        connect_postgres(BOGUS_POSTGRES)
        raise AssertionError("connect_postgres should refuse production URLs in preview")
    except RuntimeError as exc:
        assert "production database not used" in str(exc)


def test_preview_database_url_escape_hatch(monkeypatch, tmp_path):
    db_path = tmp_path / "unused.db"
    preview_url = "postgresql://preview-only/hpl"
    _preview_env(monkeypatch, db_path, PREVIEW_DATABASE_URL=preview_url)
    assert resolve_database_target() == preview_url


def test_production_selects_postgres_path(monkeypatch):
    monkeypatch.delenv("VERCEL", raising=False)
    monkeypatch.setenv("VERCEL_ENV", "production")
    monkeypatch.setenv("DATABASE_URL", "postgres://prod-host/hpl")
    monkeypatch.setenv("POSTGRES_URL", "postgres://fallback-host/hpl")
    monkeypatch.setenv("PREVIEW_DATABASE_URL", "postgresql://preview-only/hpl")
    assert resolve_database_target() == "postgresql://prod-host/hpl"

    seen = {}

    def fake_init(url, seed_samples, seed_demo_users):
        seen["url"] = url
        seen["seed_samples"] = seed_samples
        return "no changes"

    monkeypatch.setattr("app.db._init_postgres", fake_init)

    class ProdConfig(Config):
        PRODUCTION = True
        SECRET_KEY = "prod-secret"
        DATABASE = "postgresql://prod-host/hpl"
        DATABASE_URL = "postgresql://prod-host/hpl"
        SEED_SAMPLE_DATA = True
        SEED_DEMO_USERS = False

    app = create_app(ProdConfig, DATABASE="postgresql://prod-host/hpl")
    assert app.config["DATABASE"] == "postgresql://prod-host/hpl"
    assert seen["url"] == "postgresql://prod-host/hpl"


def test_vercel_env_is_normalized_for_preview_isolation(monkeypatch, tmp_path):
    db_path = tmp_path / "normalized.db"
    _preview_env(monkeypatch, db_path, VERCEL_ENV=" Preview ")
    assert resolve_database_target() == str(db_path)


def test_development_env_never_uses_production_postgres(monkeypatch, tmp_path):
    db_path = tmp_path / "development.db"
    _preview_env(monkeypatch, db_path, VERCEL_ENV="development")
    _forbid_postgres(monkeypatch)
    assert resolve_database_target() == str(db_path)

    class PreviewConfig(Config):
        PRODUCTION = True
        SECRET_KEY = "preview-test-secret"
        SEED_SAMPLE_DATA = True
        SEED_DEMO_USERS = False
        CSRF_ENABLED = True
        RATELIMIT_ENABLED = False
        SESSION_COOKIE_SECURE = False

    app = create_app(PreviewConfig)
    assert app.config["DATABASE"] == str(db_path)
    assert app.config["DATABASE_URL"] in (None, "")
    health = app.test_client().get("/health")
    assert health.status_code == 200
    assert health.get_json() == {"status": "ok", "database": "ok"}


def test_preview_database_url_matching_database_url_is_refused(monkeypatch, tmp_path, caplog):
    db_path = tmp_path / "refused-prod.db"
    _preview_env(monkeypatch, db_path, PREVIEW_DATABASE_URL=BOGUS_POSTGRES)
    with caplog.at_level("WARNING"):
        assert resolve_database_target() == str(db_path)
    assert "matches a production database URL" in caplog.text
    assert "preview:secret@" not in caplog.text


def test_preview_database_url_matching_postgres_var_is_refused(monkeypatch, tmp_path, caplog):
    db_path = tmp_path / "refused-postgres-var.db"
    other = "postgres://pooled-host/hpl"
    _preview_env(
        monkeypatch,
        db_path,
        POSTGRES_URL_NON_POOLING=other,
        PREVIEW_DATABASE_URL="postgresql://pooled-host/hpl",
    )
    with caplog.at_level("WARNING"):
        assert resolve_database_target() == str(db_path)
    assert "matches a production database URL" in caplog.text


def test_malformed_preview_database_url_does_not_create_cwd_file(monkeypatch, tmp_path, caplog):
    db_path = tmp_path / "malformed.db"
    workdir = tmp_path / "cwd"
    workdir.mkdir()
    _preview_env(monkeypatch, db_path, PREVIEW_DATABASE_URL="not-a-url")
    _forbid_postgres(monkeypatch)
    monkeypatch.chdir(workdir)

    with caplog.at_level("WARNING"):
        assert resolve_database_target() == str(db_path)
    assert "not a postgres://" in caplog.text

    class PreviewConfig(Config):
        PRODUCTION = True
        SECRET_KEY = "preview-test-secret"
        SEED_SAMPLE_DATA = True
        SEED_DEMO_USERS = False
        CSRF_ENABLED = True
        RATELIMIT_ENABLED = False
        SESSION_COOKIE_SECURE = False

    app = create_app(PreviewConfig)
    assert app.config["DATABASE"] == str(db_path)
    assert not (workdir / "not-a-url").exists()
    assert list(workdir.iterdir()) == []
    health = app.test_client().get("/health")
    assert health.status_code == 200


def test_preview_sqlite_url_is_accepted(monkeypatch, tmp_path):
    db_path = tmp_path / "unused.db"
    sqlite_target = tmp_path / "preview-escape.db"
    _preview_env(
        monkeypatch,
        db_path,
        PREVIEW_DATABASE_URL=f"sqlite:///{sqlite_target}",
    )
    assert resolve_database_target() == str(sqlite_target)


def test_local_database_url_still_used_when_vercel_unset(monkeypatch):
    monkeypatch.delenv("VERCEL", raising=False)
    monkeypatch.delenv("VERCEL_ENV", raising=False)
    monkeypatch.setenv("DATABASE_URL", "postgres://local-host/hpl")
    monkeypatch.delenv("POSTGRES_URL", raising=False)
    monkeypatch.delenv("PREVIEW_DATABASE_URL", raising=False)
    assert resolve_database_target() == "postgresql://local-host/hpl"


def test_local_dev_database_selection_unchanged(monkeypatch, tmp_path):
    monkeypatch.delenv("VERCEL", raising=False)
    monkeypatch.delenv("VERCEL_ENV", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("POSTGRES_URL", raising=False)
    monkeypatch.delenv("PREVIEW_DATABASE_URL", raising=False)
    target = tmp_path / "local.db"
    monkeypatch.setenv("DATABASE_PATH", str(target))
    assert resolve_database_target() == str(target)
    assert default_sqlite_path() == str(target)

    app = create_app(Config, DATABASE=str(target), SECRET_KEY="local-secret", SEED_SAMPLE_DATA=True)
    assert app.config["DATABASE"] == str(target)
    home = app.test_client().get("/")
    assert home.status_code == 200
    assert "Preview build: test data" not in home.get_data(as_text=True)
    conn = sqlite3.connect(target)
    try:
        assert conn.execute("SELECT COUNT(*) FROM problems").fetchone()[0] == 97
    finally:
        conn.close()
