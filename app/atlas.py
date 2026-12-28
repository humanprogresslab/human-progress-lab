"""Field Atlas homepage helpers: featured dossier, domain index, recent problems."""
from __future__ import annotations

import os
import re
from datetime import date, datetime

from flask import current_app, has_app_context

from .cite import fetch_top_bottleneck
from .media import card_media_fields
from .seo import concise_summary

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
               (SELECT COUNT(*) FROM threads th WHERE th.problem_id = p.id AND th.deleted_at IS NULL) AS thread_count,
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


def iso_week_tuple(today: date | None = None) -> tuple[int, int]:
    value = today or date.today()
    iso = value.isocalendar()
    return int(iso.year), int(iso.week)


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


def select_featured_problem(db, today: date | None = None) -> dict | None:
    """Pick the homepage featured dossier.

    ``FEATURED_PROBLEM_SLUG`` pins a problem when it matches a catalog slug.
    Otherwise rotate weekly across domains using ISO year and week, choosing
    from critical/high problems that have media and open calls.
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

    rows = [_row_dict(row) for row in _eligible_featured_rows(db)]
    if not rows:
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

    by_domain: dict[str, list[dict]] = {}
    for problem in rows:
        by_domain.setdefault(problem.get("domain") or "General", []).append(problem)
    domains = sorted(by_domain, key=lambda name: (
        DOMAIN_ORDER.index(name) if name in DOMAIN_ORDER else 99,
        name.lower(),
    ))
    iso_year, iso_week = iso_week_tuple(today)
    week_index = iso_year * 53 + iso_week
    domain = domains[week_index % len(domains)]
    choices = by_domain[domain]
    featured = choices[(week_index // len(domains)) % len(choices)]
    featured["featured_pinned"] = False
    featured["featured_week"] = (iso_year, iso_week)
    return featured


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


def catalog_updated_label(db) -> str:
    raw = db.execute("SELECT MAX(updated_at) FROM problems").fetchone()[0]
    if not raw:
        return ""
    try:
        dt = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    except ValueError:
        match = re.match(r"^(\d{4})-(\d{2})-(\d{2})", str(raw))
        if not match:
            return ""
        dt = datetime(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    return f"{dt.strftime('%b')} {dt.day}, {dt.year}"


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
