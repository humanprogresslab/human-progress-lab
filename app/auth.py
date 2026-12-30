"""Signup, login, and logout."""
from __future__ import annotations

import re
import unicodedata
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from .db import ROLE_TYPES, IntegrityError, get_db, utcnow
from .rate_limit import enforce_rate_limit
from .security import admin_handles, safe_next

bp = Blueprint("auth", __name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
HANDLE_RE = re.compile(r"^[a-z0-9_]{3,30}$")
MIN_PASSWORD = 8
MAX_PASSWORD = 256
# Used when the submitted email/handle is unknown so login timing does not
# leak whether an account exists. Generated once at import with Werkzeug scrypt.
DUMMY_PASSWORD_HASH = generate_password_hash("hpl-dummy-password-not-a-real-account")


def normalize_email(value: str | None) -> str:
    return (value or "").strip().lower()


def normalize_handle(value: str | None) -> str:
    """Match signup, login, and HPL_ADMIN_HANDLES comparison: strip, drop @, lowercase."""
    return (value or "").strip().lstrip("@").lower()


def handle_is_reserved(handle: str | None) -> bool:
    """Configured curator handles cannot be claimed by a new public signup."""
    normalized = normalize_handle(handle)
    return bool(normalized) and normalized in admin_handles()


def validate_signup(form):
    """Validate the streamlined signup form.

    Required: email, display name, role, password. ``handle`` is optional: when it
    is not posted (the default form no longer asks for one) a unique handle is
    generated server-side from the display name. A posted handle is still
    validated and must be unique, for backwards compatibility. ``affiliation`` is
    still stored if posted. Password confirmation is no longer part of signup.
    """
    handle_supplied = bool((form.get("handle") or "").strip())
    data = {
        "email": normalize_email(form.get("email")),
        "handle": normalize_handle(form.get("handle")),
        "handle_supplied": handle_supplied,
        "display_name": (form.get("display_name") or "").strip(),
        "role_type": (form.get("role_type") or "").strip().lower(),
        "affiliation": (form.get("affiliation") or "").strip() or None,
        "password": form.get("password") or "",
    }
    errors = []
    if not data["email"] or len(data["email"]) > 254 or not EMAIL_RE.match(data["email"]):
        errors.append("Enter a valid email address.")
    if handle_supplied and not HANDLE_RE.match(data["handle"]):
        errors.append("Handle must be 3–30 characters: lowercase letters, numbers, or underscores.")
    if not data["display_name"]:
        errors.append("Display name is required.")
    elif len(data["display_name"]) > 80:
        errors.append("Display name must be 80 characters or fewer.")
    if data["role_type"] not in ROLE_TYPES:
        errors.append("Choose a valid role.")
    if data["affiliation"] and len(data["affiliation"]) > 120:
        errors.append("Affiliation must be 120 characters or fewer.")
    if len(data["password"]) < MIN_PASSWORD:
        errors.append(f"Password must be at least {MIN_PASSWORD} characters.")
    elif len(data["password"]) > MAX_PASSWORD:
        errors.append(f"Password must be {MAX_PASSWORD} characters or fewer.")
    return data, errors


def handle_base(display_name: str, email: str) -> str:
    """Turn a display name (or email local part) into a valid handle stem."""
    for source in (display_name, (email or "").split("@")[0]):
        ascii_text = unicodedata.normalize("NFKD", source or "").encode("ascii", "ignore").decode("ascii")
        stem = re.sub(r"[^a-z0-9_]+", "_", ascii_text.lower()).strip("_")
        if stem:
            break
    else:
        stem = ""
    if len(stem) < 3:
        stem = (stem + "_member") if stem else "member"
    return stem[:30].rstrip("_") or "member"


def generate_unique_handle(db, display_name: str, email: str) -> str:
    base = handle_base(display_name, email)
    candidate, n = base, 2
    reserved = admin_handles()
    while (
        candidate in reserved
        or db.execute("SELECT 1 FROM users WHERE LOWER(handle) = ?", (candidate,)).fetchone()
    ):
        suffix = str(n)
        candidate = base[: 30 - len(suffix)].rstrip("_") + suffix
        n += 1
    return candidate


def _safe_next_value(raw: str | None) -> str:
    """Keep only a safe internal relative path so templates never echo an unsafe next."""
    return safe_next(raw, "") if raw else ""


def _render_signup(form=None, status=200):
    next_url = _safe_next_value(request.values.get("next"))
    open_call = None
    next_problem = None
    if next_url:
        from .open_calls import open_call_from_next, problem_from_next
        open_call = open_call_from_next(next_url)
        next_problem = problem_from_next(next_url)
    return render_template(
        "auth/signup.html", roles=ROLE_TYPES, form=form or {},
        next=next_url, open_call=open_call, next_problem=next_problem,
    ), status


@bp.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method != "POST":
        return _render_signup()
    limited = enforce_rate_limit("signup")
    if limited is not None:
        return limited
    data, errors = validate_signup(request.form)
    db = get_db()
    if not errors:
        if db.execute("SELECT 1 FROM users WHERE email = ?", (data["email"],)).fetchone():
            errors.append("An account with that email already exists. Try signing in.")
        if data["handle_supplied"]:
            if handle_is_reserved(data["handle"]):
                errors.append("That handle is not available.")
            elif db.execute("SELECT 1 FROM users WHERE LOWER(handle) = ?", (data["handle"],)).fetchone():
                errors.append("That handle is taken.")
        else:
            data["handle"] = generate_unique_handle(db, data["display_name"], data["email"])
            if handle_is_reserved(data["handle"]):
                errors.append("That handle is not available.")
    if errors:
        for e in errors:
            flash(e, "error")
        return _render_signup(data, 400)
    now = utcnow()
    try:
        cur = db.execute(
            "INSERT INTO users (email, handle, display_name, password_hash, role_type, affiliation, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (data["email"], data["handle"], data["display_name"], generate_password_hash(data["password"]),
             data["role_type"], data["affiliation"], now, now),
        )
        db.commit()
    except IntegrityError:
        db.rollback()
        flash("An account with that email or handle already exists.", "error")
        return _render_signup(data, 400)
    session.clear()
    session["user_id"] = cur.lastrowid
    from .analytics import mark_signup_completed

    mark_signup_completed()
    flash(f"Welcome, {data['display_name']}! Your account is ready.", "success")
    return redirect(safe_next(_safe_next_value(request.form.get("next"))))


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method != "POST":
        return render_template("auth/login.html", next=_safe_next_value(request.args.get("next")))
    limited = enforce_rate_limit("login")
    if limited is not None:
        return limited
    identifier = (request.form.get("email") or "").strip().lower()
    password = request.form.get("password") or ""
    user = get_db().execute(
        "SELECT id, display_name, password_hash FROM users WHERE email = ? OR handle = ?",
        (identifier, identifier.lstrip("@")),
    ).fetchone()
    password_hash = user["password_hash"] if user is not None else DUMMY_PASSWORD_HASH
    password_ok = check_password_hash(password_hash, password)
    if user is None or not password_ok:
        flash("Incorrect email/handle or password.", "error")
        return render_template("auth/login.html", next=_safe_next_value(request.form.get("next")), identifier=identifier), 401
    session.clear()
    session["user_id"] = user["id"]
    flash(f"Signed in as {user['display_name']}.", "success")
    return redirect(safe_next(_safe_next_value(request.form.get("next"))))


@bp.post("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "success")
    return redirect(url_for("main.index"))
