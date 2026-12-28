"""Public partner / funder inquiry intake and curator-only review."""
from __future__ import annotations

import re
import secrets
from functools import wraps

from flask import (
    Blueprint, abort, g, make_response, redirect, render_template,
    request, url_for,
)

from .auth import EMAIL_RE
from .db import IntegrityError, get_db, utcnow
from .rate_limit import enforce_rate_limit
from .security import can_curate, login_redirect

bp = Blueprint("inquiries", __name__)

INQUIRY_TYPES = ["partner", "funder", "sponsor", "other"]
INQUIRY_TYPE_LABELS = {
    "partner": "Partner",
    "funder": "Funder",
    "sponsor": "Sponsor",
    "other": "Other institutional inquiry",
}
MAX_ORGANIZATION = 120
MAX_NAME = 80
MAX_MESSAGE = 2000
PAGE_SIZE = 20
KEY_RE = re.compile(r"^[A-Za-z0-9_-]{20,64}$")


def reviewer_required(view):
    """Same curator permissions as problem suggestion review."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        if g.get("user") is None:
            if request.method in ("GET", "HEAD"):
                return login_redirect("Sign in to review partner inquiries.")
            abort(403, description="Only Human Progress Lab curators can review partner inquiries.")
        if not can_curate():
            abort(403, description="Only Human Progress Lab curators can review partner inquiries.")
        return view(*args, **kwargs)
    return wrapper


@bp.after_request
def private_review_response(response):
    if request.endpoint == "inquiries.review_queue":
        response.headers["Cache-Control"] = "private, no-store"
        response.headers["X-Robots-Tag"] = "noindex, nofollow"
    return response


def _text(form, field: str) -> str:
    return (form.get(field) or "").replace("\r\n", "\n").replace("\r", "\n").strip()


def _has_bad_controls(value: str, multiline: bool = False) -> bool:
    allowed = {"\n", "\t"} if multiline else set()
    return any((ord(ch) < 32 and ch not in allowed) or ord(ch) == 127 for ch in value)


def validate_inquiry(form):
    data = {
        "organization": _text(form, "organization"),
        "contact_name": _text(form, "contact_name"),
        "email": _text(form, "email").lower(),
        "inquiry_type": _text(form, "inquiry_type").lower(),
        "message": _text(form, "message"),
    }
    errors = []
    if not data["organization"]:
        errors.append("Organization is required.")
    elif len(data["organization"]) > MAX_ORGANIZATION:
        errors.append(f"Organization must be {MAX_ORGANIZATION} characters or fewer.")
    if not data["contact_name"]:
        errors.append("Contact name is required.")
    elif len(data["contact_name"]) > MAX_NAME:
        errors.append(f"Contact name must be {MAX_NAME} characters or fewer.")
    if not data["email"] or len(data["email"]) > 254 or not EMAIL_RE.match(data["email"]):
        errors.append("Enter a valid email address.")
    if data["inquiry_type"] not in INQUIRY_TYPES:
        errors.append("Choose partner, funder, sponsor, or other.")
    if not data["message"]:
        errors.append("A short message is required.")
    elif len(data["message"]) > MAX_MESSAGE:
        errors.append(f"Message must be {MAX_MESSAGE} characters or fewer.")

    for field, label in (
        ("organization", "Organization"),
        ("contact_name", "Contact name"),
        ("email", "Email"),
        ("inquiry_type", "Inquiry type"),
    ):
        if _has_bad_controls(data[field]):
            errors.append(f"{label} contains unsupported characters.")
    if _has_bad_controls(data["message"], multiline=True):
        errors.append("Message contains unsupported characters.")
    return data, errors


def _render_form(data=None, errors=None, status=200, key=None):
    if not key or not KEY_RE.match(key):
        key = secrets.token_urlsafe(24)
    return render_template(
        "partner_inquiry.html",
        form=data or {},
        errors=errors or [],
        inquiry_types=INQUIRY_TYPES,
        inquiry_type_labels=INQUIRY_TYPE_LABELS,
        submission_key=key,
        max_message=MAX_MESSAGE,
        max_organization=MAX_ORGANIZATION,
        max_name=MAX_NAME,
    ), status


@bp.route("/partner", methods=["GET", "POST"])
def inquire():
    if request.method == "GET":
        return _render_form()

    # Bots that fill the hidden field get the same confirmation, but nothing is stored.
    if (request.form.get("contact_website") or "").strip():
        return redirect(url_for("inquiries.thanks"), code=303)

    key = (request.form.get("submission_key") or "").strip()
    if key and not KEY_RE.match(key):
        key = ""
    data, errors = validate_inquiry(request.form)
    if errors:
        return _render_form(data, errors, 400, key)

    db = get_db()
    if key and db.execute(
        "SELECT 1 FROM partner_inquiries WHERE submission_key = ?", (key,)
    ).fetchone():
        return redirect(url_for("inquiries.thanks"), code=303)

    limited = enforce_rate_limit("inquiry")
    if limited is not None:
        body, status = _render_form(
            data,
            ["You've sent several inquiries recently. Please wait before sending another. Your text is still here."],
            429, key,
        )
        response = make_response(body, status)
        response.headers["Retry-After"] = limited[2]["Retry-After"]
        return response

    try:
        db.execute(
            "INSERT INTO partner_inquiries "
            "(organization, contact_name, email, inquiry_type, message, submission_key, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (data["organization"], data["contact_name"], data["email"], data["inquiry_type"],
             data["message"], key or None, utcnow()),
        )
        db.commit()
    except IntegrityError:
        db.rollback()
        if key and db.execute(
            "SELECT 1 FROM partner_inquiries WHERE submission_key = ?", (key,)
        ).fetchone():
            return redirect(url_for("inquiries.thanks"), code=303)
        raise
    return redirect(url_for("inquiries.thanks"), code=303)


@bp.get("/partner/thanks")
def thanks():
    return render_template("partner_inquiry_thanks.html")


@bp.get("/admin/inquiries")
@reviewer_required
def review_queue():
    db = get_db()
    total = int(db.execute("SELECT COUNT(*) FROM partner_inquiries").fetchone()[0])
    pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
    page = request.args.get("page", default=1, type=int) or 1
    page = min(max(page, 1), pages)
    rows = db.execute(
        "SELECT id, organization, contact_name, email, inquiry_type, message, created_at "
        "FROM partner_inquiries ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?",
        (PAGE_SIZE, (page - 1) * PAGE_SIZE),
    ).fetchall()
    inquiries = [dict(row) for row in rows]
    return render_template(
        "admin_inquiries.html",
        inquiries=inquiries,
        total=total,
        page=page,
        pages=pages,
        inquiry_type_labels=INQUIRY_TYPE_LABELS,
    )
