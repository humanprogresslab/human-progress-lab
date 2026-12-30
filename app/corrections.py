"""Public Existing Work correction suggestions and curator review."""
from __future__ import annotations

import re
import secrets

from flask import (
    Blueprint, abort, flash, g, make_response, redirect,
    render_template, request, session, url_for,
)

from .auth import EMAIL_RE
from .db import IntegrityError, get_db, utcnow
from .problems import resolve_problem_or_404
from .rate_limit import enforce_rate_limit
from .submissions import reviewer_required, validate_source

bp = Blueprint("corrections", __name__)


@bp.after_request
def private_review_response(response):
    if request.endpoint == "corrections.review_correction":
        response.headers["Cache-Control"] = "private, no-store"
        response.headers["X-Robots-Tag"] = "noindex, nofollow"
    return response

REVIEW_STATUSES = ["pending", "reviewed", "rejected"]
MAX_CHANGE = 4000
PAGE_SIZE = 20
KEY_RE = re.compile(r"^[A-Za-z0-9_-]{20,64}$")
NOTE_ID_RE = re.compile(r"^[1-9][0-9]{0,9}$")
THANKS_FLAG = "suggest_correction_submitted"


def _mark_successful_submit():
    session[THANKS_FLAG] = True


def _consume_successful_submit() -> bool:
    return bool(session.pop(THANKS_FLAG, None))


def _text(form, field: str) -> str:
    return (form.get(field) or "").replace("\r\n", "\n").replace("\r", "\n").strip()


def _has_bad_controls(value: str, multiline: bool = False) -> bool:
    allowed = {"\n", "\t"} if multiline else set()
    return any((ord(ch) < 32 and ch not in allowed) or ord(ch) == 127 for ch in value)


def _note_id(raw) -> int:
    value = (raw or "").strip()
    if not NOTE_ID_RE.match(value):
        abort(404)
    note_id = int(value)
    if note_id > 2147483647:
        abort(404)
    return note_id


def load_target(problem_ref, note_raw):
    """Return the problem and note, or 404 if either is missing or mismatched."""
    if not (problem_ref or "").strip() or not (note_raw or "").strip():
        abort(404)
    problem = resolve_problem_or_404(problem_ref.strip())
    note_id = _note_id(note_raw)
    note = get_db().execute(
        "SELECT * FROM research_notes WHERE id = ? AND problem_id = ?",
        (note_id, problem["id"]),
    ).fetchone()
    if note is None:
        abort(404)
    return problem, note


def validate_correction(form):
    data = {
        "what_should_change": _text(form, "what_should_change"),
        "source_url": _text(form, "source_url"),
        "email": _text(form, "email"),
    }
    errors = []
    if not data["what_should_change"]:
        errors.append("Tell us what should change.")
    elif len(data["what_should_change"]) > MAX_CHANGE:
        errors.append(f"What should change must be {MAX_CHANGE} characters or fewer.")
    if data["email"] and (len(data["email"]) > 254 or not EMAIL_RE.match(data["email"])):
        errors.append("Enter a valid email address or leave it blank.")
    if data["source_url"]:
        url, err = validate_source(data["source_url"])
        if err:
            errors.append("Source URL must be a valid http:// or https:// URL.")
        else:
            data["source_url"] = url or ""
    if _has_bad_controls(data["email"]):
        errors.append("Email contains unsupported characters.")
    if _has_bad_controls(data["what_should_change"], multiline=True):
        errors.append("What should change contains unsupported characters.")
    if data["source_url"] and _has_bad_controls(data["source_url"]):
        errors.append("Source URL contains unsupported characters.")
    return data, errors


def _render_form(problem, note, data=None, errors=None, status=200, key=None):
    if data is None:
        data = {}
    if not key or not KEY_RE.match(key):
        key = secrets.token_urlsafe(24)
    return render_template(
        "suggest_correction.html",
        problem=problem,
        note=note,
        form=data,
        errors=errors or [],
        submission_key=key,
        max_change=MAX_CHANGE,
    ), status


