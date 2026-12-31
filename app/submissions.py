"""Public problem suggestions and the curator-only review queue."""
from __future__ import annotations

import json
import re
import secrets
from functools import wraps
from urllib.parse import urlparse

from flask import (
    Blueprint, abort, current_app, flash, g, make_response, redirect,
    render_template, request, url_for,
)

from .auth import EMAIL_RE
from .db import PRIORITIES, STATUSES, IntegrityError, get_db, utcnow
from .problems import MAX_TITLE, clean_url, insert_problem, validate_problem
from .rate_limit import enforce_rate_limit
from .security import can_curate, login_redirect

bp = Blueprint("submissions", __name__)

DOMAINS = [
    "Biosecurity", "Climate", "Education", "Energy", "Food",
    "Health", "Infrastructure", "Materials", "Robotics", "Water & Sanitation",
]
REVIEW_STATUSES = ["pending", "approved", "rejected", "duplicate"]
MAX_WHY = 5000
MAX_SOURCES = 5
MAX_NAME = 80
MAX_REVIEW_NOTE = 1000
PAGE_SIZE = 20
KEY_RE = re.compile(r"^[A-Za-z0-9_-]{20,64}$")
STOPWORDS = {
    "the", "and", "for", "with", "from", "that", "this", "into", "are", "not",
    "more", "less", "how", "can", "our", "all", "its", "their", "than",
}


