"""Problem tracker routes: list, detail (by id or slug), create/update, research notes."""
from __future__ import annotations

import re
from urllib.parse import urlparse

from flask import (
    Blueprint, Response, abort, flash, g, jsonify, redirect, render_template, request, session, url_for,
)

from .db import (
    NOTE_TYPES, PRIORITIES, PROGRESS_FOR_STATUS, STAGE_FOR_STATUS, STAGES, STATUSES,
    THREAD_TYPES, get_db, unique_slug, utcnow,
)
from .security import curator_required
from .media import (
    MAX_CAPTION, MEDIA_TYPES, add_media, card_media_fields,
    fetch_media, validate_media_url,
)
from .threads import fetch_threads, thread_counts
from .cite import build_cite_embed, fetch_top_bottleneck
from .paging import clamp_page, parse_page
from .seo import problem_share_meta, robots_txt, sitemap_xml
from .atlas import (
    domain_index, featured_payload, framing_section, homepage_open_calls,
    recently_updated, select_featured_problem, split_overview,
)
from markupsafe import Markup, escape

from .finding_charts import charts_for_notes
from .gapmap import module_for_problem_slug
from .rate_limit import enforce_rate_limit
from .share import (
    current_visitor_hash, endorsement_count, matters_label, problem_growth_context,
    toggle_endorsement,
)

bp = Blueprint("main", __name__)


def _write_first_type_preset():
    """Optional contribution-type preset for the reusable write-first form."""
    raw = (request.args.get("type") or request.args.get("type_preset") or "").strip()
    return raw if raw in THREAD_TYPES else ""


def _inline_signin_origin():
    from .auth import current_pending_link

    if request.args.get("signin") == "1":
        return True
    if session.get("show_signin_panel") or session.get("draft_waiting"):
        return True
    if session.get("oauth_surface") == "inline":
        return True
    return bool(current_pending_link() and session.get("oauth_surface") == "inline")


def _show_signin_panel():
    if g.get("user") is not None:
        return False
    from .auth import clear_pending_link, current_pending_link

    pending = current_pending_link()
    if pending and session.get("oauth_surface") != "inline" and request.args.get("signin") != "1":
        clear_pending_link()
        pending = None
    if not _inline_signin_origin():
        return False
    return bool(
        request.args.get("signin") == "1"
        or session.get("show_signin_panel")
        or pending
        or session.get("auth_error")
        or session.get("draft_waiting")
    )


def _consume_signed_in_return(posted_thread):
    if not posted_thread:
        return False
    return bool(session.pop("signed_in_return", False))


def _submit_nonce_for_form(posted_thread):
    nonce = session.get("inline_submit_nonce") or ""
    if posted_thread:
        session.pop("inline_submit_nonce", None)
        return ""
    if g.get("user") is None:
        return ""
    return nonce

MAX_TITLE = 200
MAX_DESCRIPTION = 10_000
MAX_CONTENT = 20_000
MAX_SHORT = 200
CATALOG_PAGE_SIZE = 12
RELATED_PROBLEM_COUNT = 3

PRIORITY_ORDER = "CASE p.priority WHEN 'Critical' THEN 0 WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END"
# Public catalog Stage filter: display labels mapped to stored stage values.
PUBLIC_STAGE_FILTERS = (
    ("Exploring", "Exploring"),
    ("Researching", "Research"),
    ("Prototyping", "Prototype"),
    ("Piloting", "Field pilot"),
    ("Scaling", "Scaling"),
)
STAGE_QUERY_ALIASES = {
    "Exploring": "Exploring",
    "Research": "Researching",
    "Researching": "Researching",
    "Prototype": "Prototyping",
    "Prototyping": "Prototyping",
    "Field pilot": "Piloting",
    "Field Pilot": "Piloting",
    "Piloting": "Piloting",
    "Scaling": "Scaling",
    "Widespread": "Solved",
    "Solved": "Solved",
}
# Homepage catalog: priority first, then media-backed cards within each priority tier.
MEDIA_FIRST = (
    "CASE WHEN EXISTS (SELECT 1 FROM problem_media pm_sort WHERE pm_sort.problem_id = p.id) "
    "THEN 0 ELSE 1 END"
)


def clean_url(value: str | None) -> tuple[str | None, str | None]:
    """Return (url, error). Only http(s) URLs with a host are accepted."""
    value = (value or "").strip()
    if not value:
        return None, None
    if len(value) > 2000:
        return None, "Source URL is too long."
    parsed = urlparse(value)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        return None, "Source URL must start with http:// or https://."
    return value, None


def safe_external_url(value):
    """Template helper: only expose http(s) links."""
    url, err = clean_url(value)
    return url if not err else None


