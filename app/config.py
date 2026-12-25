"""Application configuration.

Values are read from environment variables so the same code runs in
development, tests, and production.

Production mode is on when ``HPL_ENV=production`` (or ``FLASK_ENV=production``),
on Render (``RENDER=true``), or on Vercel (``VERCEL=1`` or
``VERCEL_ENV=production``). In production the app refuses to start without
``SECRET_KEY`` and marks session cookies ``Secure``.

PostgreSQL is used when ``DATABASE_URL`` or ``POSTGRES_URL`` is set. Otherwise
the app stores data in a local SQLite file (``DATABASE_PATH``).
"""
from __future__ import annotations

import logging
import os
import secrets
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

BASE_DIR = Path(__file__).resolve().parent.parent
INSTANCE_DIR = BASE_DIR / "instance"
DEFAULT_DB_PATH = INSTANCE_DIR / "hpl.db"
TMP_SECRET_KEY_PATH = Path("/tmp/.hpl_secret_key")
TMP_DB_PATH = Path("/tmp/hpl.db")

log = logging.getLogger("hpl.config")


def env_flag(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def is_vercel() -> bool:
    if env_flag("VERCEL", False):
        return True
    return (os.environ.get("VERCEL_ENV") or "").strip() != ""


def is_serverless() -> bool:
    """True on Vercel and other read-only-filesystem function hosts."""
    if is_vercel():
        return True
    return bool(os.environ.get("AWS_LAMBDA_FUNCTION_NAME") or os.environ.get("FUNCTION_TARGET"))


def is_production() -> bool:
    env = (os.environ.get("HPL_ENV") or os.environ.get("FLASK_ENV") or "").strip().lower()
    if env == "production":
        return True
    if env_flag("RENDER", False):
        return True
    if env_flag("VERCEL", False):
        return True
    if (os.environ.get("VERCEL_ENV") or "").strip().lower() == "production":
        return True
    if env:
        return False
    return False


def normalize_database_url(url: str | None) -> str | None:
    """Return a psycopg-ready URL, or None if ``url`` is empty.

    Hosted providers (Heroku, Render, Vercel Postgres, Neon) still emit the
    legacy ``postgres://`` scheme. SQLAlchemy and psycopg expect
    ``postgresql://``.
    """
    if url is None:
        return None
    value = url.strip()
    if not value:
        return None
    if value.startswith("postgres://"):
        value = "postgresql://" + value[len("postgres://"):]
    return value


def database_url_from_env() -> str | None:
    """Prefer ``DATABASE_URL``, then fall back to ``POSTGRES_URL``."""
    return normalize_database_url(os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL"))


def is_postgres_url(value: str | None) -> bool:
    if not value:
        return False
    lowered = value.strip().lower()
    return lowered.startswith("postgresql://") or lowered.startswith("postgres://")


def redact_database_url(value: str | None) -> str:
    """Hide the password in a database URL before writing it to logs."""
    if not value:
        return ""
    if not is_postgres_url(value):
        return value
    parts = urlsplit(value)
    if parts.password is None:
        return value
    host = parts.hostname or ""
    if parts.port:
        host = f"{host}:{parts.port}"
    user = parts.username or ""
    netloc = f"{user}:***@{host}" if user else host
    return urlunsplit((parts.scheme, netloc, parts.path, parts.query, parts.fragment))


def default_sqlite_path() -> str:
    configured = os.environ.get("DATABASE_PATH")
    if configured:
        return configured
    if is_serverless():
        return str(TMP_DB_PATH)
    return str(DEFAULT_DB_PATH)


def resolve_database_target() -> str:
    return database_url_from_env() or default_sqlite_path()


def _read_or_create_secret(path: Path) -> str | None:
    try:
        if path.exists():
            key = path.read_text().strip()
            if key:
                return key
        path.parent.mkdir(parents=True, exist_ok=True)
        key = secrets.token_hex(32)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as fh:
            fh.write(key)
        return key
    except OSError:
        return None


def dev_secret_key() -> str:
    """Stable development key stored in instance/.secret_key (git-ignored).

    A per-process random key would log everyone out on restart and break
    sessions across multiple gunicorn workers, so the dev fallback is persisted.
    On serverless hosts the project filesystem is read-only, so the fallback
    lives in ``/tmp/.hpl_secret_key``. If even that cannot be written, a
    per-process ephemeral key is used.
    """
    candidates = []
    if is_serverless():
        candidates.append(TMP_SECRET_KEY_PATH)
    else:
        candidates.append(INSTANCE_DIR / ".secret_key")
        candidates.append(TMP_SECRET_KEY_PATH)
    for path in candidates:
        key = _read_or_create_secret(path)
        if key:
            return key
    log.warning("Could not persist a development SECRET_KEY; using a per-process key.")
    return secrets.token_hex(32)


class Config:
    PRODUCTION = is_production()
    SERVERLESS = is_serverless()

    SECRET_KEY = os.environ.get("SECRET_KEY") or None  # resolved in create_app
    DATABASE_URL = database_url_from_env()
    # SQLite file. On Render, point this at the persistent disk, e.g. /var/data/hpl.db
    DATABASE_PATH = default_sqlite_path()
    # Active target: Postgres URL when DATABASE_URL/POSTGRES_URL is set, else SQLite path.
    DATABASE = DATABASE_URL or DATABASE_PATH

    SEED_SAMPLE_DATA = env_flag("HPL_SEED_SAMPLE_DATA", True)
    # Demo accounts share a published password, so they are never seeded in production
    # unless explicitly requested.
    SEED_DEMO_USERS = env_flag("HPL_SEED_DEMO_USERS", not PRODUCTION)

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = PRODUCTION
    SESSION_COOKIE_NAME = "hpl_session"

    CSRF_ENABLED = env_flag("HPL_CSRF", True)
    MAX_CONTENT_LENGTH = 1 * 1024 * 1024  # 1 MB form limit

    # Catalog curation (create/edit problems, research notes) requires a signed-in
    # user whose handle is listed in HPL_ADMIN_HANDLES (comma-separated).
    # Empty in development: any signed-in user may curate. Empty in production:
    # nobody may curate until handles are configured.
    ADMIN_HANDLES = os.environ.get("HPL_ADMIN_HANDLES", "")

    LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()
    LOG_FORMAT = os.environ.get("LOG_FORMAT", "json" if PRODUCTION else "text").lower()

    # Trust X-Forwarded-* from the platform proxy (Render and Vercel terminate TLS).
    BEHIND_PROXY = env_flag("HPL_BEHIND_PROXY", PRODUCTION)


class TestConfig(Config):
    TESTING = True
    PRODUCTION = False
    SERVERLESS = False
    SECRET_KEY = "test-secret"
    SEED_SAMPLE_DATA = False
    SEED_DEMO_USERS = True
    CSRF_ENABLED = False
    SESSION_COOKIE_SECURE = False
    ADMIN_HANDLES = ""
    BEHIND_PROXY = False
    LOG_FORMAT = "text"