def reviewer_required(view):
    """Same curator permissions as the existing problem creation and editing routes."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        if g.get("user") is None:
            if request.method in ("GET", "HEAD"):
                return login_redirect("Log in to review problem suggestions.")
            abort(403, description="Only Human Progress Lab curators can review problem suggestions.")
        if not can_curate():
            abort(403, description="Only Human Progress Lab curators can review problem suggestions.")
        return view(*args, **kwargs)
    return wrapper


@bp.after_request
def private_review_response(response):
    if request.endpoint in (
        "submissions.review_queue", "submissions.review", "corrections.review_correction",
    ):
        response.headers["Cache-Control"] = "private, no-store"
        response.headers["X-Robots-Tag"] = "noindex, nofollow"
    return response


def _text(form, field: str) -> str:
    return (form.get(field) or "").replace("\r\n", "\n").replace("\r", "\n").strip()


def _has_bad_controls(value: str, multiline: bool = False) -> bool:
    allowed = {"\n", "\t"} if multiline else set()
    return any((ord(ch) < 32 and ch not in allowed) or ord(ch) == 127 for ch in value)


def validate_source(value: str):
    if any(ch.isspace() or ord(ch) < 32 or ord(ch) == 127 for ch in value) or "\\" in value:
        return None, "Each source link must be a valid http:// or https:// URL."
    try:
        url, err = clean_url(value)
        if err:
            return None, err
        parsed = urlparse(url or "")
        if not parsed.hostname or parsed.username or parsed.password:
            return None, "Each source link must be a valid http:// or https:// URL."
        parsed.port  # Raises ValueError for an invalid port.
    except ValueError:
        return None, "Each source link must be a valid http:// or https:// URL."
    return url, None


def validate_submission(form):
    data = {
        "title": _text(form, "title"),
        "why_it_matters": _text(form, "why_it_matters"),
        "domain": _text(form, "domain"),
        "source_links": _text(form, "source_links"),
        "name": _text(form, "name"),
        "email": _text(form, "email"),
    }
    errors = []
    if not data["title"]:
        errors.append("Problem title is required.")
    elif len(data["title"]) > MAX_TITLE:
        errors.append(f"Problem title must be {MAX_TITLE} characters or fewer.")
    if not data["why_it_matters"]:
        errors.append("Tell us why this problem matters.")
    elif len(data["why_it_matters"]) > MAX_WHY:
        errors.append(f"Why it matters must be {MAX_WHY} characters or fewer.")
    if data["domain"] not in DOMAINS:
        errors.append("Choose one of the listed domains.")
    if len(data["name"]) > MAX_NAME:
        errors.append(f"Name must be {MAX_NAME} characters or fewer.")
    if data["email"] and (len(data["email"]) > 254 or not EMAIL_RE.match(data["email"])):
        errors.append("Enter a valid email address or leave it blank.")

    for field, label in (("title", "Problem title"), ("name", "Name"), ("email", "Email")):
        if _has_bad_controls(data[field]):
            errors.append(f"{label} contains unsupported characters.")
    if _has_bad_controls(data["why_it_matters"], multiline=True):
        errors.append("Why it matters contains unsupported characters.")

    sources = []
    raw_sources = [line.strip() for line in data["source_links"].split("\n") if line.strip()]
    if len(raw_sources) > MAX_SOURCES:
        errors.append(f"Add no more than {MAX_SOURCES} source links.")
    else:
        for raw in raw_sources:
            url, err = validate_source(raw)
            if err:
                if err not in errors:
                    errors.append(err)
            elif url and url not in sources:
                sources.append(url)
    return data, sources, errors


def _render_form(data=None, errors=None, status=200, key=None):
    if data is None:
        domain = request.args.get("domain", "")
        data = {"domain": domain if domain in DOMAINS else ""}
        country = (request.args.get("country") or "").strip()[:80]
        problem = (request.args.get("problem") or "").strip()[:200]
        if country or problem:
            bits = []
            if problem:
                bits.append("Source for " + problem.replace("-", " "))
            if country:
                bits.append("in " + country)
            data["title"] = " ".join(bits)[:200]
            data["why_it_matters"] = (
                "I know a source for this country that the map does not show yet."
                if country else ""
            )
    if not key or not KEY_RE.match(key):
        key = secrets.token_urlsafe(24)
    return render_template(
        "suggest_problem.html", form=data, errors=errors or [], domains=DOMAINS,
        submission_key=key, max_why=MAX_WHY, max_sources=MAX_SOURCES,
    ), status


@bp.route("/suggest", methods=["GET", "POST"])
def suggest():
    if request.method == "GET":
        return _render_form()

    # Bots that fill the hidden field get the same confirmation, but nothing is stored.
    if (request.form.get("contact_website") or "").strip():
        return redirect(url_for("submissions.thanks"), code=303)

    key = (request.form.get("submission_key") or "").strip()
    if key and not KEY_RE.match(key):
        key = ""
    data, sources, errors = validate_submission(request.form)
    if errors:
        return _render_form(data, errors, 400, key)

    db = get_db()
    if key and db.execute(
        "SELECT 1 FROM problem_submissions WHERE submission_key = ?", (key,)
    ).fetchone():
        return redirect(url_for("submissions.thanks"), code=303)

    limited = enforce_rate_limit("suggest")
    if limited is not None:
        body, status = _render_form(
            data,
            ["You've sent several suggestions recently. Please wait before sending another. Your text is still here."],
            429, key,
        )
        response = make_response(body, status)
        response.headers["Retry-After"] = limited[2]["Retry-After"]
        return response

    try:
        db.execute(
            "INSERT INTO problem_submissions "
            "(title, why_it_matters, domain, source_links, submitter_name, submitter_email, "
            "submission_key, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?)",
            (data["title"], data["why_it_matters"], data["domain"], json.dumps(sources),
             data["name"] or None, data["email"] or None, key or None, utcnow()),
        )
        db.commit()
    except IntegrityError:
        db.rollback()
        if key and db.execute(
            "SELECT 1 FROM problem_submissions WHERE submission_key = ?", (key,)
        ).fetchone():
            return redirect(url_for("submissions.thanks"), code=303)
        raise
    return redirect(url_for("submissions.thanks"), code=303)


@bp.get("/suggest/thanks")
def thanks():
    return render_template("suggest_problem_thanks.html")


def _words(value: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", (value or "").lower()) if len(w) > 2 and w not in STOPWORDS}


def _similar(title: str, problems) -> list:
    words = _words(title)
    scored = []
    for p in problems:
        other = _words(p["title"])
        shared = words & other
        if title.strip().lower() == p["title"].strip().lower():
            score = 100
        elif shared:
            score = len(shared) / max(1, min(len(words), len(other)))
            if len(shared) < 2 and score < 1:
                continue
        else:
            continue
        scored.append((score, p))
    scored.sort(key=lambda item: (-item[0], item[1]["title"].lower()))
    return [p for _, p in scored[:3]]


def _check_id(value: int) -> int:
    if value < 1 or value > 2147483647:
        abort(404)
    return value


@bp.get("/admin/submissions")
@reviewer_required
def review_queue():
    db = get_db()
    status = request.args.get("status", "pending")
    if status not in REVIEW_STATUSES:
        status = "pending"
    counts = {s: 0 for s in REVIEW_STATUSES}
    for row in db.execute("SELECT status, COUNT(*) AS c FROM problem_submissions GROUP BY status").fetchall():
        counts[row["status"]] = row["c"]
    pages = max(1, (counts[status] + PAGE_SIZE - 1) // PAGE_SIZE)
    page = request.args.get("page", default=1, type=int) or 1
    page = min(max(page, 1), pages)
    order = "s.created_at ASC, s.id ASC" if status == "pending" else "s.reviewed_at DESC, s.id DESC"
    rows = db.execute(
        f"""
        SELECT s.*, u.handle AS reviewer_handle,
               ap.title AS approved_title, ap.slug AS approved_slug,
               dp.title AS duplicate_title, dp.slug AS duplicate_slug
        FROM problem_submissions s
        LEFT JOIN users u ON u.id = s.reviewed_by
        LEFT JOIN problems ap ON ap.id = s.approved_problem_id
        LEFT JOIN problems dp ON dp.id = s.duplicate_of_id
        WHERE s.status = ?
        ORDER BY {order}
        LIMIT ? OFFSET ?
        """,
        (status, PAGE_SIZE, (page - 1) * PAGE_SIZE),
    ).fetchall()
    problems = []
    if status == "pending" and rows:
        problems = [
            dict(p) for p in db.execute(
                "SELECT id, title, slug, domain FROM problems ORDER BY LOWER(title), id"
            ).fetchall()
        ]
    submissions = []
    for row in rows:
        item = dict(row)
        item["sources"] = json.loads(item["source_links"] or "[]")
        item["similar"] = _similar(item["title"], problems) if status == "pending" else []
        submissions.append(item)
    from .corrections import REVIEW_STATUSES as CORRECTION_STATUSES, load_corrections
    correction_status = request.args.get("correction_status", "pending")
    if correction_status not in CORRECTION_STATUSES:
        correction_status = "pending"
    correction_page = request.args.get("correction_page", default=1, type=int) or 1
    corrections, correction_counts, correction_page, correction_pages, correction_status = load_corrections(
        db, correction_status, correction_page
    )
    return render_template(
        "admin_submissions.html", submissions=submissions, status=status, counts=counts,
        page=page, pages=pages, problems=problems, domains=DOMAINS,
        statuses=STATUSES, priorities=PRIORITIES,
        corrections=corrections, correction_status=correction_status,
        correction_counts=correction_counts, correction_page=correction_page,
        correction_pages=correction_pages, correction_statuses=CORRECTION_STATUSES,
    )


@bp.post("/admin/submissions/<int:submission_id>/review")
@reviewer_required
def review(submission_id: int):
    _check_id(submission_id)
    db = get_db()
    sub = db.execute("SELECT * FROM problem_submissions WHERE id = ?", (submission_id,)).fetchone()
    if sub is None:
        abort(404)
    back = url_for("submissions.review_queue")
    if sub["status"] != "pending":
        flash("This suggestion has already been reviewed. No changes were made.", "error")
        return redirect(back, code=303)

    action = (request.form.get("action") or "").strip()
    decisions = {"approve": "approved", "reject": "rejected", "duplicate": "duplicate"}
    if action not in decisions:
        abort(400, description="Choose approve, reject, or mark as duplicate.")
    decision = decisions[action]
    note = _text(request.form, "review_note")
    if len(note) > MAX_REVIEW_NOTE or _has_bad_controls(note, multiline=True):
        flash(f"Review note must be {MAX_REVIEW_NOTE} characters or fewer and contain only supported characters.", "error")
        return redirect(back, code=303)

    problem_data = None
    duplicate_id = None
    if action == "approve":
        fields = {
            "title": sub["title"],
            "description": sub["why_it_matters"],
            "domain": sub["domain"],
            "status": "Open",
            "priority": "Medium",
        }
        for field in fields:
            if field in request.form:
                fields[field] = _text(request.form, field)
        problem_data, errors = validate_problem(fields)
        if fields["domain"] not in DOMAINS:
            errors.append("Choose one of the listed domains.")
        if _has_bad_controls(fields["title"]) or _has_bad_controls(fields["description"], multiline=True):
            errors.append("The problem contains unsupported characters.")
        if errors:
            for e in errors:
                flash(e, "error")
            return redirect(back, code=303)
    elif action == "duplicate":
        raw = (request.form.get("duplicate_of_id") or "").strip()
        if raw.isascii() and raw.isdigit() and len(raw) <= 10:
            candidate = int(raw)
            if 1 <= candidate <= 2147483647:
                target = db.execute("SELECT id FROM problems WHERE id = ?", (candidate,)).fetchone()
                if target is not None:
                    duplicate_id = target["id"]
        if duplicate_id is None:
            flash("Choose an existing catalog problem to mark this suggestion as a duplicate.", "error")
            return redirect(back, code=303)

    now = utcnow()
    try:
        # Claim the pending row first. The conditional update locks it on both
        # SQLite and Postgres, so concurrent reviews cannot publish twice.
        claimed = db.execute(
            "UPDATE problem_submissions SET status = ?, review_note = ?, reviewed_by = ?, "
            "reviewed_at = ?, duplicate_of_id = ? WHERE id = ? AND status = 'pending'",
            (decision, note, g.user["id"], now, duplicate_id, submission_id),
        )
        if claimed.rowcount != 1:
            db.rollback()
            flash("This suggestion has already been reviewed. No changes were made.", "error")
            return redirect(back, code=303)

        if action == "approve":
            problem_id = insert_problem(db, problem_data)
            if request.form.get("publish_sources", "yes") != "no":
                for i, source in enumerate(json.loads(sub["source_links"] or "[]"), start=1):
                    url, err = validate_source(source)
                    if err or not url:
                        continue
                    host = urlparse(url).hostname or "source"
                    db.execute(
                        "INSERT INTO research_notes (problem_id, title, note_type, content, source_url, "
                        "author, created_at, updated_at) VALUES (?, ?, 'Research Note', '', ?, NULL, ?, ?)",
                        (problem_id, f"Source {i}: {host}"[:200], url, now, now),
                    )
            db.execute(
                "UPDATE problem_submissions SET approved_problem_id = ? WHERE id = ?",
                (problem_id, submission_id),
            )
        db.commit()
    except Exception:
        db.rollback()
        current_app.logger.exception("Could not review problem submission %s", submission_id)
        flash("The review could not be saved. The suggestion is still pending; please try again.", "error")
        return redirect(back, code=303)

    messages = {
        "approve": "Suggestion approved and added to the catalog.",
        "reject": "Suggestion rejected. It was not added to the catalog.",
        "duplicate": "Suggestion marked as a duplicate. No new catalog problem was created.",
    }
    flash(messages[action], "success")
    return redirect(back, code=303)