@bp.app_template_filter("safe_url")
def _safe_url_filter(value):
    return safe_external_url(value)


_CAPTION_URL_RE = re.compile(r"https://[^\s<]+")


@bp.app_template_filter("photo_alt")
def _photo_alt_filter(value):
    """Describe the photo only. Credit lines and URLs stay in the caption."""
    text = (value or "").strip()
    if not text:
        return ""
    from .mustfix_copy import TEXTILE_NEW_CAPTION

    if text == TEXTILE_NEW_CAPTION:
        # Scoped to the one caption that uses the "Photo:" credit format, so
        # alt text on every other page stays byte-identical.
        return "Discarded clothing and other textiles (2014)."
    cut = len(text)
    for marker in (" Title:", " Author:", " License:", " Source:", " https://", " http://"):
        index = text.find(marker)
        if index != -1:
            cut = min(cut, index)
    described = text[:cut].strip()
    if cut < len(text) and ". " in described:
        described = described.split(". ", 1)[0].rstrip(".") + "."
    return described


@bp.app_template_filter("caption_html")
def _caption_html_filter(value):
    """Escape a media caption and turn https URLs into links.

    Existing captions have no URLs, so they render as the same plain text.
    License and source links in a caption become clickable without allowing
    raw HTML from the stored caption.
    """
    text = value or ""
    from .mustfix_copy import (
        TEXTILE_AUTHOR_URL,
        TEXTILE_FILE_PAGE,
        TEXTILE_LICENSE_URL,
        TEXTILE_NEW_CAPTION,
    )

    if text == TEXTILE_NEW_CAPTION:
        def _credit_link(url, label):
            safe = safe_external_url(url)
            if not safe:
                return escape(label)
            return Markup(
                '<a href="{}" target="_blank" rel="noopener noreferrer">{}</a>'
            ).format(safe, label)

        return (
            Markup(
                "Discarded clothing and other textiles (2014). Illustrative image, "
                "not a recycling plant. Photo: "
            )
            + _credit_link(TEXTILE_AUTHOR_URL, "Ellen Sillekens")
            + Markup(", ")
            + _credit_link(TEXTILE_LICENSE_URL, "CC BY-SA 4.0")
            + Markup(", via ")
            + _credit_link(TEXTILE_FILE_PAGE, "Wikimedia Commons")
        )
    from .seed_accepted_catalog_batch_007 import media_credit_for_caption

    credit_item = media_credit_for_caption(text)
    if credit_item:
        def _credit_link(url, label):
            safe = safe_external_url(url)
            if not safe:
                return escape(label)
            return Markup(
                '<a href="{}" target="_blank" rel="noopener noreferrer">{}</a>'
            ).format(safe, label)

        credit = credit_item["credit"]
        license_name = credit_item["license"]
        commons = "Wikimedia Commons"
        credit_at = text.find(credit)
        license_at = text.rfind(license_name)
        commons_at = text.rfind(commons)
        if credit_at >= 0 and license_at > credit_at and commons_at > license_at:
            return (
                escape(text[:credit_at])
                + _credit_link(credit_item["source_url"], credit)
                + escape(text[credit_at + len(credit):license_at])
                + _credit_link(credit_item["license_url"], license_name)
                + escape(text[license_at + len(license_name):commons_at])
                + _credit_link(credit_item["source_url"], commons)
                + escape(text[commons_at + len(commons):])
            )
    parts = []
    last = 0
    for match in _CAPTION_URL_RE.finditer(text):
        parts.append(escape(text[last:match.start()]))
        raw = match.group(0)
        url = raw.rstrip(".,);")
        trailing = raw[len(url):]
        safe = safe_external_url(url)
        if safe:
            parts.append(
                Markup(
                    '<a href="{}" target="_blank" rel="noopener noreferrer">{}</a>'
                ).format(safe, safe)
            )
        else:
            parts.append(escape(url))
        parts.append(escape(trailing))
        last = match.end()
    parts.append(escape(text[last:]))
    return Markup("").join(parts)


def get_problem_or_404(problem_id: int):
    row = get_db().execute("SELECT * FROM problems WHERE id = ?", (problem_id,)).fetchone()
    if row is None:
        abort(404)
    return row


def resolve_problem_or_404(ref: str):
    """Look up a problem by numeric id or by slug."""
    db = get_db()
    row = None
    if ref.isdigit():
        row = db.execute("SELECT * FROM problems WHERE id = ?", (int(ref),)).fetchone()
    if row is None:
        row = db.execute("SELECT * FROM problems WHERE slug = ?", (ref.lower(),)).fetchone()
    if row is None:
        abort(404)
    return row


