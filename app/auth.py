"""Signup, login, and logout."""
from __future__ import annotations

import re
import sqlite3

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from .db import ROLE_TYPES, get_db, utcnow
from .security import safe_next

bp = Blueprint("auth", __name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
HANDLE_RE = re.compile(r"^[a-z0-9_]{3,30}$")
MIN_PASSWORD = 8
MAX_PASSWORD = 256


def normalize_email(value: str | None) -> str:
    return (value or "").strip().lower()


def validate_signup(form):
    data = {
        "email": normalize_email(form.get("email")),
        "handle": (form.get("handle") or "").strip().lstrip("@").lower(),
        "display_name": (form.get("display_name") or "").strip(),
        "role_type": (form.get("role_type") or "").strip().lower(),
        "affiliation": (form.get("affiliation") or "").strip() or None,
        "password": form.get("password") or "",
    }
    errors = []
    if not data["email"] or len(data["email"]) > 254 or not EMAIL_RE.match(data["email"]):
        errors.append("Enter a valid email address.")
    if not HANDLE_RE.match(data["handle"]):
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
    if form.get("password_confirm") is not None and form.get("password_confirm") != data["password"]:
        errors.append("Passwords do not match.")
    return data, errors


def _render_signup(form=None, status=200):
    return render_template("auth/signup.html", roles=ROLE_TYPES, form=form or {},
                           next=request.values.get("next", "")), status


@bp.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method != "POST":
        return _render_signup()
    data, errors = validate_signup(request.form)
    db = get_db()
    if not errors:
        if db.execute("SELECT 1 FROM users WHERE email = ?", (data["email"],)).fetchone():
            errors.append("An account with that email already exists. Try signing in.")
        if db.execute("SELECT 1 FROM users WHERE handle = ?", (data["handle"],)).fetchone():
            errors.append("That handle is taken.")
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
    except sqlite3.IntegrityError:
        db.rollback()
        flash("An account with that email or handle already exists.", "error")
        return _render_signup(data, 400)
    session.clear()
    session["user_id"] = cur.lastrowid
    flash(f"Welcome, {data['display_name']}! Your account is ready.", "success")
    return redirect(safe_next(request.form.get("next")))


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method != "POST":
        return render_template("auth/login.html", next=request.args.get("next", ""))
    identifier = (request.form.get("email") or "").strip().lower()
    password = request.form.get("password") or ""
    user = get_db().execute(
        "SELECT id, display_name, password_hash FROM users WHERE email = ? OR handle = ?",
        (identifier, identifier.lstrip("@")),
    ).fetchone()
    if user is None or not check_password_hash(user["password_hash"], password):
        flash("Incorrect email/handle or password.", "error")
        return render_template("auth/login.html", next=request.form.get("next", ""), identifier=identifier), 401
    session.clear()
    session["user_id"] = user["id"]
    flash(f"Signed in as {user['display_name']}.", "success")
    return redirect(safe_next(request.form.get("next")))


@bp.post("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "success")
    return redirect(url_for("main.index"))
