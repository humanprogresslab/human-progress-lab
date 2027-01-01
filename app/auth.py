"""Signup, login, logout, social sign-in, account linking, and the role picker."""
from __future__ import annotations

import hmac
import re
import secrets
import time
import unicodedata

from flask import (
    Blueprint, abort, current_app, flash, g, redirect, render_template, request,
    session, url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from .db import LEGACY_ROLE_MAP, ROLE_TYPES, IntegrityError, get_db, utcnow
from .oauth import (
    begin_oauth,
    enabled_providers,
    exchange_google,
    exchange_x,
    fetch_x_profile,
    google_profile_from_claims,
    is_placeholder_email,
    mock_profile,
    placeholder_email,
    pop_oauth_session,
    provider_enabled,
    provider_label,
    verify_google_id_token,
)
from .rate_limit import enforce_rate_limit
from .security import admin_handles, safe_next

bp = Blueprint("auth", __name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
HANDLE_RE = re.compile(r"^[a-z0-9_]{3,30}$")
MIN_PASSWORD = 8
MAX_PASSWORD = 256
DUMMY_PASSWORD_HASH = generate_password_hash("hpl-dummy-password-not-a-real-account")

ROLE_CHOICES = (
    ("researcher", "Researcher", "You study or review evidence."),
    ("builder", "Builder", "You build tools, products or services."),
    ("funder", "Funder", "You fund work on these problems."),
    ("practitioner", "Practitioner", "You do this work on the ground."),
    ("just_following", "Just following", "You follow progress on these problems."),
)

CANCEL_MESSAGE = "Sign-in was cancelled. Try again or use email."
PENDING_LINK_TTL = 10 * 60
INLINE_NONCE_RE = re.compile(r"^[A-Za-z0-9_-]{16,64}$")


def normalize_email(value: str | None) -> str:
    return (value or "").strip().lower()


def normalize_handle(value: str | None) -> str:
    return (value or "").strip().lstrip("@").lower()


def handle_is_reserved(handle: str | None) -> bool:
    normalized = normalize_handle(handle)
    return bool(normalized) and normalized in admin_handles()


def canonical_role(value: str | None) -> str:
    role = (value or "").strip().lower()
    role = LEGACY_ROLE_MAP.get(role, role)
    return role if role in ROLE_TYPES else ""


def validate_signup(form):
    """Email + password signup. Display name and role are optional for older clients."""
    handle_supplied = bool((form.get("handle") or "").strip())
    display_name = (form.get("display_name") or "").strip()
    email = normalize_email(form.get("email"))
    if not display_name and email:
        display_name = email.split("@")[0][:80]
    data = {
        "email": email,
        "handle": normalize_handle(form.get("handle")),
        "handle_supplied": handle_supplied,
        "display_name": display_name,
        "role_type": canonical_role(form.get("role_type")),
        "role_supplied": bool((form.get("role_type") or "").strip()),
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
    if data["role_supplied"] and not data["role_type"]:
        errors.append("Choose a valid role.")
    if data["affiliation"] and len(data["affiliation"]) > 120:
        errors.append("Affiliation must be 120 characters or fewer.")
    if len(data["password"]) < MIN_PASSWORD:
        errors.append(f"Password must be at least {MIN_PASSWORD} characters.")
    elif len(data["password"]) > MAX_PASSWORD:
        errors.append(f"Password must be {MAX_PASSWORD} characters or fewer.")
    return data, errors


def handle_base(display_name: str, email: str) -> str:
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
    return safe_next(raw, "") if raw else ""


def terms_are_live() -> bool:
    return bool(current_app.config.get("TERMS_LIVE"))


def current_pending_link():
    pending = session.get("pending_link")
    if not pending:
        return None
    created = float(pending.get("created_at") or 0)
    if not created or (time.time() - created) > PENDING_LINK_TTL:
        clear_pending_link()
        session.pop("auth_error", None)
        return None
    return pending


def clear_pending_link():
    session.pop("pending_link", None)
    if session.get("oauth_surface") == "inline" and not session.get("show_signin_panel"):
        session.pop("oauth_surface", None)


def auth_page_context(**extra):
    next_url = extra.pop("next", None)
    if next_url is None:
        next_url = _safe_next_value(request.values.get("next"))
    pending_link = current_pending_link()
    ctx = {
        "next": next_url,
        "providers": enabled_providers(),
        "linkedin_reserved": True,
        "terms_live": terms_are_live(),
        "pending_link": pending_link,
        "auth_error": extra.pop("auth_error", None),
        "auth_status": extra.pop("auth_status", None),
        "email_open": extra.pop("email_open", False),
        "identifier": extra.pop("identifier", ""),
        "surface": extra.pop("surface", "auth"),
        "work_form": extra.pop("work_form", False),
    }
    ctx.update(extra)
    return ctx


def _render_auth(page: str, status=200, **extra):
    next_url = extra.get("next")
    if next_url is None:
        next_url = _safe_next_value(request.values.get("next"))
        extra["next"] = next_url
    open_call = None
    next_problem = None
    if next_url:
        from .open_calls import open_call_from_next, problem_from_next
        open_call = open_call_from_next(next_url)
        next_problem = problem_from_next(next_url)
    template = "auth/signup.html" if page == "signup" else "auth/login.html"
    return render_template(
        template,
        roles=ROLE_TYPES,
        open_call=open_call,
        next_problem=next_problem,
        page=page,
        **auth_page_context(**extra),
    ), status


def _needs_role_picker(user) -> bool:
    if user is None:
        return False
    prompted = user["role_prompted"] if "role_prompted" in user.keys() else 1
    role = (user["role_type"] or "").strip()
    return not prompted and not role


def _login_user(user_id: int) -> None:
    pending_next = session.get("oauth_next")
    inline_nonce = session.get("inline_submit_nonce")
    session.clear()
    session["csrf_token"] = secrets.token_urlsafe(32)
    session["user_id"] = user_id
    if pending_next:
        session["oauth_next"] = pending_next
    if inline_nonce:
        session["inline_submit_nonce"] = inline_nonce


def _after_login_redirect(user, next_url: str, created: bool = False):
    dest = safe_next(next_url)
    if _needs_role_picker(user) or created:
        session["post_auth_next"] = dest
        return redirect(url_for("auth.welcome_role"))
    session["signed_in_return"] = True
    return redirect(dest)


def _user_by_id(user_id):
    return get_db().execute(
        "SELECT id, email, handle, display_name, password_hash, role_type, role_prompted FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()


def _identity(provider, provider_user_id):
    return get_db().execute(
        "SELECT * FROM identities WHERE provider = ? AND provider_user_id = ?",
        (provider, provider_user_id),
    ).fetchone()


def _user_by_email(email):
    if not email:
        return None
    return get_db().execute(
        "SELECT id, email, handle, display_name, password_hash, role_type, role_prompted FROM users WHERE email = ?",
        (email,),
    ).fetchone()


def _providers_for_user(user_id) -> list[str]:
    rows = get_db().execute(
        "SELECT provider FROM identities WHERE user_id = ? ORDER BY provider",
        (user_id,),
    ).fetchall()
    return [r["provider"] for r in rows]


def _oauth_error_redirect(provider: str, message: str, surface: str, next_url: str):
    session.pop("pending_link", None)
    session["auth_error"] = message
    session["auth_error_provider"] = provider
    if surface == "inline" and next_url:
        return redirect(safe_next(next_url))
    page = "signup" if (request.args.get("from") == "signup") else "login"
    # Prefer the page the visitor started from when we stored it.
    started = session.pop("oauth_page", None)
    if started in ("login", "signup"):
        page = started
    return redirect(url_for(f"auth.{page}", next=next_url or None, error=1))


def _mark_inline_submit():
    raw = (request.values.get("submit_nonce") or "").strip()
    if INLINE_NONCE_RE.match(raw):
        session["inline_submit_nonce"] = raw
    else:
        session["inline_submit_nonce"] = secrets.token_urlsafe(24)
    session["oauth_surface"] = "inline"


def _start_oauth(provider: str):
    if provider not in ("google", "x") or not provider_enabled(provider):
        abort(404)
    limited = enforce_rate_limit("oauth")
    if limited is not None:
        return limited
    next_url = _safe_next_value(request.values.get("next"))
    surface = "inline" if request.values.get("surface") == "inline" else "auth"
    page = request.values.get("page") if request.values.get("page") in ("login", "signup") else "login"
    if surface != "inline":
        clear_pending_link()
        session.pop("inline_submit_nonce", None)
    else:
        _mark_inline_submit()
    session["oauth_page"] = page
    session["post_auth_next"] = next_url
    return redirect(begin_oauth(provider, next_url, surface))


def _finish_profile(profile: dict, saved: dict):
    provider = profile["provider"]
    surface = saved.get("surface") or "auth"
    next_url = saved.get("next") or session.get("post_auth_next") or ""
    db = get_db()
    ident = _identity(provider, profile["provider_user_id"])
    if ident:
        user = _user_by_id(ident["user_id"])
        if user is None:
            return _oauth_error_redirect(provider, _provider_error(provider), surface, next_url)
        _login_user(user["id"])
        session["auth_source"] = provider
        return _after_login_redirect(user, next_url)

    email = profile.get("email") if profile.get("email_verified") else None
    existing = _user_by_email(email) if email else None
    if existing:
        has_password = bool(existing["password_hash"])
        if has_password:
            session["pending_link"] = {
                "provider": provider,
                "provider_user_id": profile["provider_user_id"],
                "email": email,
                "display_name": profile.get("display_name") or existing["display_name"],
                "user_id": existing["id"],
                "created_at": time.time(),
            }
            session["auth_error"] = (
                f"This email already has a Human Progress Lab account. "
                f"Enter your password once to link {provider_label(provider)}."
            )
            session["oauth_next"] = next_url
            session["oauth_surface"] = surface
            if surface == "inline" and next_url:
                return redirect(safe_next(next_url))
            page = session.get("oauth_page") or "login"
            return redirect(url_for(f"auth.{page}", next=next_url or None, link=1))
        methods = _providers_for_user(existing["id"])
        method = provider_label(methods[0]) if methods else "another sign-in method"
        session["auth_error"] = (
            f"This email already has a Human Progress Lab account that uses {method}. "
            f"Continue with {method}."
        )
        if surface == "inline" and next_url:
            return redirect(safe_next(next_url))
        page = session.get("oauth_page") or "login"
        return redirect(url_for(f"auth.{page}", next=next_url or None, error=1))

    user = _create_social_user(profile)
    _login_user(user["id"])
    session["auth_source"] = provider
    from .analytics import mark_signup_completed

    mark_signup_completed()
    return _after_login_redirect(user, next_url, created=True)


def _create_social_user(profile: dict):
    db = get_db()
    email = profile.get("email") if profile.get("email_verified") else None
    if not email:
        email = placeholder_email(profile["provider"], profile["provider_user_id"])
    display_name = (profile.get("display_name") or "").strip()[:80] or email.split("@")[0]
    handle = generate_unique_handle(db, display_name, email)
    now = utcnow()
    try:
        cur = db.execute(
            "INSERT INTO users (email, handle, display_name, password_hash, role_type, role_prompted, created_at, updated_at) "
            "VALUES (?, ?, ?, '', '', 0, ?, ?)",
            (email, handle, display_name, now, now),
        )
        user_id = cur.lastrowid
        db.execute(
            "INSERT INTO identities (user_id, provider, provider_user_id, email, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, profile["provider"], profile["provider_user_id"], profile.get("raw_email"), now),
        )
        db.commit()
    except IntegrityError:
        db.rollback()
        ident = _identity(profile["provider"], profile["provider_user_id"])
        if ident:
            return _user_by_id(ident["user_id"])
        raise
    return _user_by_id(user_id)


def _provider_error(provider: str) -> str:
    if provider == "x":
        return "We couldn’t sign you in with X. Try again, or use Google or email."
    return "We couldn’t sign you in with Google. Try again, or use X or email."


def _handle_callback(provider: str):
    limited = enforce_rate_limit("oauth")
    if limited is not None:
        return limited
    saved = pop_oauth_session()
    surface = saved.get("surface") or "auth"
    next_url = saved.get("next") or ""
    if request.args.get("error") in ("access_denied", "consent_required", "cancelled"):
        return _oauth_error_redirect(provider, CANCEL_MESSAGE, surface, next_url)
    if request.args.get("error"):
        return _oauth_error_redirect(provider, _provider_error(provider), surface, next_url)
    state = request.args.get("state") or ""
    expected = saved.get("state") or ""
    if not expected or not state or not hmac.compare_digest(state, expected):
        return _oauth_error_redirect(provider, _provider_error(provider), surface, next_url)
    if saved.get("provider") != provider:
        return _oauth_error_redirect(provider, _provider_error(provider), surface, next_url)
    code = request.args.get("code") or ""
    if not code:
        return _oauth_error_redirect(provider, CANCEL_MESSAGE, surface, next_url)
    try:
        if current_app.config.get("OAUTH_MOCK") and not current_app.config.get("PRODUCTION"):
            profile = mock_profile(provider)
            override = current_app.config.get("OAUTH_MOCK_PROFILE")
            if isinstance(override, dict) and override.get("provider") == provider:
                profile = override
        elif provider == "google":
            tokens = exchange_google(code, saved.get("verifier") or "")
            claims = verify_google_id_token(tokens["id_token"], saved.get("nonce") or "")
            profile = google_profile_from_claims(claims)
            if not profile["provider_user_id"]:
                raise ValueError("google_sub")
        else:
            tokens = exchange_x(code, saved.get("verifier") or "")
            profile = fetch_x_profile(tokens["access_token"])
    except Exception:
        current_app.logger.warning("OAuth callback failed for %s", provider)
        return _oauth_error_redirect(provider, _provider_error(provider), surface, next_url)
    return _finish_profile(profile, saved)


@bp.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method != "POST":
        extra = {}
        pending = current_pending_link()
        if request.args.get("link") != "1" and pending:
            clear_pending_link()
            pending = None
        if pending:
            extra["auth_error"] = session.get("auth_error")
            extra["email_open"] = True
        else:
            if session.get("auth_error") or request.args.get("error"):
                extra["auth_error"] = session.pop("auth_error", None) or _provider_error(
                    session.pop("auth_error_provider", "google")
                )
        return _render_auth("signup", **extra)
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
        return _render_auth("signup", 400, form=data, email_open=True, auth_error=errors[0])
    now = utcnow()
    role = data["role_type"]
    prompted = 1 if role else 0
    try:
        cur = db.execute(
            "INSERT INTO users (email, handle, display_name, password_hash, role_type, affiliation, role_prompted, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (data["email"], data["handle"], data["display_name"], generate_password_hash(data["password"]),
             role, data["affiliation"], prompted, now, now),
        )
        db.commit()
    except IntegrityError:
        db.rollback()
        flash("An account with that email or handle already exists.", "error")
        return _render_auth("signup", 400, form=data, email_open=True)
    if request.form.get("surface") == "inline":
        _mark_inline_submit()
    else:
        session.pop("inline_submit_nonce", None)
        clear_pending_link()
    _login_user(cur.lastrowid)
    session["auth_source"] = "email"
    from .analytics import mark_signup_completed

    mark_signup_completed()
    user = _user_by_id(cur.lastrowid)
    if not role:
        flash(f"Welcome, {data['display_name']}! Your account is ready.", "success")
    else:
        flash(f"Welcome, {data['display_name']}! Your account is ready.", "success")
    return _after_login_redirect(user, _safe_next_value(request.form.get("next")), created=not role)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method != "POST":
        extra = {"next": _safe_next_value(request.args.get("next"))}
        pending = current_pending_link()
        if request.args.get("link") != "1" and pending:
            # A fresh visit to Log in drops an abandoned linking attempt.
            clear_pending_link()
            pending = None
        if pending:
            extra["auth_error"] = session.get("auth_error")
            extra["email_open"] = True
        elif session.get("auth_error") or request.args.get("error"):
            extra["auth_error"] = session.pop("auth_error", None)
            if not extra["auth_error"]:
                extra["auth_error"] = CANCEL_MESSAGE if request.args.get("error") == "cancel" else _provider_error("google")
        if request.args.get("use_email"):
            extra["email_open"] = True
            clear_pending_link()
        return render_template("auth/login.html", page="login", **auth_page_context(**extra))
    limited = enforce_rate_limit("login")
    if limited is not None:
        return limited
    identifier = (request.form.get("email") or "").strip().lower()
    password = request.form.get("password") or ""
    user = get_db().execute(
        "SELECT id, display_name, password_hash, role_type, role_prompted FROM users WHERE email = ? OR handle = ?",
        (identifier, identifier.lstrip("@")),
    ).fetchone()
    password_hash = user["password_hash"] if user is not None and user["password_hash"] else DUMMY_PASSWORD_HASH
    password_ok = check_password_hash(password_hash, password)
    if user is None or not user["password_hash"]:
        if user is not None and not user["password_hash"]:
            methods = _providers_for_user(user["id"])
            method = provider_label(methods[0]) if methods else "Google or X"
            flash(f"This account uses {method}. Continue with {method}.", "error")
            return render_template(
                "auth/login.html",
                page="login",
                **auth_page_context(
                    next=_safe_next_value(request.form.get("next")),
                    identifier=identifier,
                    email_open=True,
                    auth_error=f"This account uses {method}. Continue with {method}.",
                ),
            ), 401
        flash("Incorrect email/handle or password.", "error")
        return render_template(
            "auth/login.html",
            page="login",
            **auth_page_context(
                next=_safe_next_value(request.form.get("next")),
                identifier=identifier,
                email_open=True,
                auth_error="Incorrect email/handle or password.",
            ),
        ), 401
    if not password_ok:
        flash("Incorrect email/handle or password.", "error")
        return render_template(
            "auth/login.html",
            page="login",
            **auth_page_context(
                next=_safe_next_value(request.form.get("next")),
                identifier=identifier,
                email_open=True,
                auth_error="Incorrect email/handle or password.",
            ),
        ), 401
    if request.form.get("surface") == "inline":
        _mark_inline_submit()
    else:
        session.pop("inline_submit_nonce", None)
        clear_pending_link()
    _login_user(user["id"])
    session["auth_source"] = "email"
    flash(f"Signed in as {user['display_name']}.", "success")
    return _after_login_redirect(user, _safe_next_value(request.form.get("next")))


@bp.post("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "success")
    response = redirect(url_for("main.index", signed_out=1))
    response.headers["Clear-Site-Data"] = '"storage"'
    return response


@bp.get("/auth/google")
def google_start():
    return _start_oauth("google")


@bp.get("/auth/x")
def x_start():
    return _start_oauth("x")


@bp.get("/auth/google/callback")
def google_callback():
    return _handle_callback("google")


@bp.get("/auth/x/callback")
def x_callback():
    return _handle_callback("x")


@bp.get("/auth/mock/<provider>")
def mock_authorize(provider):
    if current_app.config.get("PRODUCTION") or not current_app.config.get("OAUTH_MOCK"):
        abort(404)
    if provider not in ("google", "x"):
        abort(404)
    state = request.args.get("state") or ""
    error = request.args.get("error")
    if error:
        return redirect(url_for(f"auth.{provider}_callback", error=error, state=state))
    return redirect(url_for(f"auth.{provider}_callback", code="mock-code", state=state))


@bp.post("/auth/link")
def link_account():
    limited = enforce_rate_limit("login")
    if limited is not None:
        return limited
    pending = current_pending_link() or {}
    if not pending:
        flash("Nothing to link. Sign in again.", "error")
        return redirect(url_for("auth.login"))
    password = request.form.get("password") or ""
    user = _user_by_id(pending.get("user_id"))
    password_hash = user["password_hash"] if user is not None and user["password_hash"] else DUMMY_PASSWORD_HASH
    ok = bool(user and user["password_hash"] and check_password_hash(password_hash, password))
    next_url = _safe_next_value(request.form.get("next") or session.get("oauth_next"))
    surface = session.get("oauth_surface") or "auth"
    provider = pending.get("provider") or "google"
    if not ok:
        session["auth_error"] = (
            f"This email already has a Human Progress Lab account. "
            f"Enter your password once to link {provider_label(provider)}."
        )
        if surface == "inline" and next_url:
            return redirect(safe_next(next_url))
        page = session.get("oauth_page") or "login"
        return redirect(url_for(f"auth.{page}", next=next_url or None, link=1))
    db = get_db()
    now = utcnow()
    try:
        db.execute(
            "INSERT INTO identities (user_id, provider, provider_user_id, email, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (user["id"], provider, pending.get("provider_user_id"), pending.get("email"), now),
        )
        db.commit()
    except IntegrityError:
        db.rollback()
    session.pop("pending_link", None)
    session.pop("auth_error", None)
    _login_user(user["id"])
    session["auth_source"] = provider
    return _after_login_redirect(user, next_url)


@bp.route("/welcome", methods=["GET"])
def welcome_role():
    if g.user is None:
        return redirect(url_for("auth.login", next=url_for("auth.welcome_role")))
    user = _user_by_id(g.user["id"])
    if user is None:
        return redirect(url_for("auth.login"))
    if not _needs_role_picker(user) and (user["role_prompted"] or user["role_type"]):
        dest = safe_next(session.pop("post_auth_next", None) or request.args.get("next"))
        return redirect(dest)
    source = session.get("auth_source") or "email"
    if source == "google":
        source_line = "From your Google account"
    elif source == "x":
        source_line = "From your X account"
    else:
        source_line = "From the first part of your email."
    next_url = session.get("post_auth_next") or ""
    draft_waiting = bool(next_url and "#new-thread" in next_url) or bool(session.get("draft_waiting"))
    return render_template(
        "auth/role.html",
        roles=ROLE_CHOICES,
        source_line=source_line,
        can_change_name=(source == "email"),
        draft_waiting=draft_waiting,
        next=next_url,
        editing_name=request.args.get("name") == "1",
    )


@bp.post("/welcome/role")
def save_role():
    if g.user is None:
        return redirect(url_for("auth.login"))
    role = canonical_role(request.form.get("role"))
    if role not in ROLE_TYPES:
        flash("Choose a valid role.", "error")
        return redirect(url_for("auth.welcome_role"))
    db = get_db()
    db.execute(
        "UPDATE users SET role_type = ?, role_prompted = 1, updated_at = ? WHERE id = ?",
        (role, utcnow(), g.user["id"]),
    )
    db.commit()
    dest = safe_next(session.pop("post_auth_next", None) or request.form.get("next"))
    session["signed_in_return"] = True
    return redirect(dest)


@bp.post("/welcome/skip")
def skip_role():
    if g.user is None:
        return redirect(url_for("auth.login"))
    db = get_db()
    db.execute(
        "UPDATE users SET role_prompted = 1, updated_at = ? WHERE id = ?",
        (utcnow(), g.user["id"]),
    )
    db.commit()
    dest = safe_next(session.pop("post_auth_next", None) or request.form.get("next"))
    session["signed_in_return"] = True
    return redirect(dest)


@bp.post("/welcome/name")
def change_name():
    if g.user is None:
        return redirect(url_for("auth.login"))
    name = (request.form.get("display_name") or "").strip()
    if not name or len(name) > 80:
        flash("Display name must be 1–80 characters.", "error")
        return redirect(url_for("auth.welcome_role", name=1))
    db = get_db()
    db.execute(
        "UPDATE users SET display_name = ?, updated_at = ? WHERE id = ?",
        (name, utcnow(), g.user["id"]),
    )
    db.commit()
    return redirect(url_for("auth.welcome_role"))


def public_email(email: str | None) -> str:
    if is_placeholder_email(email):
        return ""
    return email or ""
