"""Session helpers: current user, CSRF protection, and login redirects."""
from __future__ import annotations

import hmac
import secrets
from urllib.parse import urlparse

from functools import wraps

from flask import abort, current_app, flash, g, redirect, request, session, url_for

from .db import get_db


def load_current_user() -> None:
    g.user = None
    user_id = session.get("user_id")
    if user_id is not None:
        g.user = get_db().execute(
            "SELECT id, email, handle, display_name, role_type, role_prompted, affiliation, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if g.user is None:
            session.pop("user_id", None)


def csrf_token() -> str:
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token


def csrf_protect() -> None:
    if request.method not in ("POST", "PUT", "PATCH", "DELETE"):
        return
    # Bearer-token review API posts are authenticated separately. Other routes stay on CSRF.
    if request.endpoint in ("review.api_approve", "review.api_reject"):
        return
    # Production never honors a disabled CSRF flag, including HPL_CSRF=0.
    csrf_enabled = current_app.config.get("CSRF_ENABLED", True)
    if current_app.config.get("PRODUCTION"):
        csrf_enabled = True
    if not csrf_enabled:
        return
    sent = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token", "")
    expected = session.get("csrf_token", "")
    if not expected or not sent or not hmac.compare_digest(sent, expected):
        abort(400, description="Your session expired or the form token was invalid. Please reload and try again.")


def safe_next(target: str | None, fallback: str | None = None) -> str:
    """Only allow local relative redirects."""
    fallback = fallback or url_for("main.index")
    if not target:
        return fallback
    # Browsers treat backslashes like slashes and drop control characters, so
    # "/\\evil.example" or "/\\t/evil.example" could become protocol-relative.
    if "\\" in target or any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in target):
        return fallback
    parsed = urlparse(target)
    if parsed.scheme or parsed.netloc or not target.startswith("/") or target.startswith("//"):
        return fallback
    return target


def login_redirect(message: str = "Please sign in to continue."):
    """Send a logged-out user to the login page, returning them afterwards."""
    from flask import flash

    flash(message, "error")
    if request.method == "GET":
        target = request.full_path.rstrip("?")
    elif request.referrer:
        ref = urlparse(request.referrer)
        target = ref.path + (f"?{ref.query}" if ref.query else "")
    else:
        target = None
    return redirect(url_for("auth.login", next=safe_next(target, "")) if target else url_for("auth.login"))


def init_app(app) -> None:
    app.before_request(load_current_user)
    app.before_request(csrf_protect)
    app.jinja_env.globals["csrf_token"] = csrf_token
    app.jinja_env.globals["can_curate"] = can_curate

    @app.context_processor
    def inject_user():
        return {"current_user": g.get("user")}

    @app.errorhandler(403)
    def forbidden(e):
        from flask import render_template

        return render_template("errors/generic.html", code=403,
                               message=getattr(e, "description", "Forbidden.")), 403

    @app.errorhandler(400)
    def bad_request(e):
        from flask import render_template

        return render_template("errors/generic.html", code=400,
                               message=getattr(e, "description", "Bad request.")), 400


def admin_handles() -> set[str]:
    raw = current_app.config.get("ADMIN_HANDLES") or ""
    return {h.strip().lstrip("@").lower() for h in raw.split(",") if h.strip()}


def can_curate() -> bool:
    """Whether the current user may create/edit problems and research notes."""
    user = g.get("user")
    if user is None:
        return False
    handles = admin_handles()
    if handles:
        return (user["handle"] or "").strip().lstrip("@").lower() in handles
    # No admin list configured: allowed in development, denied in production.
    return not current_app.config.get("PRODUCTION", False)


def curator_required(view):
    """Require a signed-in curator for catalog write routes."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        if g.get("user") is None:
            return login_redirect("Log in to add or edit problems and research notes.")
        if not can_curate():
            abort(403, description="Only Human Progress Lab curators can change problems and research notes.")
        return view(*args, **kwargs)
    return wrapper
