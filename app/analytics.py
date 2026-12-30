"""Optional PostHog product analytics.

Nothing loads unless ``POSTHOG_KEY`` is set. The browser SDK is a pinned
self-hosted build; templates only emit data attributes. Users are identified
with a hashed internal id after login, never by email or name.
"""
from __future__ import annotations

import hashlib
import hmac
import re
from urllib.parse import urlsplit, urlunsplit

from flask import current_app, g, session

DEFAULT_POSTHOG_HOST = "https://us.i.posthog.com"
POSTHOG_SDK_VERSION = "1.467.17"
POSTHOG_SDK_STATIC = f"vendor/posthog-js-{POSTHOG_SDK_VERSION}/array.no-external.js"
POSTHOG_SDK_INTEGRITY = "sha384-jI9aFbgvEhlPzJZpd3IZDWqjf6ruyfavFKtdbtLFwjtDxy4JP7wT7KULgztzRwEp"
SIGNUP_COMPLETED_SESSION_KEY = "analytics_signup_completed"

_HOST_RE = re.compile(r"^(?=.{1,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")
_CLOUD_API_HOST_RE = re.compile(r"^(us|eu)\.i\.posthog\.com$")
_KEY_RE = re.compile(r"^[A-Za-z0-9._-]{8,200}$")


def normalize_posthog_key(raw) -> str:
    """Return a usable project token, or '' when analytics should stay off."""
    if raw is None:
        return ""
    value = str(raw).strip()
    if not value or not _KEY_RE.match(value):
        return ""
    return value


def normalize_posthog_host(raw) -> str:
    """Return a clean https origin, or the US cloud default if invalid."""
    if raw is None:
        return DEFAULT_POSTHOG_HOST
    value = str(raw).strip()
    if not value or any(ch.isspace() or ord(ch) < 32 or ord(ch) == 127 for ch in value):
        return DEFAULT_POSTHOG_HOST
    if any(ch in value for ch in "<>\\\"'`"):
        return DEFAULT_POSTHOG_HOST
    try:
        parts = urlsplit(value)
        port = parts.port
    except ValueError:
        return DEFAULT_POSTHOG_HOST
    if parts.scheme.lower() != "https":
        return DEFAULT_POSTHOG_HOST
    if parts.username is not None or parts.password is not None:
        return DEFAULT_POSTHOG_HOST
    host = (parts.hostname or "").lower().rstrip(".")
    if not _HOST_RE.match(host):
        return DEFAULT_POSTHOG_HOST
    netloc = host if port in (None, 443) else f"{host}:{port}"
    return urlunsplit(("https", netloc, "", "", ""))


def posthog_assets_origin(api_origin: str) -> str:
    """Map a PostHog API origin to its assets origin when the host is PostHog Cloud."""
    parts = urlsplit(api_origin)
    host = (parts.hostname or "").lower()
    match = _CLOUD_API_HOST_RE.match(host)
    if match:
        return f"https://{match.group(1)}-assets.i.posthog.com"
    if host.endswith("-assets.i.posthog.com"):
        return f"https://{host}"
    return api_origin


def posthog_settings(config=None) -> dict:
    """Resolved analytics settings for templates, CSP, and tests."""
    config = config if config is not None else current_app.config
    key = normalize_posthog_key(config.get("POSTHOG_KEY"))
    host = normalize_posthog_host(config.get("POSTHOG_HOST") or DEFAULT_POSTHOG_HOST)
    assets = posthog_assets_origin(host)
    return {
        "enabled": bool(key),
        "key": key,
        "host": host,
        "assets_host": assets,
        "sdk_static": POSTHOG_SDK_STATIC,
        "sdk_integrity": POSTHOG_SDK_INTEGRITY,
        "sdk_version": POSTHOG_SDK_VERSION,
        "distinct_id": "",
    }


def hashed_user_id(user_id) -> str:
    """HMAC of the internal user id. Never hashes or returns email or name."""
    secret = current_app.config.get("SECRET_KEY") or ""
    if isinstance(secret, str):
        secret = secret.encode("utf-8")
    message = f"hpl-analytics:{user_id}".encode("utf-8")
    return hmac.new(secret, message, hashlib.sha256).hexdigest()


def mark_signup_completed() -> None:
    session[SIGNUP_COMPLETED_SESSION_KEY] = True


def consume_signup_completed() -> bool:
    """One-time flag: True only on the first HTML render after a successful signup."""
    return bool(session.pop(SIGNUP_COMPLETED_SESSION_KEY, False))


def posthog_connect_sources(settings: dict) -> list[str]:
    sources = ["'self'"]
    for origin in (settings.get("host"), settings.get("assets_host")):
        if origin and origin not in sources:
            sources.append(origin)
    return sources


def init_app(app) -> None:
    @app.context_processor
    def inject_analytics():
        settings = posthog_settings(app.config)
        user = g.get("user")
        if settings["enabled"] and user is not None:
            settings["distinct_id"] = hashed_user_id(user["id"])
        return {
            "posthog": settings,
            "analytics_signup_completed": consume_signup_completed(),
        }
