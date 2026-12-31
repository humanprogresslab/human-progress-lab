"""Email capture for the Progress Brief.

The site stores the email, role, and source page, then sends the visitor to
Substack to confirm. Nothing is emailed from this app.
"""
from __future__ import annotations

import re
from urllib.parse import quote

from flask import Blueprint, current_app, flash, jsonify, redirect, request

from .auth import normalize_email
from .db import ROLE_TYPES, get_db, utcnow
from .rate_limit import enforce_rate_limit
from .security import safe_next

bp = Blueprint("newsletter", __name__)

DEFAULT_SUBSCRIBE_URL = "https://humanprogresslab.substack.com/subscribe"
SUBSCRIBE_EMAIL_MAX = 254
SUBSCRIBE_LOCAL_MAX = 64
# Strict mailbox form: no spaces, quotes, angle brackets, or bare hosts.
SUBSCRIBE_EMAIL_RE = re.compile(
    r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+"
    r"@"
    r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$"
)
_SCRIPTISH_RE = re.compile(
    r"[<>\"'`\\]|javascript\s*:|data\s*:|vbscript\s*:|on\w+\s*=",
    re.I,
)


def valid_subscribe_email(email: str) -> bool:
    """Return True when email is a strict address that is safe to store."""
    value = email or ""
    if not value or len(value) > SUBSCRIBE_EMAIL_MAX:
        return False
    if _SCRIPTISH_RE.search(value):
        return False
    if ".." in value or value.startswith(".") or ".@" in value or "@." in value or value.endswith("."):
        return False
    if value.count("@") != 1:
        return False
    local, _, domain = value.partition("@")
    if not local or not domain or len(local) > SUBSCRIBE_LOCAL_MAX:
        return False
    return bool(SUBSCRIBE_EMAIL_RE.fullmatch(value))


def wants_json() -> bool:
    accept = (request.headers.get("Accept") or "").lower()
    return "application/json" in accept


def subscribe_base_url() -> str:
    settings = current_app.config.get("NEWSLETTER") or {}
    return (settings.get("subscribe_url") or "").strip() or DEFAULT_SUBSCRIBE_URL


def prefilled_subscribe_url(email: str) -> str:
    base = subscribe_base_url()
    sep = "&" if "?" in base else "?"
    return f"{base}{sep}email={quote(email, safe='')}"


def _json(payload: dict, status: int = 200):
    return jsonify(payload), status


@bp.post("/subscribe")
def subscribe():
    json_request = wants_json()
    limited = enforce_rate_limit("subscribe")
    if limited is not None:
        if json_request:
            return _json({"ok": False, "status": "error"}, 429)
        return limited

    email = normalize_email(request.form.get("email"))
    role = (request.form.get("role_type") or "").strip().lower() or None
    source = (request.form.get("source_page") or request.referrer or "")[:300] or None
    dest = safe_next(request.form.get("next"))

    if not valid_subscribe_email(email):
        if json_request:
            return _json({"ok": False, "status": "invalid"}, 400)
        flash("Enter a valid email address, like name@example.com.", "error")
        return redirect(dest)

    if role is not None and role not in ROLE_TYPES:
        role = None

    db = get_db()
    cur = db.execute(
        "INSERT OR IGNORE INTO email_subscribers (email, role_type, source_page, created_at) VALUES (?, ?, ?, ?)",
        (email, role, source, utcnow()),
    )
    db.commit()
    status = "subscribed" if cur.rowcount else "already"
    handoff = prefilled_subscribe_url(email)
    if json_request:
        return _json({"ok": True, "status": status, "redirect": handoff})
    return redirect(handoff, code=303)