@bp.route("/suggest-correction", methods=["GET", "POST"])
def suggest_correction():
    problem_ref = request.values.get("problem")
    note_raw = request.values.get("note")
    problem, note = load_target(problem_ref, note_raw)

    if request.method == "GET":
        return _render_form(problem, note)

    if (request.form.get("contact_website") or "").strip():
        return redirect(url_for("corrections.thanks"), code=303)

    key = (request.form.get("submission_key") or "").strip()
    if key and not KEY_RE.match(key):
        key = ""
    data, errors = validate_correction(request.form)
    if errors:
        return _render_form(problem, note, data, errors, 400, key)

    db = get_db()
    if key and db.execute(
        "SELECT 1 FROM note_correction_submissions WHERE submission_key = ?", (key,)
    ).fetchone():
        return redirect(url_for("corrections.thanks"), code=303)

    limited = enforce_rate_limit("suggest_correction")
    if limited is not None:
        body, status = _render_form(
            problem,
            note,
            data,
            ["You've sent several corrections recently. Please wait before sending another. Your text is still here."],
            429,
            key,
        )
        response = make_response(body, status)
        response.headers["Retry-After"] = limited[2]["Retry-After"]
        return response

    try:
        db.execute(
            "INSERT INTO note_correction_submissions "
            "(problem_id, note_id, problem_slug, problem_title, note_title, note_type, "
            "what_should_change, source_url, submitter_email, submission_key, status, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)",
            (
                problem["id"], note["id"], problem["slug"], problem["title"],
                note["title"], note["note_type"], data["what_should_change"],
                data["source_url"] or None, data["email"] or None, key or None, utcnow(),
            ),
        )
        db.commit()
    except IntegrityError:
        db.rollback()
        if key and db.execute(
            "SELECT 1 FROM note_correction_submissions WHERE submission_key = ?", (key,)
        ).fetchone():
            return redirect(url_for("corrections.thanks"), code=303)
        raise
    _mark_successful_submit()
    return redirect(url_for("corrections.thanks"), code=303)


@bp.get("/suggest-correction/thanks")
def thanks():
    submitted = _consume_successful_submit()
    return render_template("suggest_correction_thanks.html", submitted=submitted)


def correction_counts(db):
    counts = {s: 0 for s in REVIEW_STATUSES}
    for row in db.execute(
        "SELECT status, COUNT(*) AS c FROM note_correction_submissions GROUP BY status"
    ).fetchall():
        counts[row["status"]] = row["c"]
    return counts


def load_corrections(db, status: str, page: int):
    counts = correction_counts(db)
    if status not in REVIEW_STATUSES:
        status = "pending"
    pages = max(1, (counts[status] + PAGE_SIZE - 1) // PAGE_SIZE)
    page = min(max(page, 1), pages)
    order = "c.created_at ASC, c.id ASC" if status == "pending" else "c.reviewed_at DESC, c.id DESC"
    rows = db.execute(
        f"""
        SELECT c.*, u.handle AS reviewer_handle
        FROM note_correction_submissions c
        LEFT JOIN users u ON u.id = c.reviewed_by
        WHERE c.status = ?
        ORDER BY {order}
        LIMIT ? OFFSET ?
        """,
        (status, PAGE_SIZE, (page - 1) * PAGE_SIZE),
    ).fetchall()
    return [dict(row) for row in rows], counts, page, pages, status


@bp.post("/admin/corrections/<int:correction_id>/review")
@reviewer_required
def review_correction(correction_id: int):
    if correction_id < 1 or correction_id > 2147483647:
        abort(404)
    db = get_db()
    row = db.execute(
        "SELECT * FROM note_correction_submissions WHERE id = ?", (correction_id,)
    ).fetchone()
    if row is None:
        abort(404)
    back = url_for("submissions.review_queue", queue="corrections")
    if row["status"] != "pending":
        flash("This correction has already been reviewed. No changes were made.", "error")
        return redirect(back, code=303)

    action = (request.form.get("action") or "").strip()
    decisions = {"reviewed": "reviewed", "reject": "rejected"}
    if action not in decisions:
        abort(400, description="Choose reviewed or reject.")
    note = _text(request.form, "review_note")
    if len(note) > 1000 or _has_bad_controls(note, multiline=True):
        flash("Review note must be 1000 characters or fewer and contain only supported characters.", "error")
        return redirect(back, code=303)

    now = utcnow()
    claimed = db.execute(
        "UPDATE note_correction_submissions SET status = ?, review_note = ?, reviewed_by = ?, "
        "reviewed_at = ? WHERE id = ? AND status = 'pending'",
        (decisions[action], note, g.user["id"], now, correction_id),
    )
    if claimed.rowcount != 1:
        db.rollback()
        flash("This correction has already been reviewed. No changes were made.", "error")
        return redirect(back, code=303)
    db.commit()
    flash(
        "Correction marked as reviewed. The catalog note was not changed automatically."
        if action == "reviewed"
        else "Correction rejected. The catalog note was not changed.",
        "success",
    )
    return redirect(back, code=303)
