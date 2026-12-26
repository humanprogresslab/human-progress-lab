"""Email capture for the newsletter (stored only; nothing is sent yet)."""
from __future__ import annotations

from flask import Blueprint, flash, redirect, request

from .auth import EMAIL_RE, normalize_email
from .db import ROLE_TYPES, get_db, utcnow
from .rate_limit import enforce_rate_limit
from .security import safe_next

bp = Blueprint("newsletter", __name__)


@bp.post("/subscribe")
def subscribe():
    limited = enforce_rate_limit("subscribe")
    if limited is not None:
        return limited
    email = normalize_email(request.form.get("email"))
    role = (request.form.get("role_type") or "").strip().lower() or None
    source = (request.form.get("source_page") or request.referrer or "")[:300] or None
    dest = safe_next(request.form.get("next"))
    if not email or len(email) > 254 or not EMAIL_RE.match(email):
        flash("Enter a valid email address to subscribe.", "error")
        return redirect(dest)
    if role is not None and role not in ROLE_TYPES:
        role = None
    db = get_db()
    cur = db.execute(
        "INSERT OR IGNORE INTO email_subscribers (email, role_type, source_page, created_at) VALUES (?, ?, ?, ?)",
        (email, role, source, utcnow()),
    )
    db.commit()
    if cur.rowcount:
        flash("Thanks for subscribing! We'll keep you posted on progress.", "success")
    else:
        flash("You're already subscribed with that email.", "success")
    return redirect(dest)