def validate_problem(form):
    data = {
        "title": (form.get("title") or "").strip(),
        "description": (form.get("description") or "").strip(),
        "domain": (form.get("domain") or "").strip() or "General",
        "status": (form.get("status") or "Open").strip(),
        "priority": (form.get("priority") or "Medium").strip(),
        "stage": (form.get("stage") or "").strip() or None,
        "progress": None,
    }
    errors = []
    if data["stage"] is not None and data["stage"] not in STAGES:
        errors.append("Choose a valid stage.")
    raw_progress = (form.get("progress") or "").strip()
    if raw_progress:
        try:
            pct = int(raw_progress)
            if not 0 <= pct <= 100:
                raise ValueError
            data["progress"] = pct
        except ValueError:
            errors.append("Progress must be a whole number between 0 and 100.")
    if not data["title"]:
        errors.append("Title is required.")
    elif len(data["title"]) > MAX_TITLE:
        errors.append(f"Title must be {MAX_TITLE} characters or fewer.")
    if len(data["description"]) > MAX_DESCRIPTION:
        errors.append("Description is too long.")
    if len(data["domain"]) > MAX_SHORT:
        errors.append("Domain is too long.")
    if data["status"] not in STATUSES:
        errors.append("Choose a valid status.")
    if data["priority"] not in PRIORITIES:
        errors.append("Choose a valid priority.")
    return data, errors


def domains_list(db):
    rows = db.execute("SELECT DISTINCT domain FROM problems").fetchall()
    return sorted((r[0] for r in rows), key=lambda value: (value or "").lower())


def with_card_media(row) -> dict:
    """Row -> dict with thumbnail_url, thumbnail_is_video, image_count, video_count."""
    p = dict(row)
    p.update(card_media_fields(
        p.get("image_count"), p.get("video_count"),
        p.get("primary_image_url"), p.get("primary_youtube_url"),
    ))
    return p


def catalog_filters():
    """Read homepage catalog filters from the query string."""
    q = (request.args.get("q") or "").strip()
    status = request.args.get("status") or ""
    raw_stage = (request.args.get("stage") or "").strip()
    stage = STAGE_QUERY_ALIASES.get(raw_stage, "")
    domain = request.args.get("domain") or ""
    priority = request.args.get("priority") or ""
    where, params = [], []
    if q:
        where.append("(p.title LIKE ? ESCAPE '\\' OR p.description LIKE ? ESCAPE '\\')")
        like = "%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        params += [like, like]
    if status in STATUSES:
        where.append("p.status = ?")
        params.append(status)
    if stage in STAGES:
        where.append("p.stage = ?")
        params.append(stage)
    if domain:
        where.append("p.domain = ?")
        params.append(domain)
    if priority in PRIORITIES:
        where.append("p.priority = ?")
        params.append(priority)
    clause = ("WHERE " + " AND ".join(where)) if where else ""
    return {
        "q": q, "status": status, "stage": stage, "domain": domain, "priority": priority,
        "where": where, "params": params, "clause": clause,
    }


CATALOG_SELECT = """
        SELECT p.*, COUNT(n.id) AS note_count,
               (SELECT COUNT(*) FROM threads th WHERE th.problem_id = p.id AND th.deleted_at IS NULL AND th.review_status = 'published') AS thread_count,
               (SELECT COUNT(*) FROM open_calls oc WHERE oc.problem_id = p.id AND oc.status <> 'answered') AS open_call_count,
               (SELECT COUNT(*) FROM problem_media pm WHERE pm.problem_id = p.id AND pm.media_type = 'image') AS image_count,
               (SELECT COUNT(*) FROM problem_media pm WHERE pm.problem_id = p.id AND pm.media_type = 'video') AS video_count,
               (SELECT pm.url FROM problem_media pm WHERE pm.problem_id = p.id AND pm.media_type = 'image' ORDER BY pm.display_order, pm.id LIMIT 1) AS primary_image_url,
               (SELECT pm.url FROM problem_media pm WHERE pm.problem_id = p.id AND pm.media_type = 'video' AND (pm.url LIKE '%youtube.com/%' OR pm.url LIKE '%youtu.be/%' OR pm.url LIKE '%youtube-nocookie.com/%') ORDER BY pm.display_order, pm.id LIMIT 1) AS primary_youtube_url
        FROM problems p
        LEFT JOIN research_notes n ON n.problem_id = p.id
"""


def fetch_related_problems(db, problem) -> list[dict]:
    """Return up to three other problems, preferring the same domain."""
    rows = db.execute(
        CATALOG_SELECT
        + """
        WHERE p.id <> ?
        GROUP BY p.id
        ORDER BY CASE WHEN p.domain = ? THEN 0 ELSE 1 END,
                 """ + PRIORITY_ORDER + """, p.updated_at DESC, p.id DESC
        LIMIT ?
        """,
        (problem["id"], problem["domain"], RELATED_PROBLEM_COUNT),
    ).fetchall()
    return [with_card_media(row) for row in rows]


