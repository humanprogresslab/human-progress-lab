"""Typed discussion threads, comments, and upvotes."""
from __future__ import annotations

import secrets

from flask import Blueprint, abort, flash, g, make_response, redirect, render_template, request, url_for

from .db import THREAD_TYPE_LABELS, THREAD_TYPES, get_db, utcnow
from .rate_limit import enforce_rate_limit
from .review import enqueue_review
from .review_webhook import item_type_for_comment, item_type_for_thread, notify_pending_review
from .security import login_redirect, safe_next

DRAFT_COOKIE = "hpl_thread_draft"

bp = Blueprint("threads", __name__)

MAX_TITLE = 200
MAX_BODY = 20_000
MAX_COMMENT = 5_000


def _problems():
    # Imported lazily: app.problems imports helpers from this module.
    from . import problems
    return problems


def clean_url(value):
    return _problems().clean_url(value)


def resolve_problem_or_404(ref):
    return _problems().resolve_problem_or_404(ref)

THREAD_SELECT = """
SELECT t.*, u.handle AS author_handle, u.display_name AS author_name, u.role_type AS author_role,
       u.affiliation AS author_affiliation,
       EXISTS (SELECT 1 FROM reactions r WHERE r.target_type = 'thread' AND r.target_id = t.id
               AND r.reaction_type = 'upvote' AND r.user_id = ?) AS voted
FROM threads t JOIN users u ON u.id = t.user_id
"""


def fetch_threads(problem_id, thread_type="", sort="top", viewer_id=None):
    thread_type = thread_type if thread_type in THREAD_TYPES else ""
    sort = sort if sort in ("top", "new") else "top"
    sql = (
        THREAD_SELECT
        + " WHERE t.problem_id = ? AND t.deleted_at IS NULL"
        + " AND (t.review_status = 'published' OR t.user_id = ?)"
    )
    params: list = [viewer_id or -1, problem_id, viewer_id or -1]
    if thread_type:
        sql += " AND t.thread_type = ?"
        params.append(thread_type)
    # The author's own pending notes sit first so they are easy to find.
    sql += (
        " ORDER BY CASE WHEN t.review_status = 'pending' AND t.user_id = ? THEN 0 ELSE 1 END, "
        + ("t.score DESC, t.created_at DESC, t.id DESC" if sort == "top"
           else "t.created_at DESC, t.id DESC")
    )
    params.append(viewer_id or -1)
    return get_db().execute(sql, params).fetchall(), thread_type, sort


def thread_counts(problem_id, viewer_id=None):
    counts = {t: 0 for t in THREAD_TYPES}
    for r in get_db().execute(
        "SELECT thread_type, COUNT(*) AS c FROM threads "
        "WHERE problem_id = ? AND deleted_at IS NULL "
        "AND (review_status = 'published' OR (user_id = ? AND review_status IN ('pending', 'rejected'))) "
        "GROUP BY thread_type",
        (problem_id, viewer_id or -1),
    ):
        counts[r["thread_type"]] = r["c"]
    return counts, sum(counts.values())


def get_thread_or_404(problem_id, thread_id, viewer_id=None):
    row = get_db().execute(
        THREAD_SELECT + " WHERE t.id = ? AND t.problem_id = ? AND t.deleted_at IS NULL",
        (viewer_id or -1, thread_id, problem_id),
    ).fetchone()
    if row is None:
        abort(404)
    if row["review_status"] != "published" and row["user_id"] != (viewer_id or -1):
        abort(404)
    return row


def problem_url(problem, **kw):
    slug = None
    try:
        slug = problem["slug"]
    except (KeyError, IndexError, TypeError):
        slug = None
    return url_for("main.problem_detail", problem_ref=slug or problem["id"], **kw)


def validate_thread(form):
    data = {
        "thread_type": (form.get("thread_type") or "discussion").strip(),
        "title": (form.get("title") or "").strip(),
        "body": (form.get("body") or "").strip(),
    }
    errors = []
    if data["thread_type"] not in THREAD_TYPES:
        errors.append("Choose a valid thread type.")
    if not data["title"]:
        errors.append("Thread title is required.")
    elif len(data["title"]) > MAX_TITLE:
        errors.append(f"Thread title must be {MAX_TITLE} characters or fewer.")
    if not data["body"]:
        errors.append("Thread body is required.")
    elif len(data["body"]) > MAX_BODY:
        errors.append("Thread body is too long.")
    url, err = clean_url(form.get("source_url"))
    if err:
        errors.append(err)
    data["source_url"] = url
    return data, errors


def _draft_token():
    return (request.cookies.get(DRAFT_COOKIE) or "").strip()


