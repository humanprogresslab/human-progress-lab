"""Application configuration.

Values are read from environment variables so the same code runs in
development, tests, and production.

Production mode is on when ``HPL_ENV=production`` (or ``FLASK_ENV=production``)
or on Vercel (``VERCEL=1`` or ``VERCEL_ENV=production``). In production the app
refuses to start without ``SECRET_KEY`` and marks session cookies ``Secure``.

PostgreSQL is used when ``DATABASE_URL`` or ``POSTGRES_URL`` is set. Otherwise
the app stores data in a local SQLite file (``DATABASE_PATH``).

Vercel preview deployments (``VERCEL_ENV=preview``) never use those production
URLs. They open ephemeral SQLite at ``/tmp/hpl-preview.db``, or
``PREVIEW_DATABASE_URL`` when that dedicated preview URL is set.
"""
from __future__ import annotations

import logging
import os
import re
import secrets
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

BASE_DIR = Path(__file__).resolve().parent.parent
INSTANCE_DIR = BASE_DIR / "instance"
DEFAULT_DB_PATH = INSTANCE_DIR / "hpl.db"
TMP_SECRET_KEY_PATH = Path("/tmp/.hpl_secret_key")
TMP_DB_PATH = Path("/tmp/hpl.db")
PREVIEW_SQLITE_PATH = "/tmp/hpl-preview.db"
PREVIEW_SQLITE_LOG = "preview: using ephemeral SQLite, production database not used"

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
    if env_flag("VERCEL", False):
        return True
    if (os.environ.get("VERCEL_ENV") or "").strip().lower() == "production":
        return True
    if env:
        return False
    return False


def normalize_database_url(url: str | None) -> str | None:
    """Return a psycopg-ready URL, or None if ``url`` is empty.

    Hosted providers (Neon, Vercel Postgres) still emit the legacy
    ``postgres://`` scheme. psycopg expects ``postgresql://``.
    """
    if url is None:
        return None
    value = url.strip()
    if not value:
        return None
    if value.startswith("postgres://"):
        value = "postgresql://" + value[len("postgres://"):]
    return value


# Homepage featured rotation is limited to these plain-language catalog slugs.
# Antimicrobial resistance leads: short title, Critical priority, and a real
# lab photograph. Lead drinking-water pipes is second. Remaining entries are
# titles a first-time visitor can understand without specialist vocabulary.
FEATURED_PROBLEM_SHORTLIST = (
    "antimicrobial-resistance",
    "replacing-lead-drinking-water-pipes-faster-with-predictive-mapping-and-lower-cost-removal",
    "pandemic-early-detection-and-rapid-response",
    "eliminating-malaria-with-next-generation-vaccines-and-vector-control",
    "foundational-learning-in-low-income-countries",
    "safe-drinking-water-and-sanitation-access",
    "long-duration-energy-storage",
    "screening-young-children-early-for-dyslexia-and-reading-difficulties-at-scale",
)


def is_vercel_preview() -> bool:
    """True only for Vercel preview deployments."""
    return os.environ.get("VERCEL_ENV") == "preview"


