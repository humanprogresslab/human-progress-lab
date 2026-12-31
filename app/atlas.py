"""Field Atlas homepage helpers: featured dossier, domain index, recent problems."""
from __future__ import annotations

import os
import re
from datetime import date, datetime, timezone

from flask import current_app, has_app_context

from .cite import fetch_top_bottleneck
from .config import FEATURED_PROBLEM_SHORTLIST
from .media import card_media_fields
from .seo import concise_summary
from .seed_data import SAMPLE_USERS

PRIORITY_ORDER = (
    "CASE p.priority WHEN 'Critical' THEN 0 WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END"
)
DOMAIN_ORDER = [
    "Health",
    "Climate",
    "Water & Sanitation",
    "Energy",
    "Food",
    "Materials",
    "Biosecurity",
    "Education",
    "Infrastructure",
    "Robotics",
]
CATALOG_SELECT = """
        SELECT p.*, COUNT(n.id) AS note_count,
               (SELECT COUNT(*) FROM threads th WHERE th.problem_id = p.id AND th.deleted_at IS NULL AND th.review_status = 'published') AS thread_count,
               (SELECT COUNT(*) FROM open_calls oc WHERE oc.problem_id = p.id AND oc.status <> 'answered') AS open_call_count,
               (SELECT COUNT(*) FROM problem_media pm WHERE pm.problem_id = p.id AND pm.media_type = 'image') AS image_count,
               (SELECT COUNT(*) FROM problem_media pm WHERE pm.problem_id = p.id AND pm.media_type = 'video') AS video_count,
               (SELECT pm.url FROM problem_media pm WHERE pm.problem_id = p.id AND pm.media_type = 'image' ORDER BY pm.display_order, pm.id LIMIT 1) AS primary_image_url,
               (SELECT pm.url FROM problem_media pm WHERE pm.problem_id = p.id AND pm.media_type = 'video' AND (pm.url LIKE '%youtube.com/%' OR pm.url LIKE '%youtu.be/%' OR pm.url LIKE '%youtube-nocookie.com/%') ORDER BY pm.display_order, pm.id LIMIT 1) AS primary_youtube_url,
               (SELECT pm.caption FROM problem_media pm WHERE pm.problem_id = p.id AND pm.media_type = 'image' ORDER BY pm.display_order, pm.id LIMIT 1) AS primary_image_caption
        FROM problems p
        LEFT JOIN research_notes n ON n.problem_id = p.id
"""
HAS_MEDIA = (
    "EXISTS (SELECT 1 FROM problem_media pm_feat WHERE pm_feat.problem_id = p.id)"
)
HAS_OPEN_CALLS = (
    "EXISTS (SELECT 1 FROM open_calls oc_feat WHERE oc_feat.problem_id = p.id AND oc_feat.status <> 'answered')"
)
# Monday of ISO week 53, 2026: rotation index 0 is the first available shortlist slug.
FEATURED_ROTATION_EPOCH = date.fromisocalendar(2026, 53, 1)
SEEDED_DEMO_HANDLES = frozenset(
    (user.get("handle") or "").strip().lstrip("@").lower()
    for user in SAMPLE_USERS
    if user.get("handle")
)
EDITORIAL_NOTE_AUTHORS = frozenset({
    "human progress lab",
    "hpl",
    "curator",
    "editor",
    "editors",
})
EXCERPT_LIMIT = 220


def _row_dict(row) -> dict:
    data = dict(row)
    data.update(card_media_fields(
        data.get("image_count"), data.get("video_count"),
        data.get("primary_image_url"), data.get("primary_youtube_url"),
    ))
    caption = (data.get("primary_image_caption") or "").strip()
    data["thumbnail_caption"] = caption or data.get("title") or ""
    return data


EXISTING_WORK_PREFIX = "Existing work:"


def split_overview(description: str | None) -> tuple[str, str]:
    """Return (summary under the title, distinct longer Why it matters text).

    The same paragraph is never shown twice. Extra paragraphs, when present,
    become the Why it matters section.
    """
    text = (description or "").strip()
    if not text:
        return "", ""
    parts = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
    if len(parts) >= 2:
        summary = parts[0]
        rest = "\n\n".join(parts[1:]).strip()
        if rest and rest != summary:
            return summary, rest
    return text, ""


def framing_section(why_it_matters: str | None) -> tuple[str, str]:
    """Return (heading, body) for the problem-page framing block.

    Catalog entries that stored an organization list under Why it matters
    begin with ``Existing work:``. Those pages show that list under an
    ``Existing work`` heading, with the prefix removed from the paragraph.
    """
    text = (why_it_matters or "").strip()
    if text.startswith(EXISTING_WORK_PREFIX):
        return "Existing work", text[len(EXISTING_WORK_PREFIX):].lstrip()
    return "Why it matters", text


