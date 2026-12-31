"""Open questions: unanswered prompts that still need a sourced answer.

An open question is a concrete gap on a problem. Visitors see open questions
on the problem page and on the public ``/open-questions`` index. Clicking a
question on ``/`` or ``/open-questions`` opens the problem page at that
question. "Answer this question" on the problem page opens the composer
pre-filled for that question (sending signed-out visitors through sign-up /
log-in with a safe ``next``), and posting the thread marks the question
answered and links the thread.

Internal table names, form fields, and ``?call_id=`` query params stay
unchanged so existing links and the production schema keep working.
``?question_id=`` is accepted as an alias for ``?call_id=``.
"""
from __future__ import annotations

from urllib.parse import parse_qs, quote, urlparse

from flask import Blueprint, g, redirect, render_template, request, url_for

from .db import get_db
from .open_calls_seed import OPEN_CALL_PROMPTS, fallback_prompts
from .paging import clamp_page, parse_page
from .problems import domains_list

bp = Blueprint("open_calls", __name__)

OPEN_CALL_STATUSES = ["open", "claimed", "answered"]
OPEN_CALL_STATUS_LABELS = {"open": "Open", "claimed": "Claimed", "answered": "Answered"}
COMPOSER_ANCHOR = "new-thread"
QUESTION_ANCHOR_PREFIX = "question-"
OPEN_CALLS_PAGE_SIZE = 20
STARTER_CALL_COUNT = 5


def problem_ref_for(problem) -> str:
    """Prefer the readable slug in links; fall back to the numeric id."""
    try:
        slug = problem["slug"]
    except (KeyError, IndexError):
        slug = None
    return slug or str(problem["id"])


def requested_question_id() -> int | None:
    """Read ``?call_id=`` or the ``?question_id=`` alias from the current request."""
    call_id = request.args.get("call_id", type=int)
    if call_id:
        return call_id
    return request.args.get("question_id", type=int)


def question_anchor(call_id: int) -> str:
    return f"{QUESTION_ANCHOR_PREFIX}{call_id}"


def question_path(problem, call_id: int) -> str:
    """Public path to a specific open question on its problem page."""
    return url_for(
        "main.problem_detail",
        problem_ref=problem_ref_for(problem),
        _anchor=question_anchor(call_id),
    )


