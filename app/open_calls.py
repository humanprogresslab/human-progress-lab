"""Open calls: "notes we'd like written" for each problem.

An open call is a concrete missing-note prompt on a problem. Visitors see open
calls on the problem page and on the public ``/open-calls`` index. "Write this
note" opens the problem's thread composer pre-filled for that call (sending
signed-out visitors through sign-up / log-in with a safe ``next``), and posting
the thread marks the call answered and links the thread.
"""
from __future__ import annotations

from urllib.parse import quote

from flask import Blueprint, g, render_template, request, url_for

from .db import get_db
from .open_calls_seed import OPEN_CALL_PROMPTS, fallback_prompts
from .problems import domains_list, resolve_problem_or_404

bp = Blueprint("open_calls", __name__)

OPEN_CALL_STATUSES = ["open", "claimed", "answered"]
OPEN_CALL_STATUS_LABELS = {"open": "Open", "claimed": "Claimed", "answered": "Answered"}
COMPOSER_ANCHOR = "new-thread"


def problem_ref_for(problem) -> str:
    """Prefer the readable slug in links; fall back to the numeric id."""
    try:
        slug = problem["slug"]
    except (KeyError, IndexError):
        slug = None
    return slug or str(problem["id"])


def composer_path(problem, call_id: int) -> str:
    """Internal path to the problem page with the composer pre-filled for a call."""
    return url_for(
        "main.problem_detail", problem_ref=problem_ref_for(problem), call_id=call_id, _anchor=COMPOSER_ANCHOR
    )


def suggested_thread_type(problem_slug: str | None, problem_title: str, domain: str, call_title: str) -> str:
    prompts = OPEN_CALL_PROMPTS.get(problem_slug or "") or fallback_prompts(problem_title, domain)
    for title, _hint, thread_type in prompts:
        if title == call_title:
            return thread_type
    if "missing from our map" in (call_title or "").lower():
        return "existing_work"
    return "progress_update"


def _decorate(rows, problem_lookup):
    calls = []
    for row in rows:
        call = dict(row)
        problem = problem_lookup(call)
        answered = call["status"] == "answered"
        linked = call.get("linked_thread_id")
        thread_ok = linked is not None and not call.get("linked_thread_deleted")
        call["status_label"] = OPEN_CALL_STATUS_LABELS.get(call["status"], call["status"].capitalize())
        call["read_url"] = (
            url_for("threads.thread_detail", problem_ref=problem_ref_for(problem), thread_id=linked)
            if answered and thread_ok else None
        )
        path = composer_path(problem, call["id"])
        call["composer_path"] = path
        if g.get("user") is not None:
            call["write_url"] = path
        else:
            call["write_url"] = url_for("auth.signup", next=path)
        call["can_write"] = not answered
        calls.append(call)
    return calls


CALL_SELECT = """
SELECT oc.*, t.deleted_at AS linked_thread_deleted
FROM open_calls oc
LEFT JOIN threads t ON t.id = oc.linked_thread_id
"""


def fetch_problem_calls(problem) -> list[dict]:
    rows = get_db().execute(
        CALL_SELECT + " WHERE oc.problem_id = ? "
        "ORDER BY CASE oc.status WHEN 'open' THEN 0 WHEN 'claimed' THEN 1 ELSE 2 END, oc.id",
        (problem["id"],),
    ).fetchall()
    return _decorate(rows, lambda _call: problem)


def active_call_for_composer(problem):
    """Return the open call referenced by ``?call_id=`` if it can still be answered."""
    call_id = request.args.get("call_id", type=int)
    if not call_id:
        return None
    row = get_db().execute(
        "SELECT * FROM open_calls WHERE id = ? AND problem_id = ?", (call_id, problem["id"])
    ).fetchone()
    if row is None or row["status"] == "answered":
        return None
    call = dict(row)
    call["thread_type"] = suggested_thread_type(
        problem["slug"], problem["title"], problem["domain"], call["title"]
    )
    call["prefill_title"] = call["title"][:200]
    call["clear_url"] = url_for(
        "main.problem_detail", problem_ref=problem_ref_for(problem), _anchor=COMPOSER_ANCHOR
    )
    return call