def featured_pin_slug() -> str:
    if has_app_context():
        raw = current_app.config.get("FEATURED_PROBLEM_SLUG")
    else:
        raw = os.environ.get("FEATURED_PROBLEM_SLUG")
    return str(raw or "").strip().lower()


def featured_shortlist() -> tuple[str, ...]:
    raw = FEATURED_PROBLEM_SHORTLIST
    if has_app_context():
        configured = current_app.config.get("FEATURED_PROBLEM_SHORTLIST")
        if configured:
            raw = configured
    slugs = []
    seen = set()
    for item in raw or ():
        slug = str(item or "").strip().lower()
        if slug and slug not in seen:
            slugs.append(slug)
            seen.add(slug)
    return tuple(slugs)


def iso_week_tuple(today: date | None = None) -> tuple[int, int]:
    value = today or date.today()
    iso = value.isocalendar()
    return int(iso.year), int(iso.week)


def _week_index(today: date | None = None) -> int:
    iso_year, iso_week = iso_week_tuple(today)
    return iso_year * 53 + iso_week


def _eligible_featured_rows(db):
    return db.execute(
        CATALOG_SELECT
        + f"""
        WHERE p.priority IN ('Critical', 'High')
          AND {HAS_MEDIA}
          AND {HAS_OPEN_CALLS}
        GROUP BY p.id
        ORDER BY {PRIORITY_ORDER}, p.domain, p.id
        """
    ).fetchall()


def _shortlist_featured_rows(db) -> list[dict]:
    slugs = featured_shortlist()
    if not slugs:
        return []
    placeholders = ", ".join("?" for _ in slugs)
    rows = db.execute(
        CATALOG_SELECT
        + f"""
        WHERE p.slug IN ({placeholders})
          AND {HAS_MEDIA}
        GROUP BY p.id
        """,
        slugs,
    ).fetchall()
    by_slug = {}
    for row in rows:
        problem = _row_dict(row)
        slug = (problem.get("slug") or "").strip().lower()
        if slug:
            by_slug[slug] = problem
    return [by_slug[slug] for slug in slugs if slug in by_slug]


def _fallback_featured_problem(db) -> dict | None:
    rows = [_row_dict(row) for row in _eligible_featured_rows(db)]
    if rows:
        featured = rows[0]
        featured["featured_pinned"] = False
        return featured
    fallback = db.execute(
        CATALOG_SELECT
        + f"""
        WHERE {HAS_MEDIA}
        GROUP BY p.id
        ORDER BY {PRIORITY_ORDER}, p.updated_at DESC, p.id DESC
        LIMIT 1
        """
    ).fetchone()
    return _row_dict(fallback) if fallback is not None else None


def select_featured_problem(db, today: date | None = None) -> dict | None:
    """Pick the homepage featured dossier.

    ``FEATURED_PROBLEM_SLUG`` pins a problem when it matches a catalog slug.
    Otherwise rotate weekly through the curated plain-language shortlist,
    skipping any slug that is missing from the catalog or has no image.
    """
    pin = featured_pin_slug()
    if pin:
        row = db.execute(
            CATALOG_SELECT + " WHERE p.slug = ? GROUP BY p.id",
            (pin,),
        ).fetchone()
        if row is not None:
            featured = _row_dict(row)
            featured["featured_pinned"] = True
            return featured

    shortlist = _shortlist_featured_rows(db)
    if shortlist:
        iso_year, iso_week = iso_week_tuple(today)
        offset = _week_index(today) - _week_index(FEATURED_ROTATION_EPOCH)
        featured = shortlist[offset % len(shortlist)]
        featured["featured_pinned"] = False
        featured["featured_week"] = (iso_year, iso_week)
        featured["featured_shortlist"] = True
        return featured

    return _fallback_featured_problem(db)


def domain_index(db) -> list[dict]:
    rows = db.execute(
        """
        SELECT p.domain AS domain,
               COUNT(DISTINCT p.id) AS problem_count,
               COUNT(DISTINCT CASE WHEN oc.status <> 'answered' THEN oc.id END) AS open_call_count
        FROM problems p
        LEFT JOIN open_calls oc ON oc.problem_id = p.id
        GROUP BY p.domain
        """
    ).fetchall()
    by_name = {row["domain"]: dict(row) for row in rows}
    ordered = []
    for name in DOMAIN_ORDER:
        if name in by_name:
            ordered.append(by_name.pop(name))
    ordered.extend(sorted(by_name.values(), key=lambda item: (item["domain"] or "").lower()))
    return ordered