def database_url_from_env() -> str | None:
    """Prefer ``DATABASE_URL``, then fall back to ``POSTGRES_URL``.

    Preview isolation does not live here: callers that open a database must go
    through ``resolve_database_target()``.
    """
    return normalize_database_url(os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL"))


def preview_database_url_from_env() -> str | None:
    """Dedicated preview database URL. Never falls back to production URLs."""
    if not is_vercel_preview():
        return None
    return normalize_database_url(os.environ.get("PREVIEW_DATABASE_URL"))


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
    """Choose the database URL or SQLite path for this process.

    This is the single selection point used at startup. Preview deployments
    never read ``DATABASE_URL``, ``POSTGRES_URL``, or any other production
    Postgres env var. They use ``PREVIEW_DATABASE_URL`` when it is set,
    otherwise ephemeral SQLite under ``/tmp``.
    """
    if is_vercel_preview():
        preview_url = preview_database_url_from_env()
        if preview_url:
            return preview_url
        return PREVIEW_SQLITE_PATH
    return database_url_from_env() or default_sqlite_path()


def guard_preview_database_target(target: str | None) -> str:
    """Keep preview processes off the production database.

    SQLite paths stay as given so tests can still point at a temp file.
    A Postgres URL is allowed in preview only when it matches
    ``PREVIEW_DATABASE_URL``. Any other Postgres URL is replaced with the
    preview target from ``resolve_database_target()``.
    """
    if not is_vercel_preview():
        return target if target is not None else resolve_database_target()
    allowed = resolve_database_target()
    if not target:
        return allowed
    if not is_postgres_url(target):
        return target
    preview_url = preview_database_url_from_env()
    normalized = normalize_database_url(target)
    if preview_url and normalized == preview_url:
        return preview_url
    return allowed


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
    # Preview never stores the production URL on the config object.
    DATABASE_URL = None if is_vercel_preview() else database_url_from_env()
    # SQLite file used when no Postgres URL is set (local development).
    DATABASE_PATH = default_sqlite_path()
    # Active target from resolve_database_target(): preview SQLite, optional
    # PREVIEW_DATABASE_URL, production Postgres, or local SQLite.
    DATABASE = resolve_database_target()

    SEED_SAMPLE_DATA = env_flag("HPL_SEED_SAMPLE_DATA", True)
    # Demo accounts share a published password, so they are never seeded in production
    # unless explicitly requested.
    SEED_DEMO_USERS = env_flag("HPL_SEED_DEMO_USERS", not PRODUCTION)

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = PRODUCTION
    SESSION_COOKIE_NAME = "hpl_session"

    # CSRF can be disabled locally with HPL_CSRF=0. Production always keeps it on.
    CSRF_ENABLED = True if PRODUCTION else env_flag("HPL_CSRF", True)
    RATELIMIT_ENABLED = env_flag("RATELIMIT_ENABLED", True)
    MAX_CONTENT_LENGTH = 1 * 1024 * 1024  # 1 MB form limit

    # Catalog curation (create/edit problems, research notes) requires a signed-in
    # user whose handle is listed in HPL_ADMIN_HANDLES (comma-separated).
    # Empty in development: any signed-in user may curate. Empty in production:
    # nobody may curate until handles are configured.
    ADMIN_HANDLES = os.environ.get("HPL_ADMIN_HANDLES", "")

    LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()
    LOG_FORMAT = os.environ.get("LOG_FORMAT", "json" if PRODUCTION else "text").lower()

    # Trust X-Forwarded-* from the platform proxy (Vercel terminates TLS).
    BEHIND_PROXY = env_flag("HPL_BEHIND_PROXY", PRODUCTION)

    # Newsletter footer. SUBSTACK_MODE: local (stores emails in
    # email_subscribers) | link (button to <SUBSTACK_URL>/subscribe) | embed
    # (Substack iframe <SUBSTACK_URL>/embed). Defaults to the live Human Progress
    # Lab Substack embed. Override either variable to switch modes. link/embed
    # need a valid https SUBSTACK_URL, otherwise the local form is shown.
    SUBSTACK_URL = os.environ.get("SUBSTACK_URL", "https://humanprogresslab.substack.com")
    SUBSTACK_MODE = os.environ.get("SUBSTACK_MODE", "embed")

    # Optional gate for GET /api/metrics. Empty means the aggregate counts are public.
    METRICS_TOKEN = (os.environ.get("METRICS_TOKEN") or "").strip()

    # Public origin used for canonical, Open Graph, sitemap and robots URLs,
    # e.g. https://human-progress-lab.vercel.app. Empty: use the request's own root.
    PUBLIC_BASE_URL = (os.environ.get("PUBLIC_BASE_URL") or "").strip()

    # Optional PostHog product analytics. Empty POSTHOG_KEY disables the SDK,
    # script tags, and CSP changes. POSTHOG_HOST defaults to US cloud ingest.
    POSTHOG_KEY = (os.environ.get("POSTHOG_KEY") or "").strip()
    POSTHOG_HOST = (os.environ.get("POSTHOG_HOST") or "https://us.i.posthog.com").strip()

    # Optional homepage pin. When set to a catalog slug, that problem is the
    # featured dossier instead of the weekly ISO-week rotation.
    FEATURED_PROBLEM_SLUG = (os.environ.get("FEATURED_PROBLEM_SLUG") or "").strip()
    # Plain-language homepage shortlist. Weekly rotation stays inside this list
    # so jargon-heavy catalog titles never lead the homepage. Missing slugs are
    # skipped at request time. FEATURED_PROBLEM_SLUG still overrides.
    FEATURED_PROBLEM_SHORTLIST = FEATURED_PROBLEM_SHORTLIST

class TestConfig(Config):
    TESTING = True
    PRODUCTION = False
    SERVERLESS = False
    SECRET_KEY = "test-secret"
    SEED_SAMPLE_DATA = False
    SEED_DEMO_USERS = True
    CSRF_ENABLED = False
    RATELIMIT_ENABLED = False
    SESSION_COOKIE_SECURE = False
    ADMIN_HANDLES = ""
    BEHIND_PROXY = False
    LOG_FORMAT = "text"
    # Tests are isolated from any SUBSTACK_* values in the developer's shell.
    SUBSTACK_URL = ""
    SUBSTACK_MODE = "local"
    METRICS_TOKEN = ""
    FEATURED_PROBLEM_SLUG = ""
    FEATURED_PROBLEM_SHORTLIST = FEATURED_PROBLEM_SHORTLIST
    # Tests stay isolated from any POSTHOG_* values in the developer's shell.
    POSTHOG_KEY = ""
    POSTHOG_HOST = "https://us.i.posthog.com"


# ---------------------------------------------------------------------------
# Newsletter / Substack
# ---------------------------------------------------------------------------
SUBSTACK_MODES = ("local", "link", "embed")
_HOST_RE = re.compile(r"^(?=.{1,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")


def normalize_substack_url(raw):
    """Return a clean https publication base URL (no trailing slash), or '' if invalid.

    Accepts the publication root (https://name.substack.com or a custom domain)
    and tolerates a pasted /subscribe or /embed suffix. Only https:// URLs with a
    real hostname are accepted; anything else (http://, javascript:, credentials,
    odd characters) is ignored so the site safely falls back to the local form.
    """
    if raw is None:
        return ""
    value = str(raw).strip()
    if not value or any(ch.isspace() or ord(ch) < 32 or ord(ch) == 127 for ch in value):
        return ""
    if any(ch in value for ch in "<>\\\"'`"):
        return ""
    try:
        parts = urlsplit(value)
        port = parts.port
    except ValueError:
        return ""
    if parts.scheme.lower() != "https":
        return ""
    if parts.username is not None or parts.password is not None:
        return ""
    host = (parts.hostname or "").lower().rstrip(".")
    if not _HOST_RE.match(host):
        return ""
    path = parts.path or ""
    while path.endswith("/"):
        path = path[:-1]
    for suffix in ("/subscribe", "/embed"):
        if path.lower().endswith(suffix):
            path = path[: -len(suffix)].rstrip("/")
            break
    if ".." in path.split("/") or "//" in path:
        return ""
    netloc = host if port in (None, 443) else f"{host}:{port}"
    return urlunsplit(("https", netloc, path, "", ""))


def normalize_substack_mode(raw):
    """Return local, link or embed; unknown or empty values mean local."""
    mode = (str(raw).strip().lower() if raw is not None else "") or "local"
    return mode if mode in SUBSTACK_MODES else "local"


def newsletter_settings(url, mode):
    """Resolve the footer newsletter into a template-friendly dict.

    mode is the effective mode: link/embed only when a valid SUBSTACK_URL is
    configured and the requested mode asks for it.
    """
    clean_url = normalize_substack_url(url)
    requested = normalize_substack_mode(mode)
    effective = requested if (clean_url and requested in ("link", "embed")) else "local"
    origin = ""
    if clean_url:
        parts = urlsplit(clean_url)
        origin = f"https://{parts.netloc}"
    return {
        "mode": effective,
        "requested_mode": requested,
        "url": clean_url,
        "origin": origin,
        "subscribe_url": f"{clean_url}/subscribe" if clean_url else "",
        "embed_url": f"{clean_url}/embed" if clean_url else "",
        "uses_substack": effective != "local",
    }
