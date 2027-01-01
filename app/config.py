"""Application configuration.

Values are read from environment variables so the same code runs in
development, tests, and production.

Production mode is on when ``HPL_ENV=production`` (or ``FLASK_ENV=production``)
or on Vercel (``VERCEL=1`` or ``VERCEL_ENV=production``). In production the app
refuses to start without ``SECRET_KEY`` and marks session cookies ``Secure``.

PostgreSQL is used when ``DATABASE_URL`` or ``POSTGRES_URL`` is set. Otherwise
the app stores data in a local SQLite file (``DATABASE_PATH``).

Vercel preview and development deployments (``VERCEL_ENV`` of ``preview`` or
``development``, after strip and lower) never use those production URLs. They
open ephemeral SQLite at ``/tmp/hpl-preview.db``, or ``PREVIEW_DATABASE_URL``
when that dedicated URL is a distinct ``postgres://`` / ``postgresql://`` or
absolute ``sqlite:///`` target.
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
DEFAULT_SITE_URL = "https://human-progress-lab.com"
LEGACY_PRODUCTION_HOST = "human-progress-lab.vercel.app"

log = logging.getLogger("hpl.config")


def site_url_from_env() -> str:
    """Public origin for canonical URLs and the legacy-host redirect target.

    ``SITE_URL`` wins when it is set. ``PUBLIC_BASE_URL`` remains a fallback
    alias. An explicit empty value means "use the request host". When neither
    variable is set, the custom domain is the default.
    """
    if "SITE_URL" in os.environ:
        return (os.environ.get("SITE_URL") or "").strip()
    public = os.environ.get("PUBLIC_BASE_URL")
    if public is not None and str(public).strip():
        return str(public).strip()
    if public is not None:
        return ""
    return DEFAULT_SITE_URL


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


def vercel_env() -> str:
    """Normalized ``VERCEL_ENV`` (strip + lower). Empty when unset."""
    return (os.environ.get("VERCEL_ENV") or "").strip().lower()


def is_vercel_preview() -> bool:
    """True only for Vercel preview deployments."""
    return vercel_env() == "preview"


def uses_isolated_vercel_database() -> bool:
    """True when this process must not open production Postgres.

    ``preview`` and ``development`` are non-production for database selection.
    Local development with ``VERCEL`` / ``VERCEL_ENV`` unset is unchanged.
    """
    return vercel_env() in ("preview", "development")


def database_url_from_env() -> str | None:
    """Prefer ``DATABASE_URL``, then fall back to ``POSTGRES_URL``.

    Preview isolation does not live here: callers that open a database must go
    through ``resolve_database_target()``.
    """
    return normalize_database_url(os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL"))


def production_database_urls_from_env() -> set[str]:
    """Normalized production URLs that preview must never reuse."""
    found: set[str] = set()
    for key, raw in os.environ.items():
        if key != "DATABASE_URL" and not key.startswith("POSTGRES_"):
            continue
        value = (raw or "").strip()
        if not value:
            continue
        found.add(value)
        normalized = normalize_database_url(value)
        if normalized:
            found.add(normalized)
    return found


def sqlite_path_from_url(url: str | None) -> str | None:
    """Return an absolute SQLite path from a ``sqlite:///`` URL, else None."""
    if not url:
        return None
    value = url.strip()
    if not value.lower().startswith("sqlite:///"):
        return None
    path = value[len("sqlite:///"):]
    if not path.startswith("/"):
        return None
    return path


def _preview_url_matches_production(candidate: str) -> bool:
    production = production_database_urls_from_env()
    if candidate in production:
        return True
    normalized = normalize_database_url(candidate)
    return bool(normalized and normalized in production)


def preview_database_url_from_env() -> str | None:
    """Dedicated preview Postgres URL, or None to use ephemeral SQLite.

    Accepts only ``postgres://`` / ``postgresql://`` values that do not match
    ``DATABASE_URL`` or any ``POSTGRES_*`` URL. Never falls back to production
    URLs. SQLite preview URLs are resolved separately.
    """
    if not uses_isolated_vercel_database():
        return None
    raw = (os.environ.get("PREVIEW_DATABASE_URL") or "").strip()
    if not raw:
        return None
    if not is_postgres_url(raw):
        return None
    normalized = normalize_database_url(raw)
    if not normalized:
        return None
    if _preview_url_matches_production(raw) or _preview_url_matches_production(normalized):
        log.warning(
            "PREVIEW_DATABASE_URL matches a production database URL; "
            "using ephemeral SQLite"
        )
        return None
    return normalized


