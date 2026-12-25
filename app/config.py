"""Application configuration.

Values are read from environment variables so the same code runs in
development, tests, and production.

Production mode is on when ``HPL_ENV=production`` (or ``FLASK_ENV=production``),
or automatically on Render (which sets ``RENDER=true``). In production the app
refuses to start without ``SECRET_KEY`` and marks session cookies ``Secure``.
"""
import logging
import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
INSTANCE_DIR = BASE_DIR / "instance"
DEFAULT_DB_PATH = INSTANCE_DIR / "hpl.db"

log = logging.getLogger("hpl.config")


def env_flag(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def is_production() -> bool:
    env = (os.environ.get("HPL_ENV") or os.environ.get("FLASK_ENV") or "").strip().lower()
    if env:
        return env == "production"
    return env_flag("RENDER", False)


def dev_secret_key() -> str:
    """Stable development key stored in instance/.secret_key (git-ignored).

    A per-process random key would log everyone out on restart and break
    sessions across multiple gunicorn workers, so the dev fallback is persisted.
    """
    path = INSTANCE_DIR / ".secret_key"
    try:
        if path.exists():
            key = path.read_text().strip()
            if key:
                return key
        INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
        key = secrets.token_hex(32)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as fh:
            fh.write(key)
        return key
    except OSError:
        log.warning("Could not persist a development SECRET_KEY; using a per-process key.")
        return secrets.token_hex(32)


class Config:
    PRODUCTION = is_production()

    SECRET_KEY = os.environ.get("SECRET_KEY") or None  # resolved in create_app
    # SQLite file. On Render, point this at the persistent disk, e.g. /var/data/hpl.db
    DATABASE = os.environ.get("DATABASE_PATH") or str(DEFAULT_DB_PATH)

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

    # Trust X-Forwarded-* from the platform proxy (Render terminates TLS).
    BEHIND_PROXY = env_flag("HPL_BEHIND_PROXY", PRODUCTION)


class TestConfig(Config):
    TESTING = True
    PRODUCTION = False
    SECRET_KEY = "test-secret"
    SEED_SAMPLE_DATA = False
    SEED_DEMO_USERS = True
    CSRF_ENABLED = False
    SESSION_COOKIE_SECURE = False
    ADMIN_HANDLES = ""
    BEHIND_PROXY = False
    LOG_FORMAT = "text"
