"""First-party, privacy-preserving daily active visitor tracking and /api/metrics.

A visitor is recorded only for successful HTML GET page views. The stored key is
a daily HMAC of UTC date, client IP, and User-Agent. Raw IP addresses and
User-Agent strings are never written to the database.
"""
from __future__ import annotations

import hashlib
import hmac
import re
from datetime import datetime, timedelta, timezone

from flask import Blueprint, current_app, g, jsonify, request

from .db import ROLE_TYPES, get_db, utcnow

bp = Blueprint("metrics", __name__)

EXCLUDED_PATHS = {"/health", "/favicon.ico"}
EXCLUDED_PREFIXES = ("/api/", "/static/")
# Main's DAU markers, kept as substrings so crawlers such as Bytespider stay excluded.
BOT_UA_MARKERS = (
    "bot",
    "crawler",
    "spider",
    "headless",
    "curl",
    "python-urllib",
    "python-requests",
    "vercel-screenshot",
    "uptime",
    "monitoring",
)
# Extra crawlers and clients that main counted, plus names QA asked to keep out.
EXTRA_BOT_UA_MARKERS = (
    "slurp",
    "facebookexternalhit",
    "wget",
    "yandex",
    "petalbot",
    "semrush",
    "mj12bot",
    "dotbot",
    "applebot",
    "duckduckbot",
    "ia_archiver",
    "crawl",
)
# Real device names that contain main's "bot" or "spider" substring.
DEVICE_NAME_RE = re.compile(
    r"(?:"
    r"\bcubot[\s_]"
    r"|\brobotpad"
    r"|\bid bot 53\b"
    r"|\bspider 8\b"
    r"|\bspider 10\b"
    r"|\bspider_a10\b"
    r"|\bxbot junior\b"
    r"|\bmibot\b"
    r")",
    re.IGNORECASE,
)

INSERT_SQL = (
    "INSERT INTO daily_active_visitors (day, visitor_hash, user_id, created_at) "
    "VALUES (?, ?, ?, ?) ON CONFLICT (day, visitor_hash) DO NOTHING"
)


def utc_day(when: datetime | None = None) -> str:
    moment = when or datetime.now(timezone.utc)
    return moment.strftime("%Y-%m-%d")


def visitor_hash(secret_key, day: str, client_ip: str, user_agent: str) -> str:
    """Return a non-reversible 32-hex-char daily visitor key."""
    if isinstance(secret_key, bytes):
        key = secret_key
    else:
        key = str(secret_key or "").encode()
    message = f"{day}|{client_ip}|{user_agent}".encode()
    return hmac.new(key, message, hashlib.sha256).hexdigest()[:32]


def is_bot_user_agent(user_agent: str) -> bool:
    value = (user_agent or "").strip()
    if not value:
        return True
    lowered = value.lower()
    if any(marker in lowered for marker in EXTRA_BOT_UA_MARKERS):
        return True
    # Ignore known device names, then apply main's substring check to the rest.
    scrubbed = DEVICE_NAME_RE.sub(" ", value).lower()
    return any(marker in scrubbed for marker in BOT_UA_MARKERS)


def is_bot_or_prefetch(req=None) -> bool:
    """True for missing/bot user agents and prefetch/preview requests."""
    current = req if req is not None else request
    if is_bot_user_agent(current.headers.get("User-Agent") or ""):
        return True
    purpose = " ".join(
        filter(
            None,
            [
                current.headers.get("Purpose"),
                current.headers.get("Sec-Purpose"),
                current.headers.get("X-Moz"),
            ],
        )
    ).lower()
    return "prefetch" in purpose or "preview" in purpose


def _is_bot_user_agent(user_agent: str) -> bool:
    return is_bot_user_agent(user_agent)


def should_record_dau(response) -> bool:
    """True when this response is a successful first-party HTML page view."""
    if request.method != "GET":
        return False
    if response.status_code != 200:
        return False
    if (response.mimetype or "").lower() != "text/html":
        return False
    path = request.path or ""
    if path in EXCLUDED_PATHS:
        return False
    if any(path.startswith(prefix) for prefix in EXCLUDED_PREFIXES):
        return False
    if _is_bot_user_agent(request.headers.get("User-Agent") or ""):
        return False
    return True


def record_daily_active_visitor() -> None:
    """Insert today's visitor hash. Duplicate (day, hash) rows are ignored."""
    day = utc_day()
    digest = visitor_hash(
        current_app.config.get("SECRET_KEY"),
        day,
        request.remote_addr or "",
        request.headers.get("User-Agent") or "",
    )
    user_id = None
    user = getattr(g, "user", None)
    if user is not None:
        user_id = user["id"]
    db = get_db()
    db.execute(INSERT_SQL, (day, digest, user_id, utcnow()))
    db.commit()