def read_media_form(form, default_type=None):
    """Return (media_type, url, caption, errors) from an attach-media form."""
    media_type = (form.get("media_type") or default_type or "").strip().lower()
    caption = (form.get("caption") or "").strip()
    errors = []
    if media_type not in MEDIA_TYPES:
        errors.append("Choose image or video.")
    url, err = validate_media_url(form.get("url"))
    if err:
        errors.append(err.replace("image or video URL", f"{media_type} URL" if media_type in MEDIA_TYPES else "image or video URL"))
    elif media_type == "video" and url and url.startswith("/"):
        errors.append("Video URL must start with http:// or https://.")
        url = None
    if len(caption) > MAX_CAPTION:
        errors.append(f"Caption must be {MAX_CAPTION} characters or fewer.")
    return media_type, url, caption, errors


# ------------------------------------------------------------------ pages

@bp.get("/sitemap.xml")
def sitemap():
    rows = get_db().execute(
        "SELECT id, slug, updated_at FROM problems ORDER BY id"
    ).fetchall()
    return Response(sitemap_xml(rows), content_type="application/xml; charset=utf-8")


@bp.get("/robots.txt")
def robots():
    return Response(robots_txt(), content_type="text/plain; charset=utf-8")


@bp.get("/health")
def health():
    try:
        get_db().execute("SELECT 1").fetchone()
        return {"status": "ok", "database": "ok"}
    except Exception:  # pragma: no cover - defensive
        return {"status": "error", "database": "unavailable"}, 503


@bp.get("/about")
def about():
    return render_template("about.html")


@bp.get("/privacy")
def privacy():
    return render_template("privacy.html")


@bp.get("/terms")
def terms():
    from flask import abort, current_app

    live = bool(current_app.config.get("TERMS_LIVE"))
    production = bool(current_app.config.get("PRODUCTION"))
    if production and not live:
        abort(404)
    return render_template("terms.html", terms_live=live, placeholder=not live)


@bp.get("/")
def index():
    db = get_db()
    filters = catalog_filters()
    clause, params, where = filters["clause"], filters["params"], filters["where"]

    total_matching = db.execute(
        f"SELECT COUNT(*) FROM problems p {clause}",
        params,
    ).fetchone()[0]
    page, pages, offset = clamp_page(
        total_matching, parse_page(request.args.get("page")), CATALOG_PAGE_SIZE
    )

    problems = db.execute(
        CATALOG_SELECT
        + f"""
        {clause}
        GROUP BY p.id
        ORDER BY {PRIORITY_ORDER}, {MEDIA_FIRST}, p.updated_at DESC, p.id DESC
        LIMIT ? OFFSET ?
        """,
        [*params, CATALOG_PAGE_SIZE, offset],
    ).fetchall()
    problems = [with_card_media(row) for row in problems]

    stats = {
        "total": db.execute("SELECT COUNT(*) FROM problems").fetchone()[0],
        "active": db.execute(
            "SELECT COUNT(*) FROM problems WHERE status = 'In Progress'"
        ).fetchone()[0],
        "solved": db.execute("SELECT COUNT(*) FROM problems WHERE status = 'Solved'").fetchone()[0],
        "notes": db.execute("SELECT COUNT(*) FROM research_notes").fetchone()[0],
        "open_calls": db.execute(
            "SELECT COUNT(*) FROM open_calls WHERE status <> 'answered'"
        ).fetchone()[0],
    }
    pager_args = {
        "q": filters["q"] or None,
        "status": filters["status"] or None,
        "stage": filters["stage"] or None,
        "domain": filters["domain"] or None,
        "priority": filters["priority"] or None,
    }
    return render_template(
        "index.html",
        problems=problems, stats=stats, domains=domains_list(db),
        statuses=STATUSES, priorities=PRIORITIES, stages=PUBLIC_STAGE_FILTERS,
        filters={"q": filters["q"], "status": filters["status"], "stage": filters["stage"],
                 "domain": filters["domain"], "priority": filters["priority"]},
        filtered=bool(where),
        total_matching=total_matching, page=page, pages=pages,
        page_size=CATALOG_PAGE_SIZE, pager_args=pager_args,
        featured=featured_payload(db, select_featured_problem(db)),
        domain_index=domain_index(db),
        recent_problems=recently_updated(db),
        homepage_calls=homepage_open_calls(db),
        **_homepage_finding(),
    )


def _homepage_finding():
    from .findings import homepage_finding_context

    return homepage_finding_context()