def preview_sqlite_path_from_env() -> str | None:
    """Absolute SQLite path from ``PREVIEW_DATABASE_URL``, if that form is set."""
    if not uses_isolated_vercel_database():
        return None
    raw = (os.environ.get("PREVIEW_DATABASE_URL") or "").strip()
    if not raw:
        return None
    return sqlite_path_from_url(raw)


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


def _is_plausible_sqlite_path(target: str) -> bool:
    value = target.strip()
    if not value or "://" in value:
        return False
    if os.path.isabs(value):
        return True
    if os.sep in value or (os.altsep and os.altsep in value):
        return True
    return value.endswith(".db")


def resolve_database_target() -> str:
    """Choose the database URL or SQLite path for this process.

    This is the single selection point used at startup. Preview and Vercel
    development deployments never read ``DATABASE_URL``, ``POSTGRES_URL``, or
    any other production Postgres env var. They use ``PREVIEW_DATABASE_URL``
    when it is a distinct, well-formed URL, otherwise ephemeral SQLite under
    ``/tmp``. Production and local selection are unchanged.
    """
    if uses_isolated_vercel_database():
        preview_url = preview_database_url_from_env()
        if preview_url:
            return preview_url
        sqlite_path = preview_sqlite_path_from_env()
        if sqlite_path:
            return sqlite_path
        raw = (os.environ.get("PREVIEW_DATABASE_URL") or "").strip()
        if raw and not is_postgres_url(raw):
            log.warning(
                "PREVIEW_DATABASE_URL is not a postgres://, postgresql://, or "
                "absolute sqlite:/// URL; using ephemeral SQLite"
            )
        return PREVIEW_SQLITE_PATH
    return database_url_from_env() or default_sqlite_path()