def load_thread_draft(problem_id):
    token = _draft_token()
    if not token:
        return None
    row = get_db().execute(
        "SELECT * FROM thread_drafts WHERE token = ? AND problem_id = ?",
        (token, problem_id),
    ).fetchone()
    return dict(row) if row else None


def save_thread_draft(problem_id, form, country=""):
    token = _draft_token() or secrets.token_urlsafe(24)
    db = get_db()
    db.execute("DELETE FROM thread_drafts WHERE token = ?", (token,))
    db.execute(
        "INSERT INTO thread_drafts (token, problem_id, thread_type, title, body, source_url, "
        "open_call_id, ai_task, country, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            token, problem_id,
            (form.get("thread_type") or "").strip(),
            (form.get("title") or "").strip(),
            (form.get("body") or "").strip(),
            (form.get("source_url") or "").strip(),
            (form.get("open_call_id") or "").strip(),
            (form.get("ai_task") or "").strip(),
            (country or form.get("country") or "").strip()[:80],
            utcnow(),
        ),
    )
    db.commit()
    return token


def clear_thread_draft():
    token = _draft_token()
    if token:
        db = get_db()
        db.execute("DELETE FROM thread_drafts WHERE token = ?", (token,))
        db.commit()


def _with_draft_cookie(response, token):
    response.set_cookie(
        DRAFT_COOKIE, token, max_age=7 * 24 * 60 * 60, httponly=True, samesite="Lax",
        secure=request.is_secure,
    )
    return response


@bp.post("/problems/<problem_ref>/threads")
def create_thread(problem_ref):
    problem = resolve_problem_or_404(problem_ref)
    if g.user is None:
        data, errors = validate_thread(request.form)
        token = save_thread_draft(problem["id"], request.form, request.form.get("country"))
        nxt_kw = {"_anchor": "new-thread"}
        country = (request.form.get("country") or "").strip()
        if country:
            nxt_kw["country"] = country
        call_id = (request.form.get("open_call_id") or "").strip()
        if call_id.isdigit():
            nxt_kw["question_id"] = int(call_id)
        ai_task = (request.form.get("ai_task") or "").strip()
        if ai_task:
            nxt_kw["ai_task"] = ai_task
        nxt = problem_url(problem, **nxt_kw)
        if errors:
            for e in errors:
                flash(e, "error")
            response = make_response(redirect(nxt))
            return _with_draft_cookie(response, token)
        from flask import session as flask_session
        flask_session["show_signin_panel"] = True
        flask_session["draft_waiting"] = True
        join = "&" if "?" in nxt else "?"
        if "signin=1" not in nxt:
            nxt = nxt + join + "signin=1"
        response = make_response(redirect(nxt))
        return _with_draft_cookie(response, token)
    limited = enforce_rate_limit("write")
    if limited is not None:
        return limited
    from .open_calls import resolve_call_for_thread

    db = get_db()
    data, errors = validate_thread(request.form)
    call_id, call_error = resolve_call_for_thread(db, problem["id"], request.form.get("open_call_id"))
    if call_error:
        errors.append(call_error)
    if errors:
        for e in errors:
            flash(e, "error")
        if call_id:
            return redirect(problem_url(problem, call_id=call_id, _anchor="new-thread"))
        raw = (request.form.get("open_call_id") or "").strip()
        if raw.isdigit() and not call_error:
            return redirect(problem_url(problem, call_id=int(raw), _anchor="new-thread"))
        return redirect(problem_url(problem, _anchor="new-thread"))
    now = utcnow()
    cur = db.execute(
        "INSERT INTO threads (problem_id, user_id, thread_type, title, body, source_url, created_at, updated_at, "
        "review_status, open_call_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)",
        (problem["id"], g.user["id"], data["thread_type"], data["title"], data["body"], data["source_url"], now, now, call_id),
    )
    thread_id = cur.lastrowid
    review_id = enqueue_review(db, "thread", thread_id, now)
    db.commit()
    notify_pending_review(review_id, item_type_for_thread(call_id), now)
    clear_thread_draft()
    response = make_response(redirect(problem_url(problem, posted=1, thread=thread_id, _anchor="discussions")))
    response.delete_cookie(DRAFT_COOKIE)
    return response