def insert_problem(db, data) -> int:
    """Insert a validated problem without committing, so callers control the transaction."""
    now = utcnow()
    stage = data["stage"] or STAGE_FOR_STATUS.get(data["status"], "Exploring")
    progress = data["progress"] if data["progress"] is not None else PROGRESS_FOR_STATUS.get(data["status"], 0)
    cur = db.execute(
        "INSERT INTO problems (slug, title, description, domain, status, priority, stage, progress, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (unique_slug(db, data["title"]), data["title"], data["description"], data["domain"],
         data["status"], data["priority"], stage, progress, now, now),
    )
    return cur.lastrowid


@bp.post("/problems")
@curator_required
def create_problem():
    db = get_db()
    data, errors = validate_problem(request.form)
    if errors:
        for e in errors:
            flash(e, "error")
        return redirect(url_for("main.index", _anchor="new-problem"))
    media_inputs = []
    for field, media_type in (("image_url", "image"), ("video_url", "video")):
        raw = (request.form.get(field) or "").strip()
        if raw:
            url, err = validate_media_url(raw)
            if err:
                errors.append(f"{media_type.capitalize()} URL: {err}")
            elif media_type == "video" and url.startswith("/"):
                errors.append("Video URL must start with http:// or https://.")
            else:
                media_inputs.append((media_type, url))
    if errors:
        for e in errors:
            flash(e, "error")
        return redirect(url_for("main.index", _anchor="new-problem"))
    problem_id = insert_problem(db, data)
    for media_type, url in media_inputs:
        add_media(db, problem_id, media_type, url)
    db.commit()
    flash(f"Added “{data['title']}”.", "success")
    return redirect(url_for("main.problem_detail", problem_ref=problem_id))


@bp.get("/problems/<problem_ref>")
def problem_detail(problem_ref):
    db = get_db()
    problem = resolve_problem_or_404(problem_ref)
    problem_id = problem["id"]
    note_type = request.args.get("type") or ""
    params: list = [problem_id]
    type_clause = ""
    if note_type in NOTE_TYPES:
        type_clause = "AND note_type = ?"
        params.append(note_type)
    notes = db.execute(
        f"SELECT * FROM research_notes WHERE problem_id = ? {type_clause} "
        "ORDER BY created_at DESC, id DESC",
        params,
    ).fetchall()
    counts = {t: 0 for t in NOTE_TYPES}
    for r in db.execute(
        "SELECT note_type, COUNT(*) AS c FROM research_notes WHERE problem_id = ? GROUP BY note_type",
        (problem_id,),
    ):
        counts[r["note_type"]] = r["c"]
    edit_note = None
    edit_id = request.args.get("edit", type=int)
    if edit_id:
        edit_note = db.execute(
            "SELECT * FROM research_notes WHERE id = ? AND problem_id = ?", (edit_id, problem_id)
        ).fetchone()
    media = fetch_media(db, problem_id)
    from .content_review import effective_updated_at

    share = problem_share_meta(problem, media)
    problem_updated_at = effective_updated_at(db, problem)
    if problem_updated_at and problem_updated_at != problem["updated_at"]:
        problem = dict(problem)
        problem["updated_at"] = problem_updated_at
    # Imported lazily: app.open_calls imports helpers from this module.
    from .open_calls import active_call_for_composer, composer_path, fetch_problem_calls

    problem_calls = fetch_problem_calls(problem)
    active_call = active_call_for_composer(problem)
    bottleneck = fetch_top_bottleneck(db, problem_id)
    overview, why_raw = split_overview(problem["description"] if problem else "")
    why_heading, why_it_matters = framing_section(why_raw)

    from .open_roles import maybe_record_pilot_page_view, problem_opportunities_context
    from .ai_help import find_task, section_for_problem

    opportunities_ctx = problem_opportunities_context(problem)
    maybe_record_pilot_page_view(problem, box_visible=bool(opportunities_ctx.get("opportunities")))
    ai_help = section_for_problem(problem)
    active_ai_task = find_task(ai_help, (request.args.get("ai_task") or "").strip())
    from .threads import load_thread_draft

    draft = load_thread_draft(problem_id)
    from .contrib import load_rewrite_draft, problem_contrib_context

    rewrite = load_rewrite_draft(problem_id, g.user["id"] if g.user else None)
    if rewrite:
        draft = rewrite
    if active_call is None and draft and str(draft.get("open_call_id") or "").isdigit():
        wanted = int(draft["open_call_id"])
        restored = next(
            (c for c in problem_calls if c["id"] == wanted and c["status"] != "answered"),
            None,
        )
        if restored is not None:
            from .open_calls import suggested_thread_type

            active_call = dict(restored)
            active_call["thread_type"] = suggested_thread_type(
                problem["slug"], problem["title"], problem["domain"], active_call["title"]
            )
            active_call["prefill_title"] = active_call["title"][:200]
            active_call["clear_url"] = url_for(
                "main.problem_detail",
                problem_ref=problem["slug"] or problem["id"],
                _anchor="new-thread",
            )
    if active_ai_task is None and draft and draft.get("ai_task"):
        active_ai_task = find_task(ai_help, str(draft.get("ai_task") or "").strip())
    map_country = (request.args.get("country") or (draft or {}).get("country") or "").strip()[:80]
    posted_thread = _posted_thread(problem_id)

    return render_template(
        "problem_detail.html",
        problem=problem, notes=notes, counts=counts, total_notes=sum(counts.values()),
        ai_help=ai_help, active_ai_task=active_ai_task,
        thread_draft=draft, map_country=map_country,
        **opportunities_ctx,
        overview=overview, why_it_matters=why_it_matters, why_heading=why_heading,
        active_type=note_type if note_type in NOTE_TYPES else "",
        media=media,
        share=share,
        bottleneck=bottleneck,
        cite=build_cite_embed(problem, bottleneck, share["canonical"]),
        related_problems=fetch_related_problems(db, problem),
        problem_updated_at=problem_updated_at,
        note_types=NOTE_TYPES, statuses=STATUSES, priorities=PRIORITIES,
        domains=domains_list(db), edit_note=edit_note, stages=STAGES,
        open_calls=problem_calls,
        open_call_open_count=sum(1 for c in problem_calls if c['status'] != 'answered'),
        active_call=active_call,
        active_call_next=composer_path(problem, active_call['id']) if active_call else None,
        **thread_context(problem_id),
        posted_thread=posted_thread,
        type_preset=_write_first_type_preset(),
        **problem_contrib_context(problem),
        show_signin_panel=_show_signin_panel(),
        signed_in_return=_consume_signed_in_return(posted_thread),
        submit_nonce=_submit_nonce_for_form(posted_thread),
        **problem_growth_context(problem, bottleneck),
        finding_charts=charts_for_notes(problem["slug"], notes),
        gapmap=module_for_problem_slug(problem["slug"]),
    )


