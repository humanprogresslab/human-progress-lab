"""Redirect the legacy production host to the custom domain.

Requests whose Host is exactly ``human-progress-lab.vercel.app`` receive a
308 to ``SITE_URL`` (default ``https://human-progress-lab.com``), keeping the
path and query string. Preview hosts, localhost, the custom domain, cron
paths, and ``/health`` are left alone.

The redirect lives in the Flask app so pytest can cover host matching, the
308 status, cron exemption, and preview hosts. ``vercel.json`` stays limited
to the daily cron schedule.
"""
from __future__ import annotations

from flask import current_app, redirect, request

from .config import DEFAULT_SITE_URL, LEGACY_PRODUCTION_HOST
from .seo import normalize_base_url

HEALTH_PATHS = frozenset({"/health"})
CRON_PREFIX = "/internal/cron"


def request_hostname() -> str:
    """Return the request host without a port, lowercased."""
    host = (request.host or "").strip().lower()
    if not host:
        return ""
    if host.startswith("["):
        end = host.find("]")
        return host[1:end] if end != -1 else host
    return host.split(":")[0].rstrip(".")


def canonical_origin() -> str:
    """Absolute origin used as the 308 Location base."""
    for key in ("SITE_URL", "PUBLIC_BASE_URL"):
        configured = normalize_base_url(current_app.config.get(key))
        if configured:
            return configured
    return DEFAULT_SITE_URL


def is_legacy_production_host(hostname: str | None = None) -> bool:
    return (hostname if hostname is not None else request_hostname()) == LEGACY_PRODUCTION_HOST


def is_redirect_exempt(path: str | None = None) -> bool:
    value = path if path is not None else (request.path or "")
    if value in HEALTH_PATHS:
        return True
    return value == CRON_PREFIX or value.startswith(CRON_PREFIX + "/")


def legacy_host_redirect():
    """Return a 308 response for the legacy production host, or ``None``."""
    if not is_legacy_production_host():
        return None
    if is_redirect_exempt():
        return None
    origin = canonical_origin().rstrip("/")
    origin_host = origin.split("://", 1)[-1].split("/")[0].split(":")[0].lower()
    if origin_host == LEGACY_PRODUCTION_HOST:
        return None
    path = request.path or "/"
    query = request.query_string.decode("latin-1") if request.query_string else ""
    location = origin + path + (("?" + query) if query else "")
    return redirect(location, code=308)


def init_app(app) -> None:
    app.before_request(legacy_host_redirect)
