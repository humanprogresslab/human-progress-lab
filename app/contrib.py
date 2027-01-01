"""Add-your-work notices, share-step copy, and X weighted character counts."""
from __future__ import annotations

import re
from urllib.parse import quote

from flask import Blueprint, abort, g, redirect, request, url_for

from .db import get_db, utcnow
from .share import X_VIA, canonical_problem_url

bp = Blueprint("contrib", __name__)

X_LIMIT = 280
X_URL_WEIGHT = 23
SHARE_TEMPLATE = (
    "I added {work} to the {problem} page on Human Progress Lab, "
    "a public tracker of where progress on humanity's hardest problems stands. "
    "{link} {via}"
)
# X counts every URL as 23 characters. Match http(s) URLs the way share text uses them.
_URL_RE = re.compile(r"https?://[^\s]+", re.IGNORECASE)
_WS_RE = re.compile(r"\s+")


def _clean(value) -> str:
    return _WS_RE.sub(" ", str(value or "")).strip()


def post_anchor_url(slug: str, thread_id: int) -> str:
    return f"{canonical_problem_url(slug)}#post-{int(thread_id)}"


def x_weighted_length(text: str) -> int:
    """Return the X character count, with every URL counted as 23."""
    value = str(text or "")
    length = len(value)
    for match in _URL_RE.finditer(value):
        length += X_URL_WEIGHT - len(match.group(0))
    return length


def _shorten_title(title: str, budget: int) -> str:
    clean = _clean(title) or "this problem"
    if budget <= 0:
        return "…"
    if len(clean) <= budget:
        return clean
    if budget == 1:
        return "…"
    cut = clean[: budget - 1].rstrip(" ,;:.-")
    if not cut:
        cut = clean[: budget - 1]
    return cut + "…"


def share_prefill_text(work: str, problem_title: str, link: str) -> str:
    """Build the editable share text, shortening the problem title if needed."""
    work_text = _clean(work) or "our work"
    problem = _clean(problem_title) or "this problem"
    via = X_VIA
    text = SHARE_TEMPLATE.format(work=work_text, problem=problem, link=link, via=via)
    if x_weighted_length(text) <= X_LIMIT:
        return text
    lo, hi = 1, len(problem)
    best = _shorten_title(problem, 1)
    while lo <= hi:
        mid = (lo + hi) // 2
        candidate_title = _shorten_title(problem, mid)
        candidate = SHARE_TEMPLATE.format(
            work=work_text, problem=candidate_title, link=link, via=via
        )
        if x_weighted_length(candidate) <= X_LIMIT:
            best = candidate_title
            lo = mid + 1
        else:
            hi = mid - 1
    text = SHARE_TEMPLATE.format(work=work_text, problem=best, link=link, via=via)
    if x_weighted_length(text) <= X_LIMIT:
        return text
    lo, hi = 1, len(work_text)
    best_work = _shorten_title(work_text, 1)
    while lo <= hi:
        mid = (lo + hi) // 2
        candidate_work = _shorten_title(work_text, mid)
        candidate = SHARE_TEMPLATE.format(
            work=candidate_work, problem=best, link=link, via=via
        )
        if x_weighted_length(candidate) <= X_LIMIT:
            best_work = candidate_work
            lo = mid + 1
        else:
            hi = mid - 1
    return SHARE_TEMPLATE.format(work=best_work, problem=best, link=link, via=via)


def x_intent_for_text(text: str) -> str:
    return "https://x.com/intent/post?text=" + quote(text or "", safe="")


def linkedin_share_url(link: str) -> str:
    return "https://www.linkedin.com/sharing/share-offsite/?url=" + quote(link or "", safe="")


def share_step_payload(problem, thread) -> dict:
    slug = problem["slug"] or str(problem["id"])
    link = post_anchor_url(slug, thread["id"])
    text = share_prefill_text(thread["title"], problem["title"], link)
    count = x_weighted_length(text)
    return {
        "thread_id": thread["id"],
        "title": thread["title"],
        "text": text,
        "link": link,
        "count": count,
        "limit": X_LIMIT,
        "over": count > X_LIMIT,
        "x_intent": x_intent_for_text(text),
        "linkedin": linkedin_share_url(link),
        "from_share_link": (request.args.get("share") or "").strip() in ("1", str(thread["id"])),
    }


def _dismissed_ids(db, user_id, kind: str) -> set[int]:
    rows = db.execute(
        "SELECT thread_id FROM note_notice_dismissals WHERE user_id = ? AND kind = ?",
        (user_id, kind),
    ).fetchall()
    return {int(row["thread_id"]) for row in rows}


