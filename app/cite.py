"""Cite & embed: citation text, canonical link, and an embeddable snapshot.

The snapshot is a self-contained HTML fragment with inline styles, so another
site can paste it without loading an iframe. That keeps the site-wide
``X-Frame-Options: DENY`` / ``frame-ancestors 'none'`` headers unchanged.

Top bottleneck: the curated research note of type ``Bottleneck`` for the
problem. When several exist, the most recently updated one wins (ties go to the
newest id). Community "blocker" threads and open calls are not used: threads are
unreviewed, and open calls are questions still waiting for an answer.
"""
from __future__ import annotations

import re
from datetime import datetime

from markupsafe import Markup, escape

from .seo import SITE_NAME, concise_summary, problem_canonical_url

# Display labels, matching the stage labels shown on the page (templates/_macros.html).
STAGE_LABELS = {
    "Exploring": "Exploring",
    "Researching": "Research",
    "Prototyping": "Prototype",
    "Piloting": "Field pilot",
    "Scaling": "Scaling",
    "Solved": "Widespread",
}
STAGE_MISSING = "Stage not recorded"
BOTTLENECK_MISSING = "Not yet identified"
BOTTLENECK_LIMIT = 180


def _get(row, key, default=None):
    try:
        value = row[key]
    except (KeyError, IndexError, TypeError):
        return default
    return default if value is None else value


def stage_display(stage) -> str:
    value = str(stage or "").strip()
    if not value:
        return ""
    return STAGE_LABELS.get(value, value)


def format_day(value) -> str:
    """``Dec 26, 2026`` from an ISO timestamp, or ``""``."""
    raw = str(value or "").strip()
    if not raw:
        return ""
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        match = re.match(r"^(\d{4})-(\d{2})-(\d{2})", raw)
        if not match:
            return ""
        try:
            dt = datetime(int(match.group(1)), int(match.group(2)), int(match.group(3)))
        except ValueError:
            return ""
    return f"{dt.strftime('%b')} {dt.day}, {dt.year}"


def fetch_top_bottleneck(db, problem_id) -> dict | None:
    """Most recently updated curated ``Bottleneck`` note, or ``None``."""
    row = db.execute(
        "SELECT id, title, updated_at FROM research_notes "
        "WHERE problem_id = ? AND note_type = 'Bottleneck' AND length(trim(title)) > 0 "
        "ORDER BY updated_at DESC, id DESC LIMIT 1",
        (problem_id,),
    ).fetchone()
    if row is None:
        return None
    return {"id": row["id"], "title": re.sub(r"\s+", " ", row["title"]).strip()}


def citation_text(title: str, url: str, stage_label: str, updated: str) -> str:
    parts = [f"{SITE_NAME}. \u201c{title}.\u201d {SITE_NAME} problem catalog"]
    if stage_label:
        parts.append(f"Stage: {stage_label}")
    if updated:
        parts.append(f"Updated {updated}")
    return ". ".join(parts) + ". " + url


def embed_snippet(title: str, url: str, stage_label: str, bottleneck: str, updated: str) -> str:
    """Self-contained HTML card. Every dynamic value is HTML-escaped."""
    e_title = escape(title)
    e_url = escape(url)
    e_stage = escape(stage_label or STAGE_MISSING)
    e_bottleneck = escape(bottleneck or BOTTLENECK_MISSING)
    footer = f"Updated {escape(updated)} \u00b7 " if updated else ""
    font = "Georgia,'Times New Roman',serif"
    sans = "'Libre Franklin',Arial,sans-serif"
    return (
        f'<div style="max-width:520px;box-sizing:border-box;padding:20px 22px;border:1px solid #DDD6C8;'
        f'border-top:2px solid #161614;background:#F8F5EE;color:#161614;font-family:{font};line-height:1.5;text-align:left">'
        f'<p style="margin:0 0 8px;font-size:11px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;'
        f'color:#9E3F24;font-family:{sans}">{escape(SITE_NAME)} \u00b7 Problem snapshot</p>'
        f'<p style="margin:0 0 12px;font-size:20px;font-weight:500;line-height:1.3">'
        f'<a href="{e_url}" style="color:#161614;text-decoration:none" target="_blank" rel="noopener">{e_title}</a></p>'
        f'<p style="margin:0 0 6px;font-size:14px"><span style="color:#52504A">Stage:</span> {e_stage}</p>'
        f'<p style="margin:0 0 14px;font-size:14px"><span style="color:#52504A">Top bottleneck:</span> {e_bottleneck}</p>'
        f'<p style="margin:0;padding-top:12px;border-top:1px solid #DDD6C8;font-size:12px;color:#52504A;font-family:{sans}">{footer}'
        f'<a href="{e_url}" style="color:#9E3F24;font-weight:600;text-decoration:none" target="_blank" rel="noopener">'
        f'View on {escape(SITE_NAME)} \u2192</a></p>'
        f'</div>'
    )


def build_cite_embed(problem, bottleneck: dict | None, canonical: str | None = None) -> dict:
    title = re.sub(r"\s+", " ", str(_get(problem, "title", ""))).strip()
    url = canonical or problem_canonical_url(problem)
    display_url = re.sub(r"^https?://", "", url or "", flags=re.I)
    stage_label = stage_display(_get(problem, "stage", ""))
    updated = format_day(_get(problem, "updated_at", ""))
    bottleneck_title = (bottleneck or {}).get("title", "") if bottleneck else ""
    bottleneck_short = concise_summary(bottleneck_title, BOTTLENECK_LIMIT) if bottleneck_title else ""
    return {
        "title": title,
        "url": url,
        "display_url": display_url,
        "stage_label": stage_label,
        "stage_missing": not stage_label,
        "updated": updated,
        "bottleneck": bottleneck_short,
        "bottleneck_missing": not bottleneck_short,
        "bottleneck_note_id": (bottleneck or {}).get("id") if bottleneck else None,
        "citation": citation_text(title, url, stage_label, updated),
        "embed": embed_snippet(title, url, stage_label, bottleneck_short, updated),
        "stage_missing_label": STAGE_MISSING,
        "bottleneck_missing_label": BOTTLENECK_MISSING,
    }


def embed_preview(snippet: str) -> Markup:
    """The snippet is built from escaped values in this module, so it is safe to render."""
    return Markup(snippet)
