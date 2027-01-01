"""Review queue for community notes, answers, and comments.

New community text is stored as pending and stays hidden until a curator
approves it. Existing rows default to published.
"""
from __future__ import annotations

import hmac
import re

from flask import (
    Blueprint, abort, current_app, flash, g, jsonify, redirect, render_template,
    request, url_for,
)

from .db import get_db, utcnow
from .rate_limit import enforce_rate_limit

bp = Blueprint("review", __name__)

PENDING_MESSAGE = "Thanks. A reviewer checks notes before they appear. Usually within a few hours."
MAX_REASON = 200
MAX_REVIEWER = 80
MAX_API_BODY = 4096
REVIEWER_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._@+-]{0,79}$")
API_ENDPOINTS = {"review.api_pending", "review.api_approve", "review.api_reject"}


def enqueue_review(db, item_type: str, item_id: int, created_at: str) -> int:
    cur = db.execute(
        "INSERT INTO community_reviews (item_type, item_id, status, created_at) "
        "VALUES (?, ?, 'pending', ?)",
        (item_type, item_id, created_at),
    )
    return cur.lastrowid


def _clean_reason(value: str) -> str:
    text = (value or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    text = " ".join(text.split())
    return text[:MAX_REASON]


def _actor_for_user() -> str:
    user = g.get("user")
    handle = (user["handle"] if user is not None else "") or ""
    return handle.strip().lstrip("@") or "unknown"


def decide(review_id: int, action: str, actor: str, reason: str = "") -> tuple[bool, str]:
    """Approve or reject one pending item. Returns (ok, message)."""
    if action not in ("approve", "reject"):
        return False, "Choose approve or reject."
    db = get_db()
    row = db.execute("SELECT * FROM community_reviews WHERE id = ?", (review_id,)).fetchone()
    if row is None:
        return False, "That item was not found."
    if row["status"] != "pending":
        return False, "This item has already been reviewed. No changes were made."
    if action == "reject" and not _clean_reason(reason):
        return False, "Add a reason so the author knows what to change."
    if action == "approve" and row["item_type"] == "comment":
        parent = db.execute(
            "SELECT t.review_status FROM comments c JOIN threads t ON t.id = c.thread_id WHERE c.id = ?",
            (row["item_id"],),
        ).fetchone()
        if parent is None or parent["review_status"] != "published":
            return False, "This comment stays hidden until its thread is approved."

    reason = _clean_reason(reason) if action == "reject" else ""
    now = utcnow()
    new_status = "approved" if action == "approve" else "rejected"
    item_status = "published" if action == "approve" else "rejected"
    claimed = db.execute(
        "UPDATE community_reviews SET status = ?, reason = ?, reviewed_by_actor = ?, reviewed_at = ? "
        "WHERE id = ? AND status = 'pending'",
        (new_status, reason, actor, now, review_id),
    )
    if claimed.rowcount != 1:
        db.rollback()
        return False, "This item has already been reviewed. No changes were made."

    if row["item_type"] == "thread":
        table = "threads"
    elif row["item_type"] == "comment":
        table = "comments"
    else:
        db.rollback()
        return False, "That item was not found."
    db.execute(
        f"UPDATE {table} SET review_status = ?, review_reason = ?, reviewed_by_actor = ?, reviewed_at = ? "
        "WHERE id = ?",
        (item_status, reason, actor, now, row["item_id"]),
    )
    if action == "approve" and row["item_type"] == "thread":
        thread = db.execute(
            "SELECT problem_id, open_call_id, user_id FROM threads WHERE id = ?",
            (row["item_id"],),
        ).fetchone()
        if thread is not None:
            db.execute("UPDATE problems SET updated_at = ? WHERE id = ?", (now, thread["problem_id"]))
            if thread["open_call_id"]:
                from .open_calls import mark_call_answered
                mark_call_answered(
                    db, thread["open_call_id"], thread["problem_id"], row["item_id"], thread["user_id"]
                )
    if action == "approve" and row["item_type"] == "comment":
        comment = db.execute("SELECT thread_id FROM comments WHERE id = ?", (row["item_id"],)).fetchone()
        if comment is not None:
            db.execute(
                "UPDATE threads SET comment_count = ("
                "SELECT COUNT(*) FROM comments WHERE thread_id = ? AND deleted_at IS NULL "
                "AND review_status = 'published'"
                "), updated_at = ? WHERE id = ?",
                (comment["thread_id"], now, comment["thread_id"]),
            )
    db.execute(
        "INSERT INTO review_audit (review_id, item_type, item_id, action, actor, reason, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (review_id, row["item_type"], row["item_id"], action, actor, reason, now),
    )
    db.commit()
    if action == "approve":
        return True, "Approved. The note is now public."
    return True, "Rejected. The author can see the reason."


def _pending_items(db):
    threads = db.execute(
        """
        SELECT r.id AS review_id, r.created_at, t.id AS item_id, t.title, t.body, t.source_url,
               t.thread_type, t.open_call_id, p.slug AS problem_slug, p.title AS problem_title,
               u.display_name AS author_name, u.handle AS author_handle, u.role_type AS author_role
        FROM community_reviews r
        JOIN threads t ON t.id = r.item_id
        JOIN problems p ON p.id = t.problem_id
        JOIN users u ON u.id = t.user_id
        WHERE r.item_type = 'thread' AND r.status = 'pending' AND t.deleted_at IS NULL
        """
    ).fetchall()
    comments = db.execute(
        """
        SELECT r.id AS review_id, r.created_at, c.id AS item_id, c.body, c.parent_id,
               t.title AS thread_title, p.slug AS problem_slug, p.title AS problem_title,
               u.display_name AS author_name, u.handle AS author_handle, u.role_type AS author_role
        FROM community_reviews r
        JOIN comments c ON c.id = r.item_id
        JOIN threads t ON t.id = c.thread_id
        JOIN problems p ON p.id = t.problem_id
        JOIN users u ON u.id = c.user_id
        WHERE r.item_type = 'comment' AND r.status = 'pending' AND c.deleted_at IS NULL
        """
    ).fetchall()
    items = []
    for row in threads:
        kind = "answer" if row["open_call_id"] else "note"
        items.append({
            "review_id": row["review_id"],
            "type": kind,
            "item_id": row["item_id"],
            "problem_slug": row["problem_slug"] or "",
            "problem_title": row["problem_title"],
            "author_name": row["author_name"],
            "author_handle": row["author_handle"],
            "author_role": row["author_role"],
            "title": row["title"],
            "body": row["body"],
            "source_url": row["source_url"] or "",
            "created_at": row["created_at"],
        })
    for row in comments:
        items.append({
            "review_id": row["review_id"],
            "type": "reply" if row["parent_id"] else "comment",
            "item_id": row["item_id"],
            "problem_slug": row["problem_slug"] or "",
            "problem_title": row["problem_title"],
            "author_name": row["author_name"],
            "author_handle": row["author_handle"],
            "author_role": row["author_role"],
            "title": row["thread_title"],
            "body": row["body"],
            "source_url": "",
            "created_at": row["created_at"],
        })
    items.sort(key=lambda item: (item["created_at"], item["review_id"]))
    return items


def _reviewed_items(db, status: str):
    rows = db.execute(
        """
        SELECT r.*,
               CASE WHEN r.item_type = 'thread' THEN t.title ELSE ct.title END AS title,
               CASE WHEN r.item_type = 'thread' THEN t.body ELSE c.body END AS body,
               CASE WHEN r.item_type = 'thread' THEN t.source_url ELSE NULL END AS source_url,
               CASE WHEN r.item_type = 'thread' THEN t.open_call_id ELSE NULL END AS open_call_id,
               CASE WHEN r.item_type = 'comment' THEN c.parent_id ELSE NULL END AS parent_id,
               p.title AS problem_title, p.slug AS problem_slug,
               u.display_name AS author_name, u.role_type AS author_role
        FROM community_reviews r
        LEFT JOIN threads t ON r.item_type = 'thread' AND t.id = r.item_id
        LEFT JOIN comments c ON r.item_type = 'comment' AND c.id = r.item_id
        LEFT JOIN threads ct ON c.thread_id = ct.id
        LEFT JOIN problems p ON p.id = COALESCE(t.problem_id, ct.problem_id)
        LEFT JOIN users u ON u.id = COALESCE(t.user_id, c.user_id)
        WHERE r.status = ?
        ORDER BY r.reviewed_at DESC, r.id DESC
        LIMIT 50
        """,
        (status,),
    ).fetchall()
    items = []
    for row in rows:
        item = dict(row)
        if item["item_type"] == "thread":
            item["type"] = "answer" if item.get("open_call_id") else "note"
        elif item.get("parent_id"):
            item["type"] = "reply"
        else:
            item["type"] = "comment"
        items.append(item)
    return items


@bp.after_request
def private_review_response(response):
    if request.endpoint in ("review.queue", "review.decide_form"):
        response.headers["Cache-Control"] = "private, no-store"
        response.headers["X-Robots-Tag"] = "noindex, nofollow"
    return response


def _reviewer_required(view):
    from functools import wraps

    @wraps(view)
    def wrapper(*args, **kwargs):
        from .submissions import reviewer_required
        return reviewer_required(view)(*args, **kwargs)

    return wrapper


@bp.get("/admin/notes")
@_reviewer_required
def queue():
    db = get_db()
    status = request.args.get("status", "pending")
    if status not in ("pending", "approved", "rejected"):
        status = "pending"
    pending = _pending_items(db) if status == "pending" else []
    reviewed = [] if status == "pending" else _reviewed_items(db, status)
    counts = {"pending": 0, "approved": 0, "rejected": 0}
    for row in db.execute("SELECT status, COUNT(*) AS c FROM community_reviews GROUP BY status"):
        if row["status"] in counts:
            counts[row["status"]] = row["c"]
    return render_template(
        "admin_notes.html",
        status=status,
        pending=pending,
        reviewed=reviewed,
        counts=counts,
        reason_error_id=None,
        reason_draft="",
    )


@bp.post("/admin/notes/<int:review_id>/review")
@_reviewer_required
def decide_form(review_id: int):
    action = (request.form.get("action") or "").strip()
    reason = request.form.get("reason") or ""
    if action == "reject" and not _clean_reason(reason):
        db = get_db()
        pending = _pending_items(db)
        counts = {"pending": 0, "approved": 0, "rejected": 0}
        for row in db.execute("SELECT status, COUNT(*) AS c FROM community_reviews GROUP BY status"):
            if row["status"] in counts:
                counts[row["status"]] = row["c"]
        return render_template(
            "admin_notes.html",
            status="pending",
            pending=pending,
            reviewed=[],
            counts=counts,
            reason_error_id=review_id,
            reason_draft=reason,
        ), 400
    ok, message = decide(review_id, action, _actor_for_user(), reason)
    flash(message, "success" if ok else "error")
    return redirect(url_for("review.queue"), code=303)


def _configured_token() -> str:
    return str(current_app.config.get("REVIEW_API_TOKEN") or "").strip()


def _provided_token() -> str:
    auth = request.headers.get("Authorization") or ""
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return ""


def _tokens_match(provided: str, expected: str) -> bool:
    if not provided or not expected:
        return False
    provided_b = provided.encode()
    expected_b = expected.encode()
    if len(provided_b) != len(expected_b):
        hmac.compare_digest(expected_b, expected_b)
        return False
    return hmac.compare_digest(provided_b, expected_b)


def _api_guard():
    expected = _configured_token()
    if not expected:
        return jsonify({"error": "Review API is disabled."}), 503
    if not _tokens_match(_provided_token(), expected):
        return jsonify({"error": "Unauthorized."}), 401
    limited = enforce_rate_limit("review_api")
    if limited is not None:
        return limited
    return None


def _api_json():
    length = request.content_length
    if length is not None and length > MAX_API_BODY:
        return None, (jsonify({"error": "Payload too large."}), 413)
    raw = request.get_data(cache=True) or b""
    if len(raw) > MAX_API_BODY:
        return None, (jsonify({"error": "Payload too large."}), 413)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, (jsonify({"error": "Send a JSON object."}), 400)
    return data, None


def _api_actor(reviewer: str) -> str | None:
    name = (reviewer or "").strip()
    if not name or len(name) > MAX_REVIEWER or not REVIEWER_RE.match(name):
        return None
    return f"api:{name}"


@bp.get("/api/review/pending")
def api_pending():
    blocked = _api_guard()
    if blocked is not None:
        return blocked
    items = _pending_items(get_db())
    payload = []
    for item in items:
        payload.append({
            "id": item["review_id"],
            "type": item["type"],
            "problem_slug": item["problem_slug"],
            "problem_title": item["problem_title"],
            "author_display_name": item["author_name"],
            "title": item["title"],
            "body": item["body"],
            "source_url": item["source_url"],
            "created_at": item["created_at"],
        })
    return jsonify({"count": len(payload), "items": payload})


@bp.post("/api/review/<int:review_id>/approve")
def api_approve(review_id: int):
    blocked = _api_guard()
    if blocked is not None:
        return blocked
    data, error = _api_json()
    if error is not None:
        return error
    actor = _api_actor(str(data.get("reviewer") or ""))
    if actor is None:
        return jsonify({"error": "reviewer is required."}), 400
    ok, message = decide(review_id, "approve", actor)
    if not ok:
        status = 404 if "not found" in message else 409
        return jsonify({"error": message}), status
    return jsonify({"ok": True, "id": review_id, "status": "approved"})


@bp.post("/api/review/<int:review_id>/reject")
def api_reject(review_id: int):
    blocked = _api_guard()
    if blocked is not None:
        return blocked
    data, error = _api_json()
    if error is not None:
        return error
    actor = _api_actor(str(data.get("reviewer") or ""))
    if actor is None:
        return jsonify({"error": "reviewer is required."}), 400
    reason = data.get("reason") or ""
    if not isinstance(reason, str):
        return jsonify({"error": "reason must be a string."}), 400
    if not _clean_reason(reason):
        return jsonify({"error": "Add a reason so the author knows what to change."}), 400
    ok, message = decide(review_id, "reject", actor, reason)
    if not ok:
        status = 404 if "not found" in message else 409
        return jsonify({"error": message}), status
    return jsonify({"ok": True, "id": review_id, "status": "rejected"})