def load_author_notices(problem_id: int, user_id: int | None) -> list[dict]:
    """Undismissed approved and rejected notices for this author on this problem."""
    if not user_id:
        return []
    db = get_db()
    dismissed_approved = _dismissed_ids(db, user_id, "approved")
    dismissed_rejected = _dismissed_ids(db, user_id, "rejected")
    rows = db.execute(
        """
        SELECT t.id, t.title, t.body, t.source_url, t.thread_type, t.review_status,
               t.review_reason, t.reviewed_at
        FROM threads t
        WHERE t.problem_id = ? AND t.user_id = ? AND t.deleted_at IS NULL
          AND t.review_status IN ('published', 'rejected')
          AND EXISTS (
            SELECT 1 FROM community_reviews r
            WHERE r.item_type = 'thread' AND r.item_id = t.id
              AND r.status IN ('approved', 'rejected')
          )
        ORDER BY COALESCE(t.reviewed_at, t.updated_at, t.created_at) DESC, t.id DESC
        """,
        (problem_id, user_id),
    ).fetchall()
    notices = []
    for row in rows:
        thread_id = int(row["id"])
        if row["review_status"] == "published":
            if thread_id in dismissed_approved:
                continue
            notices.append({
                "kind": "approved",
                "id": thread_id,
                "title": row["title"],
                "body": row["body"],
                "source_url": row["source_url"] or "",
                "thread_type": row["thread_type"],
                "reason": "",
            })
        elif row["review_status"] == "rejected":
            if thread_id in dismissed_rejected:
                continue
            notices.append({
                "kind": "rejected",
                "id": thread_id,
                "title": row["title"],
                "body": row["body"],
                "source_url": row["source_url"] or "",
                "thread_type": row["thread_type"],
                "reason": row["review_reason"] or "",
            })
    return notices


def load_share_thread(problem_id: int, user_id: int | None):
    """Published note the signed-in author may share, from ?share=."""
    raw = (request.args.get("share") or "").strip()
    if not raw or not user_id:
        return None
    db = get_db()
    if raw == "1":
        row = db.execute(
            """
            SELECT id, title, body, review_status, user_id
            FROM threads
            WHERE problem_id = ? AND user_id = ? AND deleted_at IS NULL
              AND review_status = 'published'
            ORDER BY COALESCE(reviewed_at, updated_at, created_at) DESC, id DESC
            LIMIT 1
            """,
            (problem_id, user_id),
        ).fetchone()
        return row
    if not raw.isdigit():
        return None
    row = db.execute(
        """
        SELECT id, title, body, review_status, user_id
        FROM threads
        WHERE id = ? AND problem_id = ? AND deleted_at IS NULL
        """,
        (int(raw), problem_id),
    ).fetchone()
    if row is None or row["user_id"] != user_id or row["review_status"] != "published":
        return None
    return row


def load_rewrite_draft(problem_id: int, user_id: int | None):
    """Prefill a new submission from a rejected note the author still owns."""
    raw = (request.args.get("rewrite") or request.args.get("from") or "").strip()
    thread_id = None
    if raw.startswith("post-") and raw[5:].isdigit():
        thread_id = int(raw[5:])
    elif raw.isdigit():
        thread_id = int(raw)
    if thread_id is None:
        return None
    db = get_db()
    row = db.execute(
        """
        SELECT id, title, body, source_url, thread_type, review_status, user_id
        FROM threads
        WHERE id = ? AND problem_id = ? AND deleted_at IS NULL
        """,
        (thread_id, problem_id),
    ).fetchone()
    if row is None or row["review_status"] != "rejected":
        return None
    if user_id is None or row["user_id"] != user_id:
        return None
    return {
        "thread_type": row["thread_type"],
        "title": row["title"],
        "body": row["body"],
        "source_url": row["source_url"] or "",
        "open_call_id": "",
        "ai_task": "",
        "country": "",
    }


def problem_contrib_context(problem) -> dict:
    user_id = g.user["id"] if g.user else None
    notices = load_author_notices(problem["id"], user_id)
    share_thread = load_share_thread(problem["id"], user_id)
    share_step = share_step_payload(problem, share_thread) if share_thread is not None else None
    rewrite = load_rewrite_draft(problem["id"], user_id)
    show_notices = bool(notices) and share_step is None
    return {
        "contrib_notices": notices if show_notices else [],
        "share_step": share_step,
        "rewrite_draft": rewrite,
    }


@bp.post("/problems/<problem_ref>/notes/<int:thread_id>/dismiss-notice")
def dismiss_notice(problem_ref, thread_id):
    from .threads import problem_url, resolve_problem_or_404

    problem = resolve_problem_or_404(problem_ref)
    if g.user is None:
        abort(404)
    kind = (request.form.get("kind") or "").strip()
    if kind not in ("approved", "rejected"):
        abort(400)
    db = get_db()
    row = db.execute(
        "SELECT id, user_id, review_status FROM threads "
        "WHERE id = ? AND problem_id = ? AND deleted_at IS NULL",
        (thread_id, problem["id"]),
    ).fetchone()
    if row is None or row["user_id"] != g.user["id"]:
        abort(404)
    expected = "published" if kind == "approved" else "rejected"
    if row["review_status"] != expected:
        abort(404)
    db.execute(
        "INSERT OR IGNORE INTO note_notice_dismissals (user_id, thread_id, kind, dismissed_at) "
        "VALUES (?, ?, ?, ?)",
        (g.user["id"], thread_id, kind, utcnow()),
    )
    db.commit()
    return redirect(problem_url(problem))