def resolve_call_for_thread(db, problem_id: int, raw_call_id: str | None):
    """Validate a submitted ``open_call_id``.

    Returns ``(call_id, error)``. ``call_id`` is None when no call was submitted.
    """
    raw = (raw_call_id or "").strip()
    if not raw:
        return None, None
    if not raw.isdigit():
        return None, "That open call could not be found on this problem."
    row = db.execute(
        "SELECT id, status FROM open_calls WHERE id = ? AND problem_id = ?", (int(raw), problem_id)
    ).fetchone()
    if row is None:
        return None, "That open call could not be found on this problem."
    if row["status"] == "answered":
        return None, "That open call has already been answered. Your note was not posted; you can still contribute without the open call."
    return row["id"], None


def mark_call_answered(db, call_id: int, problem_id: int, thread_id: int, user_id: int) -> bool:
    """Atomically mark a call answered if nobody answered it first."""
    cur = db.execute(
        "UPDATE open_calls SET status = 'answered', linked_thread_id = ?, claimed_by_user_id = ? "
        "WHERE id = ? AND problem_id = ? AND status <> 'answered'",
        (thread_id, user_id, call_id, problem_id),
    )
    return cur.rowcount == 1


@bp.get("/open-calls")
def open_calls_index():
    db = get_db()
    domains = domains_list(db)
    domain = (request.args.get("domain") or "").strip()
    if domain not in domains:
        domain = ""
    status = (request.args.get("status") or "open").strip().lower()
    if status not in OPEN_CALL_STATUSES + ["all"]:
        status = "open"

    sql = (
        "SELECT oc.*, t.deleted_at AS linked_thread_deleted, "
        "p.title AS problem_title, p.slug AS problem_slug, p.domain AS problem_domain, "
        "p.priority AS problem_priority "
        "FROM open_calls oc JOIN problems p ON p.id = oc.problem_id "
        "LEFT JOIN threads t ON t.id = oc.linked_thread_id WHERE 1 = 1"
    )
    params: list = []
    if domain:
        sql += " AND p.domain = ?"
        params.append(domain)
    if status != "all":
        sql += " AND oc.status = ?"
        params.append(status)
    sql += (
        " ORDER BY CASE p.priority WHEN 'Critical' THEN 0 WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END,"
        " LOWER(p.domain), p.id, oc.id"
    )
    rows = db.execute(sql, params).fetchall()

    def lookup(call):
        return {"id": call["problem_id"], "slug": call["problem_slug"]}

    calls = _decorate(rows, lookup)
    for call in calls:
        call["problem_url"] = url_for(
            "main.problem_detail", problem_ref=call["problem_slug"] or str(call["problem_id"]), _anchor="open-calls"
        )

    counts = {s: 0 for s in OPEN_CALL_STATUSES}
    count_sql = (
        "SELECT oc.status, COUNT(*) AS c FROM open_calls oc JOIN problems p ON p.id = oc.problem_id"
        + (" WHERE p.domain = ?" if domain else "")
        + " GROUP BY oc.status"
    )
    for r in db.execute(count_sql, [domain] if domain else []):
        if r["status"] in counts:
            counts[r["status"]] = r["c"]
    counts["all"] = sum(counts.values())

    return render_template(
        "open_calls.html",
        calls=calls, domains=domains, domain=domain, status=status,
        statuses=OPEN_CALL_STATUSES, status_labels=OPEN_CALL_STATUS_LABELS, counts=counts,
        filtered=bool(domain) or status != "open",
    )


def signup_next_url(path: str) -> str:
    return "/signup?next=" + quote(path, safe="")