def maybe_record_dau(response):
    """Record DAU after a page response. Analytics errors never change the response."""
    try:
        if should_record_dau(response):
            record_daily_active_visitor()
    except Exception as exc:
        try:
            db = g.get("db")
            if db is not None:
                db.rollback()
        except Exception:
            pass
        current_app.logger.warning("DAU recording failed: %s", exc)
    return response


def _count(db, sql: str, params=()) -> int:
    row = db.execute(sql, params).fetchone()
    return int(row[0] if row is not None else 0)


def signup_role_counts(db) -> dict:
    """Aggregate registered-user counts by signup role. Includes zeros; no PII."""
    counts = {role: 0 for role in ROLE_TYPES}
    for row in db.execute(
        "SELECT role_type, COUNT(*) AS c FROM users GROUP BY role_type"
    ).fetchall():
        role = row["role_type"]
        if not role or str(role) not in counts:
            continue
        counts[str(role)] = int(row["c"])
    return counts


def collect_metrics(db) -> dict:
    """Return aggregate integer counts. Contains no visitor-level data."""
    today = datetime.now(timezone.utc).date()
    yesterday = today - timedelta(days=1)
    week_start = today - timedelta(days=6)
    today_s = today.isoformat()
    yesterday_s = yesterday.isoformat()
    week_start_s = week_start.isoformat()

    dau_today = _count(
        db,
        "SELECT COUNT(*) FROM daily_active_visitors WHERE day = ?",
        (today_s,),
    )
    dau_yesterday = _count(
        db,
        "SELECT COUNT(*) FROM daily_active_visitors WHERE day = ?",
        (yesterday_s,),
    )
    last_7 = _count(
        db,
        "SELECT COUNT(*) FROM daily_active_visitors WHERE day >= ? AND day <= ?",
        (week_start_s, today_s),
    )
    return {
        "dau_today": dau_today,
        "dau_yesterday": dau_yesterday,
        "dau_7d_avg": round(last_7 / 7.0, 1),
        "registered_users": _count(db, "SELECT COUNT(*) FROM users"),
        "signup_roles": signup_role_counts(db),
        "total_threads": _count(db, "SELECT COUNT(*) FROM threads WHERE deleted_at IS NULL AND review_status = 'published'"),
        "total_comments": _count(db, "SELECT COUNT(*) FROM comments WHERE deleted_at IS NULL AND review_status = 'published'"),
        "total_upvotes": _count(
            db,
            "SELECT COUNT(*) FROM reactions WHERE reaction_type = ?",
            ("upvote",),
        ),
        "total_problems": _count(db, "SELECT COUNT(*) FROM problems"),
        "matters_to_me": _count(db, "SELECT COUNT(*) FROM problem_endorsements"),
        "open_roles_pilot": _open_roles_pilot_metrics(db),
        "finding_of_the_day": _finding_of_the_day_metrics(db),
        "generated_at": utcnow(),
    }


def _open_roles_pilot_metrics(db) -> dict:
    try:
        from .open_roles import collect_open_roles_metrics
        return collect_open_roles_metrics(db)
    except Exception:
        return {
            "page_views": 0,
            "role_clicks": 0,
            "click_rate": 0,
            "signups": 0,
            "substack_clicks": 0,
            "pages": [],
        }


def _finding_of_the_day_metrics(db) -> dict:
    try:
        from .findings import collect_finding_metrics
        return collect_finding_metrics(db)
    except Exception:
        return {
            "homepage_views": 0,
            "source_clicks": 0,
            "problem_clicks": 0,
            "signups": 0,
            "substack_clicks": 0,
        }


def _configured_metrics_token() -> str:
    return str(current_app.config.get("METRICS_TOKEN") or "").strip()


def _provided_metrics_token() -> str:
    auth = request.headers.get("Authorization") or ""
    if auth.lower().startswith("bearer "):
        bearer = auth[7:].strip()
        if bearer:
            return bearer
    return (request.headers.get("X-Metrics-Token") or "").strip()


def _tokens_match(provided: str, expected: str) -> bool:
    if not provided or not expected:
        return False
    provided_b = provided.encode()
    expected_b = expected.encode()
    if len(provided_b) != len(expected_b):
        hmac.compare_digest(expected_b, expected_b)
        return False
    return hmac.compare_digest(provided_b, expected_b)


def metrics_authorized() -> bool:
    expected = _configured_metrics_token()
    if not expected:
        return True
    return _tokens_match(_provided_metrics_token(), expected)


def _metrics_response(payload, status=200):
    response = jsonify(payload)
    response.status_code = status
    response.headers["Cache-Control"] = "no-store"
    return response


@bp.get("/api/metrics")
def api_metrics():
    if not metrics_authorized():
        return _metrics_response({"error": "unauthorized"}, 401)
    return _metrics_response(collect_metrics(get_db()))


def init_app(app) -> None:
    app.after_request(maybe_record_dau)