def _wants_json() -> bool:
    if request.headers.get("X-Requested-With") == "fetch":
        return True
    accept = (request.headers.get("Accept") or "").lower()
    return "application/json" in accept and "text/html" not in accept.split(",")[0]


@bp.post("/problems/<problem_ref>/matters")
def toggle_matters(problem_ref):
    """No-signup endorsement toggle. JSON for fetch; redirect for plain forms."""
    problem = resolve_problem_or_404(problem_ref)
    limited = enforce_rate_limit("matters")
    if limited is not None:
        if _wants_json():
            retry = limited[2].get("Retry-After", "60") if isinstance(limited, tuple) else "60"
            response = jsonify({"error": "rate_limited", "retry_after": int(retry)})
            response.status_code = 429
            response.headers["Retry-After"] = str(retry)
            response.headers["Cache-Control"] = "no-store"
            return response
        return limited
    db = get_db()
    visitor_hash = current_visitor_hash()
    marked = toggle_endorsement(db, problem["id"], visitor_hash)
    count = endorsement_count(db, problem["id"])
    slug = problem["slug"] or problem["id"]
    dest = url_for("main.problem_detail", problem_ref=slug)
    if marked:
        dest = url_for("main.problem_detail", problem_ref=slug, matters=1)
    if _wants_json():
        payload = {
            "marked": marked,
            "count": count,
            "label": matters_label(marked, count),
            "show_share_prompt": marked,
        }
        response = jsonify(payload)
        response.headers["Cache-Control"] = "no-store"
        return response
    return redirect(dest)


def _preview_png_response(data: bytes, version: str):
    response = Response(data, mimetype="image/png")
    response.set_etag(version)
    if request.args.get("v") == version:
        # The URL changes whenever the rendered content changes.
        response.headers["Cache-Control"] = "public, max-age=3600, s-maxage=86400"
    else:
        # Unversioned or outdated URLs always serve the current record.
        response.headers["Cache-Control"] = "public, no-cache"
    return response.make_conditional(request)


def _static_og_fallback():
    from .seo import default_og_image_version

    response = redirect(
        url_for("static", filename="og-default.png", v=default_og_image_version()),
        code=302,
    )
    response.headers["Cache-Control"] = "no-store"
    return response


@bp.get("/og/default.png")
def default_preview_card():
    """Public homepage / fallback card, rendered with the live catalog count."""
    from flask import current_app
    from .og_cards import default_card_version, get_default_card

    try:
        data = get_default_card()
        version = default_card_version()
    except Exception:
        current_app.logger.exception("Could not serve homepage social preview card")
        return _static_og_fallback()
    return _preview_png_response(data, version)


