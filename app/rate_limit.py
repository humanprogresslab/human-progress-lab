"""DB-backed request rate limiting for SQLite and PostgreSQL.

Counters live in ``rate_limits`` so limits hold across Vercel serverless
invocations. Transient database errors fail open with a warning so a limiter
outage cannot take down login or writes.
"""
from __future__ import annotations

import time

from flask import current_app, g, render_template, request

from .db import get_db

# action -> (max requests, window seconds)
LIMITS = {
    "login": (10, 15 * 60),
    "signup": (5, 60 * 60),
    "oauth": (20, 15 * 60),
    "subscribe": (5, 60 * 60),
    "write": (30, 10 * 60),
    "suggest": (5, 60 * 60),
    "suggest_correction": (5, 60 * 60),
    "inquiry": (5, 60 * 60),
    "matters": (20, 10 * 60),
    "open_roles": (5, 60 * 60),
    "finding_signup": (5, 60 * 60),
    "review_api": (60, 10 * 60),
}

# Keep rows a bit longer than the longest window (signup/subscribe: 1 hour).
PRUNE_AFTER_SECONDS = 2 * 60 * 60

UPSERT_SQL = (
    "INSERT INTO rate_limits (bucket_key, window_start, count) VALUES (?, ?, 1) "
    "ON CONFLICT(bucket_key, window_start) DO UPDATE SET count = rate_limits.count + 1"
)


def client_ip() -> str:
    return (request.remote_addr or "unknown")[:128]


def identity_for(action: str) -> str:
    if action == "write":
        user = g.get("user")
        if user is not None:
            return f"user:{user['id']}"
    return f"ip:{client_ip()}"


def window_start(now: int, window_seconds: int) -> int:
    return now - (now % window_seconds)


def retry_after_seconds(now: int, start: int, window_seconds: int) -> int:
    remaining = (start + window_seconds) - now
    return max(1, remaining)


def _too_many(retry_after: int):
    response = render_template(
        "errors/generic.html",
        code=429,
        message="Too many requests. Please wait and try again.",
    )
    return response, 429, {"Retry-After": str(retry_after)}


def enforce_rate_limit(action: str):
    """Return a 429 response tuple when the caller is over the limit, else None.

    Database errors fail open: the request proceeds and a warning is logged.
    """
    if not current_app.config.get("RATELIMIT_ENABLED", True):
        return None
    spec = LIMITS.get(action)
    if spec is None:
        return None
    limit, window_seconds = spec
    now = int(time.time())
    start = window_start(now, window_seconds)
    bucket = f"{action}:{identity_for(action)}"
    db = None
    try:
        db = get_db()
        db.execute(
            "DELETE FROM rate_limits WHERE window_start < ?",
            (now - PRUNE_AFTER_SECONDS,),
        )
        db.execute(UPSERT_SQL, (bucket, start))
        row = db.execute(
            "SELECT count FROM rate_limits WHERE bucket_key = ? AND window_start = ?",
            (bucket, start),
        ).fetchone()
        db.commit()
        count = int(row[0] if row is not None else 0)
        if count > limit:
            return _too_many(retry_after_seconds(now, start, window_seconds))
        return None
    except Exception as exc:
        if db is not None:
            try:
                db.rollback()
            except Exception:
                pass
        current_app.logger.warning("Rate limit check failed open: %s", exc)
        return None