def recently_updated(db, limit: int = 3) -> list[dict]:
    rows = db.execute(
        CATALOG_SELECT
        + f"""
        WHERE {HAS_MEDIA}
        GROUP BY p.id
        ORDER BY p.updated_at DESC, p.id DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    return [_row_dict(row) for row in rows]


def homepage_open_calls(db, limit: int = 4) -> list[dict]:
    from .open_calls import _decorate, pick_starter_calls

    rows = db.execute(
        """
        SELECT oc.*, t.deleted_at AS linked_thread_deleted,
               p.title AS problem_title, p.slug AS problem_slug, p.domain AS problem_domain,
               p.priority AS problem_priority
        FROM open_calls oc
        JOIN problems p ON p.id = oc.problem_id
        LEFT JOIN threads t ON t.id = oc.linked_thread_id
        WHERE oc.status = 'open'
        ORDER BY CASE p.priority WHEN 'Critical' THEN 0 WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END,
                 LOWER(p.domain), p.id, oc.id
        """
    ).fetchall()

    def lookup(call):
        return {"id": call["problem_id"], "slug": call["problem_slug"]}

    return pick_starter_calls(_decorate(rows, lookup), limit=limit)


def _parse_catalog_timestamp(raw) -> datetime | None:
    if raw is None:
        return None
    text = str(raw).strip()
    if not text:
        return None
    parsed = None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        match = re.match(r"^(\d{4})-(\d{2})-(\d{2})", text)
        if not match:
            return None
        try:
            parsed = datetime(int(match.group(1)), int(match.group(2)), int(match.group(3)))
        except ValueError:
            return None
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed


def _latest_catalog_timestamp(db) -> datetime | None:
    candidates = []
    queries = (
        "SELECT MAX(updated_at) FROM problems",
        "SELECT MAX(updated_at) FROM research_notes",
        "SELECT MAX(created_at) FROM research_notes",
        "SELECT MAX(created_at) FROM problem_media",
    )
    for sql in queries:
        try:
            raw = db.execute(sql).fetchone()[0]
        except Exception:
            continue
        parsed = _parse_catalog_timestamp(raw)
        if parsed is not None:
            candidates.append(parsed)
    if not candidates:
        return None
    return max(candidates)


def catalog_updated_label(db) -> str:
    latest = _latest_catalog_timestamp(db)
    if latest is None:
        return ""
    return f"{latest.strftime('%b')} {latest.day}, {latest.year}"


def _normalize_handle(value: str | None) -> str:
    return (value or "").strip().lstrip("@").lower()


def _admin_handles() -> set[str]:
    raw = ""
    if has_app_context():
        raw = current_app.config.get("ADMIN_HANDLES") or ""
    else:
        raw = os.environ.get("HPL_ADMIN_HANDLES") or ""
    return {_normalize_handle(part) for part in str(raw).split(",") if part.strip()}


def _excerpt(text: str | None, limit: int = EXCERPT_LIMIT) -> str:
    value = re.sub(r"\s+", " ", (text or "").strip())
    if len(value) <= limit:
        return value
    cut = value[: limit - 1].rsplit(" ", 1)[0].rstrip(".,;:")
    return (cut or value[: limit - 1]).rstrip() + "…"


def _outside_contributor_ok(handle: str | None) -> bool:
    normalized = _normalize_handle(handle)
    if not normalized:
        return False
    if normalized in SEEDED_DEMO_HANDLES:
        return False
    if normalized in _admin_handles():
        return False
    return True


def featured_outside_contribution(db) -> dict | None:
    """Most recent approved, credited contribution from a registered outsider.

    Includes community posts, answers/comments, and research notes whose author
    matches a registered non-admin user. Seeded demo accounts, curator handles,
    and editorial notes are excluded. Returns None when nothing qualifies.
    """
    candidates: list[dict] = []

    thread_rows = db.execute(
        """
        SELECT t.id, t.title, t.body, t.created_at, t.problem_id,
               p.slug AS problem_slug, p.title AS problem_title,
               u.handle, u.display_name, u.role_type
        FROM threads t
        JOIN users u ON u.id = t.user_id
        JOIN problems p ON p.id = t.problem_id
        WHERE t.deleted_at IS NULL AND t.review_status = 'published'
        ORDER BY t.created_at DESC, t.id DESC
        """
    ).fetchall()
    for row in thread_rows:
        if not _outside_contributor_ok(row["handle"]):
            continue
        excerpt = _excerpt(row["body"] or row["title"])
        if not excerpt:
            continue
        slug = row["problem_slug"] or str(row["problem_id"])
        candidates.append({
            "kind": "post",
            "display_name": (row["display_name"] or "").strip() or row["handle"],
            "role": (row["role_type"] or "").strip(),
            "excerpt": excerpt,
            "created_at": row["created_at"] or "",
            "problem_title": row["problem_title"],
            "problem_url": f"/problems/{slug}",
            "anchor_url": f"/problems/{slug}/threads/{row['id']}",
            "sort_id": int(row["id"]),
        })

    comment_rows = db.execute(
        """
        SELECT c.id, c.body, c.created_at, c.thread_id,
               t.problem_id, p.slug AS problem_slug, p.title AS problem_title,
               u.handle, u.display_name, u.role_type
        FROM comments c
        JOIN threads t ON t.id = c.thread_id
        JOIN problems p ON p.id = t.problem_id
        JOIN users u ON u.id = c.user_id
        WHERE c.deleted_at IS NULL AND t.deleted_at IS NULL
          AND c.review_status = 'published' AND t.review_status = 'published'
        ORDER BY c.created_at DESC, c.id DESC
        """
    ).fetchall()
    for row in comment_rows:
        if not _outside_contributor_ok(row["handle"]):
            continue
        excerpt = _excerpt(row["body"])
        if not excerpt:
            continue
        slug = row["problem_slug"] or str(row["problem_id"])
        candidates.append({
            "kind": "answer",
            "display_name": (row["display_name"] or "").strip() or row["handle"],
            "role": (row["role_type"] or "").strip(),
            "excerpt": excerpt,
            "created_at": row["created_at"] or "",
            "problem_title": row["problem_title"],
            "problem_url": f"/problems/{slug}",
            "anchor_url": f"/problems/{slug}/threads/{row['thread_id']}#comment-{row['id']}",
            "sort_id": int(row["id"]),
        })

    note_rows = db.execute(
        """
        SELECT n.id, n.title, n.content, n.author, n.created_at, n.problem_id,
               p.slug AS problem_slug, p.title AS problem_title
        FROM research_notes n
        JOIN problems p ON p.id = n.problem_id
        WHERE n.author IS NOT NULL AND trim(n.author) <> ''
        ORDER BY n.created_at DESC, n.id DESC
        """
    ).fetchall()
    users = db.execute(
        "SELECT handle, display_name, role_type FROM users"
    ).fetchall()
    users_by_key: dict[str, dict] = {}
    for user in users:
        handle = _normalize_handle(user["handle"])
        name = (user["display_name"] or "").strip().lower()
        payload = {
            "handle": handle,
            "display_name": (user["display_name"] or "").strip() or user["handle"],
            "role": (user["role_type"] or "").strip(),
        }
        if handle:
            users_by_key[handle] = payload
        if name:
            users_by_key.setdefault(name, payload)
    for row in note_rows:
        author = (row["author"] or "").strip()
        if not author or author.lower() in EDITORIAL_NOTE_AUTHORS:
            continue
        user = users_by_key.get(author.lower()) or users_by_key.get(_normalize_handle(author))
        if user is None or not _outside_contributor_ok(user["handle"]):
            continue
        excerpt = _excerpt(row["content"] or row["title"])
        if not excerpt:
            continue
        slug = row["problem_slug"] or str(row["problem_id"])
        candidates.append({
            "kind": "note",
            "display_name": user["display_name"],
            "role": user["role"],
            "excerpt": excerpt,
            "created_at": row["created_at"] or "",
            "problem_title": row["problem_title"],
            "problem_url": f"/problems/{slug}#note-{row['id']}",
            "anchor_url": f"/problems/{slug}#note-{row['id']}",
            "sort_id": int(row["id"]),
        })

    if not candidates:
        return None
    candidates.sort(key=lambda item: (item["created_at"], item["sort_id"]), reverse=True)
    chosen = candidates[0]
    chosen.pop("sort_id", None)
    return chosen


def edition_context(db) -> dict:
    problems = db.execute("SELECT COUNT(*) FROM problems").fetchone()[0]
    open_calls = db.execute(
        "SELECT COUNT(*) FROM open_calls WHERE status <> 'answered'"
    ).fetchone()[0]
    return {
        "problem_count": problems,
        "open_call_count": open_calls,
        "updated_label": catalog_updated_label(db),
    }


def featured_payload(db, featured: dict | None) -> dict | None:
    if not featured:
        return None
    bottleneck = fetch_top_bottleneck(db, featured["id"])
    featured = dict(featured)
    featured["summary"] = concise_summary(featured.get("description"), 280) or (featured.get("description") or "")
    featured["bottleneck_title"] = (bottleneck or {}).get("title") or ""
    featured["open_call_count"] = featured.get("open_call_count") or 0
    return featured