@bp.get("/og/problems/<problem_ref>.png")
def problem_preview_card(problem_ref):
    """Public social card for a problem, addressed by numeric id or slug."""
    from flask import current_app
    from .og_cards import card_version, get_card

    problem = resolve_problem_or_404(problem_ref)
    try:
        data = get_card(problem)
        version = card_version(problem)
    except Exception:
        current_app.logger.exception(
            "Could not serve social preview card for problem %s", problem["id"]
        )
        return _static_og_fallback()

    return _preview_png_response(data, version)


def _posted_thread(problem_id):
    if (request.args.get("posted") or "").strip() != "1" or g.user is None:
        return None
    thread_id = request.args.get("thread", type=int)
    if not thread_id:
        return None
    row = get_db().execute(
        "SELECT id, title, body, open_call_id, review_status, user_id FROM threads "
        "WHERE id = ? AND problem_id = ? AND deleted_at IS NULL",
        (thread_id, problem_id),
    ).fetchone()
    if row is None or row["user_id"] != g.user["id"] or row["review_status"] != "pending":
        return None
    return row


def thread_context(problem_id):
    thread_type = request.args.get("thread_type") or ""
    sort = request.args.get("sort") or "top"
    threads, thread_type, sort = fetch_threads(
        problem_id, thread_type, sort, g.user["id"] if g.get("user") else None
    )
    counts, total = thread_counts(problem_id, g.user["id"] if g.get("user") else None)
    tab = request.args.get("tab") or "discussions"
    if tab not in ("discussions", "existing-work"):
        tab = "discussions"
    if request.args.get("type") or request.args.get("edit"):
        tab = "existing-work"
    return {
        "threads": threads, "active_thread_type": thread_type, "thread_sort": sort,
        "thread_counts": counts, "total_threads": total, "active_tab": tab,
    }


@bp.post("/problems/<int:problem_id>/edit")
@curator_required
def update_problem(problem_id):
    db = get_db()
    problem = get_problem_or_404(problem_id)
    data, errors = validate_problem(request.form)
    if errors:
        for e in errors:
            flash(e, "error")
        return redirect(url_for("main.problem_detail", problem_ref=problem_id, _anchor="edit"))
    slug = problem["slug"]
    if data["title"] != problem["title"]:
        slug = unique_slug(db, data["title"], problem_id)
    stage = data["stage"] or problem["stage"] or STAGE_FOR_STATUS.get(data["status"], "Exploring")
    progress = data["progress"] if data["progress"] is not None else problem["progress"]
    db.execute(
        "UPDATE problems SET title = ?, slug = ?, description = ?, domain = ?, status = ?, priority = ?, "
        "stage = ?, progress = ?, updated_at = ? WHERE id = ?",
        (data["title"], slug, data["description"], data["domain"], data["status"], data["priority"],
         stage, progress if progress is not None else 0, utcnow(), problem_id),
    )
    db.commit()
    flash("Problem updated.", "success")
    return redirect(url_for("main.problem_detail", problem_ref=problem_id))


@bp.post("/problems/<int:problem_id>/status")
@curator_required
def update_status(problem_id):
    db = get_db()
    get_problem_or_404(problem_id)
    status = (request.form.get("status") or "").strip()
    if status not in STATUSES:
        flash("Choose a valid status.", "error")
    else:
        db.execute("UPDATE problems SET status = ?, updated_at = ? WHERE id = ?", (status, utcnow(), problem_id))
        db.commit()
        flash(f"Status changed to {status}.", "success")
    return redirect(url_for("main.problem_detail", problem_ref=problem_id))


# ------------------------------------------------------------------ notes

def validate_note(form):
    data = {
        "title": (form.get("title") or "").strip(),
        "note_type": (form.get("note_type") or "Research Note").strip(),
        "content": (form.get("content") or "").strip(),
        "author": (form.get("author") or "").strip() or None,
    }
    errors = []
    if not data["title"]:
        errors.append("Note title is required.")
    elif len(data["title"]) > MAX_TITLE:
        errors.append(f"Note title must be {MAX_TITLE} characters or fewer.")
    if data["note_type"] not in NOTE_TYPES:
        errors.append("Choose a valid note type.")
    if len(data["content"]) > MAX_CONTENT:
        errors.append("Note content is too long.")
    if data["author"] and len(data["author"]) > MAX_SHORT:
        errors.append("Author is too long.")
    url, err = clean_url(form.get("source_url"))
    if err:
        errors.append(err)
    data["source_url"] = url
    if not data["content"] and not url:
        errors.append("Add some content or a source URL.")
    return data, errors