def composer_path(problem, call_id: int) -> str:
    """Internal path to the problem page with the composer pre-filled for a question."""
    return url_for(
        "main.problem_detail",
        problem_ref=problem_ref_for(problem),
        question_id=call_id,
        _anchor=COMPOSER_ANCHOR,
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
        call["question_url"] = question_path(problem, call["id"])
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
    """Return the open question referenced by ``?call_id=`` or ``?question_id=``."""
    call_id = requested_question_id()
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


def like_term(value: str) -> str:
    return "%" + value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


def pick_starter_calls(calls: list[dict], limit: int = STARTER_CALL_COUNT) -> list[dict]:
    """Pick up to ``limit`` open questions from distinct domains, keeping list order."""
    picked, seen = [], set()
    for call in calls:
        if call.get("status") == "answered":
            continue
        domain = call.get("problem_domain") or ""
        if domain in seen:
            continue
        picked.append(call)
        seen.add(domain)
        if len(picked) >= limit:
            break
    return picked


def problem_from_next(next_path: str | None):
    """Return the problem named by a signup ``next`` URL."""
    if not next_path:
        return None
    parsed = urlparse(next_path)
    parts = [part for part in parsed.path.split("/") if part]
    if len(parts) != 2 or parts[0] != "problems":
        return None
    query = parse_qs(parsed.query)
    ref = parts[1]
    db = get_db()
    problem = None
    if ref.isdigit():
        problem = db.execute(
            "SELECT id, title, slug, domain FROM problems WHERE id = ?", (int(ref),)
        ).fetchone()
    if problem is None:
        problem = db.execute(
            "SELECT id, title, slug, domain FROM problems WHERE slug = ?", (ref.lower(),)
        ).fetchone()
    return dict(problem) if problem is not None else None


def open_call_from_next(next_path: str | None):
    """Return the unanswered open question named by a signup/login ``next`` URL."""
    if not next_path:
        return None
    parsed = urlparse(next_path)
    parts = [part for part in parsed.path.split("/") if part]
    if len(parts) != 2 or parts[0] != "problems":
        return None
    query = parse_qs(parsed.query)
    call_ids = query.get("call_id") or query.get("question_id") or []
    if not call_ids or not str(call_ids[0]).isdigit():
        return None
    ref = parts[1]
    db = get_db()
    problem = None
    if ref.isdigit():
        problem = db.execute("SELECT id, title, slug, domain FROM problems WHERE id = ?", (int(ref),)).fetchone()
    if problem is None:
        problem = db.execute(
            "SELECT id, title, slug, domain FROM problems WHERE slug = ?", (ref.lower(),)
        ).fetchone()
    if problem is None:
        return None
    row = db.execute(
        "SELECT id, title, brief_hint, status FROM open_calls WHERE id = ? AND problem_id = ?",
        (int(call_ids[0]), problem["id"]),
    ).fetchone()
    if row is None or row["status"] == "answered":
        return None
    call = dict(row)
    call["problem_title"] = problem["title"]
    call["problem_slug"] = problem["slug"]
    call["problem_domain"] = problem["domain"]
    return call


def resolve_call_for_thread(db, problem_id: int, raw_call_id: str | None):
    """Validate a submitted ``open_call_id``.

    Returns ``(call_id, error)``. ``call_id`` is None when no call was submitted.
    """
    raw = (raw_call_id or "").strip()
    if not raw:
        return None, None
    if not raw.isdigit():
        return None, "That open question could not be found on this problem."
    row = db.execute(
        "SELECT id, status FROM open_calls WHERE id = ? AND problem_id = ?", (int(raw), problem_id)
    ).fetchone()
    if row is None:
        return None, "That open question could not be found on this problem."
    if row["status"] == "answered":
        return None, "That open question has already been answered. Your note was not posted; you can still contribute without answering the open question."
    pending = db.execute(
        "SELECT 1 FROM threads WHERE open_call_id = ? AND deleted_at IS NULL AND review_status = 'pending'",
        (row["id"],),
    ).fetchone()
    if pending:
        return None, "That open question already has an answer waiting for review. Your note was not posted."
    return row["id"], None


def mark_call_answered(db, call_id: int, problem_id: int, thread_id: int, user_id: int) -> bool:
    """Atomically mark a question answered if nobody answered it first."""
    cur = db.execute(
        "UPDATE open_calls SET status = 'answered', linked_thread_id = ?, claimed_by_user_id = ? "
        "WHERE id = ? AND problem_id = ? AND status <> 'answered'",
        (thread_id, user_id, call_id, problem_id),
    )
    return cur.rowcount == 1


@bp.get("/open-calls")
def open_calls_legacy_redirect():
    """Keep old /open-calls URLs working with a permanent redirect."""
    target = url_for("open_calls.open_calls_index")
    query = request.query_string.decode()
    if query:
        target = f"{target}?{query}"
    return redirect(target, code=301)


@bp.get("/open-questions")
def open_calls_index():
    db = get_db()
    domains = domains_list(db)
    domain = (request.args.get("domain") or "").strip()
    if domain not in domains:
        domain = ""
    status = (request.args.get("status") or "open").strip().lower()
    if status not in OPEN_CALL_STATUSES + ["all"]:
        status = "open"
    q = (request.args.get("q") or "").strip()

    where = ["1 = 1"]
    params: list = []
    if domain:
        where.append("p.domain = ?")
        params.append(domain)
    if status != "all":
        where.append("oc.status = ?")
        params.append(status)
    if q:
        where.append(
            "(oc.title LIKE ? ESCAPE '\\' OR oc.brief_hint LIKE ? ESCAPE '\\' "
            "OR p.title LIKE ? ESCAPE '\\')"
        )
        like = like_term(q)
        params.extend([like, like, like])
    clause = " AND ".join(where)
    order = (
        " ORDER BY CASE p.priority WHEN 'Critical' THEN 0 WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END,"
        " LOWER(p.domain), p.id, oc.id"
    )
    select = (
        "SELECT oc.*, t.deleted_at AS linked_thread_deleted, "
        "p.title AS problem_title, p.slug AS problem_slug, p.domain AS problem_domain, "
        "p.priority AS problem_priority "
        "FROM open_calls oc JOIN problems p ON p.id = oc.problem_id "
        "LEFT JOIN threads t ON t.id = oc.linked_thread_id WHERE "
    )

    def lookup(call):
        return {"id": call["problem_id"], "slug": call["problem_slug"]}

    starter_calls = []
    show_starters = status == "open" and not domain and not q
    list_clause = clause
    list_params = list(params)
    if show_starters:
        starter_rows = db.execute(select + "oc.status = 'open'" + order).fetchall()
        starter_calls = pick_starter_calls(_decorate(starter_rows, lookup))
        for call in starter_calls:
            call["problem_url"] = url_for(
                "main.problem_detail",
                problem_ref=call["problem_slug"] or str(call["problem_id"]),
                _anchor="open-calls",
            )
        starter_ids = [call["id"] for call in starter_calls]
        if starter_ids:
            placeholders = ", ".join("?" for _ in starter_ids)
            list_clause += f" AND oc.id NOT IN ({placeholders})"
            list_params.extend(starter_ids)

    total_matching = db.execute(
        "SELECT COUNT(*) FROM open_calls oc JOIN problems p ON p.id = oc.problem_id WHERE " + clause,
        params,
    ).fetchone()[0]
    list_total = db.execute(
        "SELECT COUNT(*) FROM open_calls oc JOIN problems p ON p.id = oc.problem_id WHERE " + list_clause,
        list_params,
    ).fetchone()[0]
    page, pages, offset = clamp_page(
        list_total, parse_page(request.args.get("page")), OPEN_CALLS_PAGE_SIZE
    )
    rows = db.execute(
        select + list_clause + order + " LIMIT ? OFFSET ?",
        [*list_params, OPEN_CALLS_PAGE_SIZE, offset],
    ).fetchall()

    calls = _decorate(rows, lookup)
    for call in calls:
        call["problem_url"] = url_for(
            "main.problem_detail", problem_ref=call["problem_slug"] or str(call["problem_id"]), _anchor="open-calls"
        )
    if page != 1:
        starter_calls = []

    counts = {s: 0 for s in OPEN_CALL_STATUSES}
    count_where = []
    count_params: list = []
    if domain:
        count_where.append("p.domain = ?")
        count_params.append(domain)
    if q:
        count_where.append(
            "(oc.title LIKE ? ESCAPE '\\' OR oc.brief_hint LIKE ? ESCAPE '\\' "
            "OR p.title LIKE ? ESCAPE '\\')"
        )
        like = like_term(q)
        count_params.extend([like, like, like])
    count_sql = (
        "SELECT oc.status, COUNT(*) AS c FROM open_calls oc JOIN problems p ON p.id = oc.problem_id"
        + ((" WHERE " + " AND ".join(count_where)) if count_where else "")
        + " GROUP BY oc.status"
    )
    for r in db.execute(count_sql, count_params):
        if r["status"] in counts:
            counts[r["status"]] = r["c"]
    counts["all"] = sum(counts.values())

    pager_args = {
        "domain": domain or None,
        "status": status if status != "open" else None,
        "q": q or None,
    }
    return render_template(
        "open_calls.html",
        calls=calls, starter_calls=starter_calls, domains=domains, domain=domain,
        status=status, q=q, statuses=OPEN_CALL_STATUSES,
        public_statuses=["open", "answered"],
        status_labels=OPEN_CALL_STATUS_LABELS, counts=counts,
        filtered=bool(domain) or status != "open" or bool(q),
        total_matching=total_matching, page=page, pages=pages,
        page_size=OPEN_CALLS_PAGE_SIZE, pager_args=pager_args,
    )


def signup_next_url(path: str) -> str:
    return "/signup?next=" + quote(path, safe="")
