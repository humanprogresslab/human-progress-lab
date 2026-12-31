"""Look up catalog copy after the plain-language rewrite."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from app.copy_plain_language import COPY_PLAIN_LANGUAGE_KEY

_ROOT = Path(__file__).resolve().parent.parent / "app"
REWRITES = json.loads((_ROOT / "copy_plain_language_rewrites.json").read_text())
REWRITES_B2 = json.loads((_ROOT / "copy_plain_language_rewrites_b2.json").read_text())
REWRITES_B3 = json.loads((_ROOT / "copy_plain_language_rewrites_b3.json").read_text())
REWRITES_B4 = json.loads((_ROOT / "copy_plain_language_rewrites_b4.json").read_text())
_ALL_REWRITES = (
    REWRITES["problems"]
    + REWRITES_B2["problems"]
    + REWRITES_B3["problems"]
    + REWRITES_B4["problems"]
)
_BY_SLUG = {}
for _item in _ALL_REWRITES:
    _BY_SLUG.setdefault(_item["slug"], []).append(_item)
_TITLE_BY_OLD = {item["old_title"]: item["new_title"] for item in _ALL_REWRITES}


def shown_problem_title(title: str) -> str:
    seen = set()
    while title in _TITLE_BY_OLD and title not in seen:
        seen.add(title)
        title = _TITLE_BY_OLD[title]
    return title


def shown_problem_description(slug: str, description: str) -> str:
    from app.page_improvements import (
        OLD_DESCRIPTIONS,
        PRE_B3_DESCRIPTIONS,
        PRE_B4_DESCRIPTIONS,
        new_description,
    )

    for item in _BY_SLUG.get(slug) or []:
        if description == item["old_description"]:
            description = item["new_description"]
        elif item.get("improved_description") == description:
            description = item["improved_new_description"]
    if (
        OLD_DESCRIPTIONS.get(slug) == description
        or PRE_B3_DESCRIPTIONS.get(slug) == description
        or PRE_B4_DESCRIPTIONS.get(slug) == description
    ):
        description = new_description(slug)
    from app.mustfix_copy import MALARIA_NEW_DESCRIPTION, MALARIA_OLD_DESCRIPTION, MALARIA_SLUG

    if slug == MALARIA_SLUG and description in {MALARIA_OLD_DESCRIPTION, new_description(slug)}:
        return MALARIA_NEW_DESCRIPTION
    return description


def shown_problem_title_for_slug(slug: str, fallback: str = "") -> str:
    items = _BY_SLUG.get(slug) or []
    if not items:
        return fallback
    return items[-1]["new_title"]


_PAGE_IMPROVEMENT_NOTE_TITLES = {
    (
        "scaling-textile-to-textile-recycling-to-end-apparel-landfill-waste",
        "Chemical textile recyclers remain stuck between pilot and commercial scale due to scarce binding brand offtake, blended cotton-polyester waste, and immature sorting.",
    ): (
        "Chemical textile recyclers remain stuck between pilot and commercial "
        "scale; recycled textiles supplied less than 1% of the global fiber market "
        "in 2025, while total fiber production hit a record 139 million tonnes "
        "(Textile Exchange, September 2026)."
    ),
    (
        "scaling-textile-to-textile-recycling-to-end-apparel-landfill-waste",
        "Chemical textile recyclers remain stuck between pilot and commercial scale due to scarce brand purchase commitments, blended cotton-polyester waste, and immature sorting.",
    ): (
        "Chemical textile recyclers remain stuck between pilot and commercial "
        "scale; recycled textiles supplied less than 1% of the global fiber market "
        "in 2025, while total fiber production hit a record 139 million tonnes "
        "(Textile Exchange, September 2026)."
    ),
    (
        "connecting-new-clean-power-and-storage-to-the-grid-faster",
        "Over 2,060 GW of generation and storage sit backlogged in U.S. interconnection queues due to slow transmission studies, upgrade costs, and speculative filings.",
    ): (
        "International Energy Agency (2026): building new power grids can take "
        "5–15 years; over 2,500 gigawatts of projects worldwide are waiting to connect."
    ),
}


def shown_note_title(slug: str, title: str) -> str:
    improved = _PAGE_IMPROVEMENT_NOTE_TITLES.get((slug, title))
    if improved:
        return improved
    for item in _BY_SLUG.get(slug) or []:
        for note in item["notes"]:
            if note["old_title"] == title:
                title = note["new_title"]
    from app.mustfix_copy import AMR_NEW_TITLE, AMR_OLD_TITLE, AMR_SLUG

    if slug == AMR_SLUG and title == AMR_OLD_TITLE:
        return AMR_NEW_TITLE
    return title


def shown_note_author(slug: str, title: str, author: str) -> str:
    for item in _BY_SLUG.get(slug) or []:
        for note in item["notes"]:
            if note["old_title"] == title and (note["old_author"] or "") == (author or ""):
                title = note["new_title"]
                author = note["new_author"] or ""
    return author


def shown_note_content(slug: str, title: str, content: str) -> str:
    for item in _BY_SLUG.get(slug) or []:
        for note in item["notes"]:
            if note["old_title"] == title and (note["old_content"] or "") == (content or ""):
                title = note["new_title"]
                content = note["new_content"] or ""
    from app.mustfix_copy import AMR_NEW_CONTENT, AMR_OLD_CONTENT, AMR_OLD_TITLE, AMR_SLUG

    if slug == AMR_SLUG and title in {AMR_OLD_TITLE, shown_note_title(slug, title)}:
        if (content or "") == AMR_OLD_CONTENT:
            return AMR_NEW_CONTENT
    return content


def rewind_plain_language(db_path) -> None:
    """Restore exact plain-language rows to the pre-rewrite catalog wording."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    from app.mustfix_copy import rewind_mustfix_copy

    rewind_mustfix_copy(conn)
    for item in reversed(_ALL_REWRITES):
        row = conn.execute(
            "SELECT id, title, description FROM problems WHERE slug = ?",
            (item["slug"],),
        ).fetchone()
        if row is None:
            continue
        title = row["title"]
        description = row["description"]
        if title == item["new_title"]:
            title = item["old_title"]
        if description == item["new_description"]:
            description = item["old_description"]
        elif item.get("improved_new_description") and description == item["improved_new_description"]:
            description = item["improved_description"]
        if title != row["title"] or description != row["description"]:
            conn.execute(
                "UPDATE problems SET title = ?, description = ? WHERE id = ?",
                (title, description, row["id"]),
            )
        problem_id = row["id"]
        notes = conn.execute(
            "SELECT id, title, content, source_url, author, note_type FROM research_notes "
            "WHERE problem_id = ?",
            (problem_id,),
        ).fetchall()
        for expected in item["notes"]:
            for note in notes:
                if (note["title"] or "") != (expected["new_title"] or ""):
                    continue
                if (note["content"] or "") != (expected["new_content"] or ""):
                    continue
                if (note["source_url"] or "") != (expected["source_url"] or ""):
                    continue
                if (note["author"] or "") != (expected["new_author"] or ""):
                    continue
                if (note["note_type"] or "") != (expected["note_type"] or ""):
                    continue
                conn.execute(
                    "UPDATE research_notes SET title = ?, content = ?, author = ? WHERE id = ?",
                    (
                        expected["old_title"],
                        expected["old_content"],
                        expected["old_author"],
                        note["id"],
                    ),
                )
                break
        for media in item["media"]:
            if media["old_caption"] == media["new_caption"]:
                continue
            conn.execute(
                "UPDATE problem_media SET caption = ? WHERE problem_id = ? AND url = ? AND caption = ?",
                (media["old_caption"], problem_id, media["url"], media["new_caption"]),
            )
        for call in item["calls"]:
            if call["old_title"] == call["new_title"] and call["old_hint"] == call["new_hint"]:
                continue
            conn.execute(
                "UPDATE open_calls SET title = ?, brief_hint = ? "
                "WHERE problem_id = ? AND title = ? AND brief_hint = ?",
                (
                    call["old_title"],
                    call["old_hint"],
                    problem_id,
                    call["new_title"],
                    call["new_hint"],
                ),
            )
        for thread in item.get("threads") or []:
            if thread["old_title"] == thread["new_title"] and thread["old_body"] == thread["new_body"]:
                continue
            conn.execute(
                "UPDATE threads SET title = ?, body = ? WHERE problem_id = ? AND title = ? AND body = ?",
                (
                    thread["old_title"],
                    thread["old_body"],
                    problem_id,
                    thread["new_title"],
                    thread["new_body"],
                ),
            )
    for comment in REWRITES.get("comments") or []:
        if comment["old_body"] == comment["new_body"]:
            continue
        conn.execute(
            "UPDATE comments SET body = ? WHERE body = ? AND user_id = ("
            "SELECT id FROM users WHERE handle = ?"
            ") AND thread_id IN ("
            "SELECT t.id FROM threads t JOIN problems p ON p.id = t.problem_id "
            "WHERE p.slug = ?"
            ")",
            (
                comment["old_body"],
                comment["new_body"],
                comment["author"],
                comment["slug"],
            ),
        )
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_KEY,))
    conn.execute(
        "DELETE FROM schema_meta WHERE key = ?",
        ("copy_plain_language_b2",),
    )
    conn.execute(
        "DELETE FROM schema_meta WHERE key = ?",
        ("copy_plain_language_b2v2",),
    )
    conn.execute(
        "DELETE FROM schema_meta WHERE key = ?",
        ("copy_plain_language_b2v3",),
    )
    conn.execute(
        "DELETE FROM schema_meta WHERE key = ?",
        ("copy_plain_language_b3",),
    )
    conn.execute(
        "DELETE FROM schema_meta WHERE key = ?",
        ("copy_plain_language_b3v2",),
    )
    conn.execute(
        "DELETE FROM schema_meta WHERE key = ?",
        ("copy_plain_language_b3v3",),
    )
    conn.execute(
        "DELETE FROM schema_meta WHERE key = ?",
        ("copy_plain_language_b3v4",),
    )
    conn.execute(
        "DELETE FROM schema_meta WHERE key = ?",
        ("copy_plain_language_b4",),
    )
    conn.execute(
        "DELETE FROM schema_meta WHERE key = ?",
        ("copy_plain_language_b4v2",),
    )
    conn.execute(
        "DELETE FROM schema_meta WHERE key = ?",
        ("copy_plain_language_b4v3",),
    )
    conn.execute(
        "DELETE FROM schema_meta WHERE key = ?",
        ("copy_plain_language_b1v2",),
    )
    conn.execute(
        "DELETE FROM schema_meta WHERE key = ?",
        ("copy_plain_language_b1",),
    )
    conn.execute(
        "DELETE FROM schema_meta WHERE key = ?",
        ("copy_plain_language_catalog_v1",),
    )
    conn.commit()
    conn.close()