@bp.get("/problems/<problem_ref>/threads/<int:thread_id>")
def thread_detail(problem_ref, thread_id):
    problem = resolve_problem_or_404(problem_ref)
    viewer = g.user["id"] if g.user else None
    thread = get_thread_or_404(problem["id"], thread_id, viewer)
    rows = get_db().execute(
        """
        SELECT c.*, u.handle AS author_handle, u.display_name AS author_name, u.role_type AS author_role
        FROM comments c JOIN users u ON u.id = c.user_id
        WHERE c.thread_id = ? AND c.deleted_at IS NULL
          AND (c.review_status = 'published' OR c.user_id = ?)
        ORDER BY c.created_at ASC, c.id ASC
        """,
        (thread_id, viewer or -1),
    ).fetchall()
    top = [dict(c, replies=[]) for c in rows if c["parent_id"] is None]
    by_id = {c["id"]: c for c in top}
    for c in rows:
        if c["parent_id"] is not None:
            # One level of replies: replies to replies attach to the top-level ancestor's thread root.
            parent = by_id.get(c["parent_id"])
            (parent["replies"] if parent else top).append(dict(c, replies=[]))
    return render_template(
        "thread_detail.html", problem=problem, thread=thread, comments=top,
        comment_total=len(rows), type_labels=THREAD_TYPE_LABELS,
    )


@bp.post("/problems/<problem_ref>/threads/<int:thread_id>/comments")
def add_comment(problem_ref, thread_id):
    problem = resolve_problem_or_404(problem_ref)
    viewer = g.user["id"] if g.user else None
    thread = get_thread_or_404(problem["id"], thread_id, viewer)
    dest = url_for("threads.thread_detail", problem_ref=problem["id"], thread_id=thread_id, _anchor="comments")
    if thread["review_status"] != "published":
        abort(404)
    if g.user is None:
        return login_redirect("Log in or create an account to comment.")
    limited = enforce_rate_limit("write")
    if limited is not None:
        return limited
    body = (request.form.get("body") or "").strip()
    parent_id = request.form.get("parent_id", type=int)
    db = get_db()
    if parent_id is not None:
        parent = db.execute(
            "SELECT id, parent_id FROM comments WHERE id = ? AND thread_id = ? AND deleted_at IS NULL "
            "AND (review_status = 'published' OR user_id = ?)",
            (parent_id, thread_id, g.user["id"]),
        ).fetchone()
        if parent is None:
            abort(404)
        if parent["parent_id"] is not None:
            parent_id = parent["parent_id"]  # keep replies one level deep
    if not body:
        flash("Comment cannot be empty.", "error")
        return redirect(dest)
    if len(body) > MAX_COMMENT:
        flash("Comment is too long.", "error")
        return redirect(dest)
    now = utcnow()
    cur = db.execute(
        "INSERT INTO comments (thread_id, user_id, parent_id, body, created_at, updated_at, review_status) "
        "VALUES (?, ?, ?, ?, ?, ?, 'pending')",
        (thread["id"], g.user["id"], parent_id, body, now, now),
    )
    comment_id = cur.lastrowid
    review_id = enqueue_review(db, "comment", comment_id, now)
    db.commit()
    notify_pending_review(review_id, item_type_for_comment(parent_id), now)
    flash("Thanks. A reviewer checks comments before they appear.", "success")
    return redirect(dest)


@bp.post("/problems/<problem_ref>/threads/<int:thread_id>/upvote")
def toggle_upvote(problem_ref, thread_id):
    problem = resolve_problem_or_404(problem_ref)
    thread = get_thread_or_404(problem["id"], thread_id, g.user["id"] if g.user else None)
    if thread["review_status"] != "published":
        abort(404)
    if g.user is None:
        return login_redirect("Log in to upvote threads.")
    limited = enforce_rate_limit("write")
    if limited is not None:
        return limited
    db = get_db()
    existing = db.execute(
        "SELECT id FROM reactions WHERE user_id = ? AND target_type = 'thread' AND target_id = ? AND reaction_type = 'upvote'",
        (g.user["id"], thread_id),
    ).fetchone()
    if existing:
        db.execute("DELETE FROM reactions WHERE id = ?", (existing["id"],))
    else:
        db.execute(
            "INSERT OR IGNORE INTO reactions (user_id, target_type, target_id, reaction_type, created_at) "
            "VALUES (?, 'thread', ?, 'upvote', ?)",
            (g.user["id"], thread_id, utcnow()),
        )
    db.execute(
        "UPDATE threads SET score = (SELECT COUNT(*) FROM reactions WHERE target_type = 'thread' AND target_id = ? "
        "AND reaction_type = 'upvote') WHERE id = ?",
        (thread_id, thread_id),
    )
    db.commit()
    fallback = url_for("threads.thread_detail", problem_ref=problem["id"], thread_id=thread_id)
    return redirect(safe_next(request.form.get("next"), fallback))


@bp.app_template_filter("thread_label")
def thread_label(value):
    return THREAD_TYPE_LABELS.get(value, value)