def guard_preview_database_target(target: str | None) -> str:
    """Keep preview and Vercel development processes off the production database.

    SQLite paths stay as given so tests can still point at a temp file.
    A Postgres URL is allowed only when it matches a valid
    ``PREVIEW_DATABASE_URL``. Any other Postgres URL, malformed value, or
    production URL is replaced with the preview target from
    ``resolve_database_target()``.
    """
    if not uses_isolated_vercel_database():
        return target if target is not None else resolve_database_target()
    allowed = resolve_database_target()
    if not target:
        return allowed
    sqlite_from_url = sqlite_path_from_url(target)
    if sqlite_from_url:
        return sqlite_from_url
    if not is_postgres_url(target):
        if _is_plausible_sqlite_path(target):
            return target
        return allowed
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
    # Preview and Vercel development never store the production URL on the config object.
    DATABASE_URL = None if uses_isolated_vercel_database() else database_url_from_env()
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
    # Bearer token for the machine review API. Empty disables the API.
    REVIEW_API_TOKEN = (os.environ.get("REVIEW_API_TOKEN") or "").strip()
    # Optional ping when a community item is created pending review. Empty disables it.
    REVIEW_WEBHOOK_URL = (os.environ.get("REVIEW_WEBHOOK_URL") or "").strip()
    REVIEW_WEBHOOK_SECRET = (os.environ.get("REVIEW_WEBHOOK_SECRET") or "").strip()

    # Public origin used for canonical, Open Graph, sitemap, robots, share,
    # and citation URLs. SITE_URL defaults to https://human-progress-lab.com.
    # Empty: use the request's own root. PUBLIC_BASE_URL is kept as an alias.
    SITE_URL = site_url_from_env()
    PUBLIC_BASE_URL = SITE_URL

    # Optional PostHog product analytics. Empty POSTHOG_KEY disables the SDK,
    # script tags, and CSP changes. POSTHOG_HOST defaults to US cloud ingest.
    POSTHOG_KEY = (os.environ.get("POSTHOG_KEY") or "").strip()
    POSTHOG_HOST = (os.environ.get("POSTHOG_HOST") or "https://us.i.posthog.com").strip()

    # Optional homepage pin. When set to a catalog slug, that problem is the
    # featured dossier instead of the weekly ISO-week rotation.
    FEATURED_PROBLEM_SLUG = (os.environ.get("FEATURED_PROBLEM_SLUG") or "").strip()

    # Social sign-in. Empty credentials hide that provider's button.
    GOOGLE_CLIENT_ID = (os.environ.get("GOOGLE_CLIENT_ID") or "").strip()
    GOOGLE_CLIENT_SECRET = (os.environ.get("GOOGLE_CLIENT_SECRET") or "").strip()
    X_CLIENT_ID = (os.environ.get("X_CLIENT_ID") or "").strip()
    X_CLIENT_SECRET = (os.environ.get("X_CLIENT_SECRET") or "").strip()
    GOOGLE_AUTH_URL = (os.environ.get("GOOGLE_AUTH_URL") or "").strip()
    GOOGLE_TOKEN_URL = (os.environ.get("GOOGLE_TOKEN_URL") or "").strip()
    GOOGLE_JWKS_URL = (os.environ.get("GOOGLE_JWKS_URL") or "").strip()
    X_AUTH_URL = (os.environ.get("X_AUTH_URL") or "").strip()
    X_TOKEN_URL = (os.environ.get("X_TOKEN_URL") or "").strip()
    X_USER_URL = (os.environ.get("X_USER_URL") or "").strip()
    # Local visual QA only. Ignored in production.
    OAUTH_MOCK = (not PRODUCTION) and env_flag("HPL_OAUTH_MOCK", False)
    # Terms stay unpublished until HPL_TERMS_LIVE is set.
    TERMS_LIVE = env_flag("HPL_TERMS_LIVE", False)

    # Open roles pilot. Fetch is server-side only. Tests turn fetching off.
    OPEN_ROLES_ENABLED = env_flag("OPEN_ROLES_ENABLED", True)
    OPEN_ROLES_FETCH = env_flag("OPEN_ROLES_FETCH", True)
    OPEN_ROLES_TIMEOUT = float(os.environ.get("OPEN_ROLES_TIMEOUT") or 3)
    OPEN_ROLES_PAGE_BUDGET = float(os.environ.get("OPEN_ROLES_PAGE_BUDGET") or 2.5)
    OPEN_ROLES_CRON_TIMEOUT = float(os.environ.get("OPEN_ROLES_CRON_TIMEOUT") or 10)
    # Vercel Cron sends Authorization: Bearer $CRON_SECRET. Empty disables the endpoint.
    CRON_SECRET = (os.environ.get("CRON_SECRET") or "").strip()
    # Dated finding JSON files. Tests may point this at a fixture directory.
    FINDINGS_DIR = (os.environ.get("FINDINGS_DIR") or str(BASE_DIR / "data" / "findings")).strip()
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
    REVIEW_API_TOKEN = ""
    REVIEW_WEBHOOK_URL = ""
    REVIEW_WEBHOOK_SECRET = ""
    FEATURED_PROBLEM_SLUG = ""
    FEATURED_PROBLEM_SHORTLIST = FEATURED_PROBLEM_SHORTLIST
    # Tests stay isolated from any POSTHOG_* values in the developer's shell.
    POSTHOG_KEY = ""
    POSTHOG_HOST = "https://us.i.posthog.com"
    OPEN_ROLES_ENABLED = True
    OPEN_ROLES_FETCH = False
    OPEN_ROLES_TIMEOUT = 3
    OPEN_ROLES_PAGE_BUDGET = 2.5
    OPEN_ROLES_CRON_TIMEOUT = 10
    CRON_SECRET = ""
    # Tests stay on the request host unless a case sets SITE_URL / PUBLIC_BASE_URL.
    SITE_URL = ""
    PUBLIC_BASE_URL = ""
    GOOGLE_CLIENT_ID = ""
    GOOGLE_CLIENT_SECRET = ""
    X_CLIENT_ID = ""
    X_CLIENT_SECRET = ""
    GOOGLE_AUTH_URL = ""
    GOOGLE_TOKEN_URL = ""
    GOOGLE_JWKS_URL = ""
    X_AUTH_URL = ""
    X_TOKEN_URL = ""
    X_USER_URL = ""
    OAUTH_MOCK = False
    TERMS_LIVE = False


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