@bp.post("/problems/<int:problem_id>/notes")
@curator_required
def add_note(problem_id):
    db = get_db()
    get_problem_or_404(problem_id)
    data, errors = validate_note(request.form)
    if errors:
        for e in errors:
            flash(e, "error")
        return redirect(url_for("main.problem_detail", problem_ref=problem_id, _anchor="add-note"))
    now = utcnow()
    db.execute(
        "INSERT INTO research_notes (problem_id, title, note_type, content, source_url, author, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (problem_id, data["title"], data["note_type"], data["content"], data["source_url"], data["author"], now, now),
    )
    db.execute("UPDATE problems SET updated_at = ? WHERE id = ?", (now, problem_id))
    db.commit()
    flash("Research note added.", "success")
    return redirect(url_for("main.problem_detail", problem_ref=problem_id, _anchor="notes"))


def get_note_or_404(problem_id, note_id):
    row = get_db().execute(
        "SELECT * FROM research_notes WHERE id = ? AND problem_id = ?", (note_id, problem_id)
    ).fetchone()
    if row is None:
        abort(404)
    return row


@bp.post("/problems/<int:problem_id>/notes/<int:note_id>/edit")
@curator_required
def edit_note(problem_id, note_id):
    db = get_db()
    get_problem_or_404(problem_id)
    get_note_or_404(problem_id, note_id)
    data, errors = validate_note(request.form)
    if errors:
        for e in errors:
            flash(e, "error")
        return redirect(url_for("main.problem_detail", problem_ref=problem_id, edit=note_id, _anchor="add-note"))
    now = utcnow()
    db.execute(
        "UPDATE research_notes SET title = ?, note_type = ?, content = ?, source_url = ?, author = ?, updated_at = ? "
        "WHERE id = ? AND problem_id = ?",
        (data["title"], data["note_type"], data["content"], data["source_url"], data["author"], now,
         note_id, problem_id),
    )
    db.execute("UPDATE problems SET updated_at = ? WHERE id = ?", (now, problem_id))
    db.commit()
    flash("Research note updated.", "success")
    return redirect(url_for("main.problem_detail", problem_ref=problem_id, _anchor="notes"))


@bp.post("/problems/<int:problem_id>/notes/<int:note_id>/delete")
@curator_required
def delete_note(problem_id, note_id):
    db = get_db()
    get_problem_or_404(problem_id)
    get_note_or_404(problem_id, note_id)
    db.execute("DELETE FROM research_notes WHERE id = ? AND problem_id = ?", (note_id, problem_id))
    db.execute("UPDATE problems SET updated_at = ? WHERE id = ?", (utcnow(), problem_id))
    db.commit()
    flash("Research note deleted.", "success")
    return redirect(url_for("main.problem_detail", problem_ref=problem_id, _anchor="notes"))


@bp.post("/problems/<int:problem_id>/media")
@curator_required
def add_problem_media(problem_id):
    db = get_db()
    get_problem_or_404(problem_id)
    media_type, url, caption, errors = read_media_form(request.form)
    if errors:
        for e in errors:
            flash(e, "error")
        return redirect(url_for("main.problem_detail", problem_ref=problem_id, _anchor="media"))
    duplicate = db.execute(
        "SELECT 1 FROM problem_media WHERE problem_id = ? AND media_type = ? AND url = ?",
        (problem_id, media_type, url),
    ).fetchone()
    if duplicate:
        flash("That link is already attached to this problem.", "error")
        return redirect(url_for("main.problem_detail", problem_ref=problem_id, _anchor="media"))
    add_media(db, problem_id, media_type, url, caption)
    db.execute("UPDATE problems SET updated_at = ? WHERE id = ?", (utcnow(), problem_id))
    db.commit()
    flash("Image added." if media_type == "image" else "Video added.", "success")
    return redirect(url_for("main.problem_detail", problem_ref=problem_id, _anchor="media"))


@bp.post("/problems/<int:problem_id>/media/<int:media_id>/delete")
@curator_required
def delete_problem_media(problem_id, media_id):
    db = get_db()
    get_problem_or_404(problem_id)
    row = db.execute(
        "SELECT id FROM problem_media WHERE id = ? AND problem_id = ?", (media_id, problem_id)
    ).fetchone()
    if row is None:
        abort(404)
    db.execute("DELETE FROM problem_media WHERE id = ? AND problem_id = ?", (media_id, problem_id))
    db.execute("UPDATE problems SET updated_at = ? WHERE id = ?", (utcnow(), problem_id))
    db.commit()
    flash("Media removed.", "success")
    return redirect(url_for("main.problem_detail", problem_ref=problem_id, _anchor="media"))
