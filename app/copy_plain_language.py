"""Plain-language catalog copy for existing databases.

Fresh databases seed the updated catalog text. Existing databases still hold
the previous wording, so this module rewrites matching rows once.
``copy_plain_language_b1v3`` is checked first: if the marker exists, batch 1
is skipped. A database from main, or one that only has
``copy_plain_language_b1`` or ``copy_plain_language_b1v2``, still receives
batch 1. Batch 1 covers problem ids 1–24. Batch 2 uses the marker
``copy_plain_language_b2`` and covers problem ids 25–48. Batch 2 still runs
when batch 1 is already marked done. Later markers ``copy_plain_language_b2v2``
and ``copy_plain_language_b2v3`` apply review wording on databases that already
stored an earlier batch 2 rewrite. Batch 3 uses the marker
``copy_plain_language_b3`` and covers problem ids 49–72, plus the batch 2
follow-ups on the PET title and the cement note. Batch 3 still runs when
batch 2 is already marked done. A later marker ``copy_plain_language_b3v2``
applies the domain-review wording on databases that already stored the first
batch 3 rewrite. ``copy_plain_language_b3v3`` then explains the remaining
jargon flagged in QA. ``copy_plain_language_b3v4`` then replaces the
desalination open-question hint when the stored hint still equals the
previous exact string. On the grid and malaria pages, batch 3
rewrites the older overview and leaves the later research sentences unchanged.
Batch 4 uses the marker ``copy_plain_language_b4`` and covers problem ids
73–95. Batch 4 still runs when batch 3 is already marked done. A later
marker ``copy_plain_language_b4v2`` applies the domain-review wording on
databases that already stored the previous batch 4 rewrite. A later
marker ``copy_plain_language_b4v3`` applies the QA wording on databases
that already stored the domain-review rewrite. On the
textile and deforestation pages, batch 4 rewrites the older overview and
leaves the later research sentences unchanged.

A problem title or description is rewritten only when the stored text still
equals the seeded original. Notes are rewritten only when title, text, source
URL, author, and type all match the seeded original, or the batch-1 wording
already stored by ``copy_plain_language_b1``. Captions, open questions,
and demo posts follow the same exact-match rule. Demo comments are rewritten
only when author, problem, and body all match the seeded comment. Copy-only
rewrites leave ``updated_at`` unchanged. Curator-edited or curator-added
content stays untouched.

Compatible with SQLite and PostgreSQL.
"""
from __future__ import annotations

import json
from pathlib import Path

COPY_PLAIN_LANGUAGE_KEY = "copy_plain_language_b1v3"
COPY_PLAIN_LANGUAGE_B1_KEY = "copy_plain_language_b1"
COPY_PLAIN_LANGUAGE_B1V2_KEY = "copy_plain_language_b1v2"
COPY_PLAIN_LANGUAGE_B2_KEY = "copy_plain_language_b2"
COPY_PLAIN_LANGUAGE_B2V2_KEY = "copy_plain_language_b2v2"
COPY_PLAIN_LANGUAGE_B2V3_KEY = "copy_plain_language_b2v3"
COPY_PLAIN_LANGUAGE_B3_KEY = "copy_plain_language_b3"
COPY_PLAIN_LANGUAGE_B3V2_KEY = "copy_plain_language_b3v2"
COPY_PLAIN_LANGUAGE_B3V3_KEY = "copy_plain_language_b3v3"
COPY_PLAIN_LANGUAGE_B3V4_KEY = "copy_plain_language_b3v4"
COPY_PLAIN_LANGUAGE_B4_KEY = "copy_plain_language_b4"
COPY_PLAIN_LANGUAGE_B4V2_KEY = "copy_plain_language_b4v2"
COPY_PLAIN_LANGUAGE_B4V3_KEY = "copy_plain_language_b4v3"
_REWRITES_PATH = Path(__file__).with_name("copy_plain_language_rewrites.json")
_REWRITES_B2_PATH = Path(__file__).with_name("copy_plain_language_rewrites_b2.json")
_REWRITES_B3_PATH = Path(__file__).with_name("copy_plain_language_rewrites_b3.json")
_REWRITES_B4_PATH = Path(__file__).with_name("copy_plain_language_rewrites_b4.json")
_B1_ELECTROCHEMICAL_OLD = (
    "Industry council tracking long-duration energy storage technologies "
    "(thermal, mechanical, electrochemical, meaning batteries and other storage "
    "that use a chemical reaction to store and release electricity, and chemical) "
    "and deployment pathways."
)
_B1_ELECTROCHEMICAL_NEW = (
    "Industry council tracking long-duration energy storage technologies "
    "(thermal, mechanical, electrochemical, meaning batteries and other storage "
    "that use electricity to drive a chemical change to store and release electricity, "
    "and chemical) and deployment pathways."
)


def _load_rewrites() -> dict:
    return json.loads(_REWRITES_PATH.read_text())


def _load_rewrites_b2() -> dict:
    return json.loads(_REWRITES_B2_PATH.read_text())


def _load_rewrites_b3() -> dict:
    return json.loads(_REWRITES_B3_PATH.read_text())


def _load_rewrites_b4() -> dict:
    return json.loads(_REWRITES_B4_PATH.read_text())


def _tables(conn) -> set[str]:
    from .db import _tables as db_tables

    return db_tables(conn)


def _meta(conn, key):
    from .db import _meta as db_meta

    return db_meta(conn, key)


def _set_meta(conn, key, value):
    from .db import _set_meta as db_set_meta

    db_set_meta(conn, key, value)


def _rewrite_problem(conn, item) -> int:
    row = conn.execute(
        "SELECT id, title, description FROM problems WHERE slug = ?",
        (item["slug"],),
    ).fetchone()
    if row is None:
        return 0
    updated = 0
    title = row["title"] or ""
    description = row["description"] or ""
    new_title = title
    new_description = description
    if title == item["old_title"] and item["new_title"] != item["old_title"]:
        new_title = item["new_title"]
    elif (
        item.get("prev_new_title")
        and title == item["prev_new_title"]
        and item["new_title"] != item["prev_new_title"]
    ):
        new_title = item["new_title"]
    if (
        description == item["old_description"]
        and item["new_description"] != item["old_description"]
    ):
        new_description = item["new_description"]
    elif (
        item.get("prev_new_description")
        and description == item["prev_new_description"]
        and item["new_description"] != item["prev_new_description"]
    ):
        new_description = item["new_description"]
    elif (
        item.get("improved_description")
        and description == item["improved_description"]
        and item.get("improved_new_description")
        and item["improved_new_description"] != item["improved_description"]
    ):
        new_description = item["improved_new_description"]
    if new_title != title or new_description != description:
        # Keep updated_at unchanged so related-problem order and homepage
        # featured order stay the same after a copy-only rewrite.
        conn.execute(
            "UPDATE problems SET title = ?, description = ? WHERE id = ?",
            (new_title, new_description, row["id"]),
        )
        updated += 1
    return updated


def _note_fingerprint_matches(note, expected, title_key, content_key, author_key) -> bool:
    return (
        (note["title"] or "") == (expected.get(title_key) or "")
        and (note["content"] or "") == (expected.get(content_key) or "")
        and (note["source_url"] or "") == (expected["source_url"] or "")
        and (note["author"] or "") == (expected.get(author_key) or "")
        and (note["note_type"] or "") == (expected["note_type"] or "")
    )


def _rewrite_notes(conn, problem_id, notes) -> int:
    updated = 0
    rows = conn.execute(
        "SELECT id, title, content, source_url, author, note_type FROM research_notes "
        "WHERE problem_id = ? ORDER BY id",
        (problem_id,),
    ).fetchall()
    for expected in notes:
        for note in rows:
            matched_original = _note_fingerprint_matches(
                note, expected, "old_title", "old_content", "old_author"
            )
            matched_previous = "prev_new_title" in expected and _note_fingerprint_matches(
                note, expected, "prev_new_title", "prev_new_content", "prev_new_author"
            )
            matched_prior_v2 = "prior_v2_title" in expected and _note_fingerprint_matches(
                note, expected, "prior_v2_title", "prior_v2_content", "prior_v2_author"
            )
            matched_prior_b1v2 = "prior_b1v2_title" in expected and _note_fingerprint_matches(
                note, expected, "prior_b1v2_title", "prior_b1v2_content", "prior_b1v2_author"
            )
            if (
                not matched_original
                and not matched_previous
                and not matched_prior_v2
                and not matched_prior_b1v2
            ):
                continue
            if (
                (note["title"] or "") == (expected["new_title"] or "")
                and (note["content"] or "") == (expected["new_content"] or "")
                and (note["author"] or "") == (expected["new_author"] or "")
            ):
                break
            if (
                matched_original
                and expected["new_title"] == expected["old_title"]
                and expected["new_content"] == expected["old_content"]
                and expected["new_author"] == expected["old_author"]
            ):
                break
            # Keep updated_at unchanged so related-problem order and homepage
            # featured order stay the same after a copy-only rewrite.
            conn.execute(
                "UPDATE research_notes SET title = ?, content = ?, author = ? "
                "WHERE id = ?",
                (
                    expected["new_title"],
                    expected["new_content"],
                    expected["new_author"],
                    note["id"],
                ),
            )
            updated += 1
            break
    return updated


def _rewrite_media(conn, problem_id, media) -> int:
    if "problem_media" not in _tables(conn):
        return 0
    updated = 0
    for item in media:
        if item["old_caption"] == item["new_caption"] and item.get("prev_new_caption") in (None, item["new_caption"]):
            continue
        cur = conn.execute(
            "UPDATE problem_media SET caption = ? WHERE problem_id = ? AND url = ? AND caption = ?",
            (item["new_caption"], problem_id, item["url"], item["old_caption"]),
        )
        updated += cur.rowcount or 0
        if item.get("prev_new_caption") and item["prev_new_caption"] != item["new_caption"]:
            cur = conn.execute(
                "UPDATE problem_media SET caption = ? WHERE problem_id = ? AND url = ? AND caption = ?",
                (item["new_caption"], problem_id, item["url"], item["prev_new_caption"]),
            )
            updated += cur.rowcount or 0
    return updated


def _rewrite_calls(conn, problem_id, calls) -> int:
    if "open_calls" not in _tables(conn):
        return 0
    updated = 0
    for item in calls:
        if (
            item["old_title"] == item["new_title"]
            and item["old_hint"] == item["new_hint"]
            and item.get("prev_new_hint") in (None, item["new_hint"])
            and item.get("prev_new_title") in (None, item["new_title"])
        ):
            continue
        cur = conn.execute(
            "UPDATE open_calls SET title = ?, brief_hint = ? "
            "WHERE problem_id = ? AND title = ? AND brief_hint = ?",
            (
                item["new_title"],
                item["new_hint"],
                problem_id,
                item["old_title"],
                item["old_hint"],
            ),
        )
        updated += cur.rowcount or 0
        prev_title = item.get("prev_new_title") or item["new_title"]
        prev_hint = item.get("prev_new_hint") or item["new_hint"]
        if prev_title != item["new_title"] or prev_hint != item["new_hint"]:
            cur = conn.execute(
                "UPDATE open_calls SET title = ?, brief_hint = ? "
                "WHERE problem_id = ? AND title = ? AND brief_hint = ?",
                (
                    item["new_title"],
                    item["new_hint"],
                    problem_id,
                    prev_title,
                    prev_hint,
                ),
            )
            updated += cur.rowcount or 0
    return updated


def _rewrite_threads(conn, problem_id, threads) -> int:
    if "threads" not in _tables(conn):
        return 0
    updated = 0
    for item in threads:
        if item["old_title"] == item["new_title"] and item["old_body"] == item["new_body"]:
            continue
        cur = conn.execute(
            "UPDATE threads SET title = ?, body = ? "
            "WHERE problem_id = ? AND title = ? AND body = ?",
            (
                item["new_title"],
                item["new_body"],
                problem_id,
                item["old_title"],
                item["old_body"],
            ),
        )
        updated += cur.rowcount or 0
    return updated


def _rewrite_comments(conn, comments) -> int:
    if "comments" not in _tables(conn) or "users" not in _tables(conn):
        return 0
    updated = 0
    for item in comments:
        if item["old_body"] == item["new_body"]:
            continue
        # Match the seeded demo comment by author, problem, and body.
        # An identical sentence from another user stays untouched.
        cur = conn.execute(
            "UPDATE comments SET body = ? WHERE body = ? AND user_id = ("
            "SELECT id FROM users WHERE handle = ?"
            ") AND thread_id IN ("
            "SELECT t.id FROM threads t JOIN problems p ON p.id = t.problem_id "
            "WHERE p.slug = ?"
            ")",
            (item["new_body"], item["old_body"], item["author"], item["slug"]),
        )
        updated += cur.rowcount or 0
    return updated


def _apply_payload(conn, payload) -> int:
    updated = 0
    for item in payload["problems"]:
        updated += _rewrite_problem(conn, item)
        row = conn.execute(
            "SELECT id FROM problems WHERE slug = ?",
            (item["slug"],),
        ).fetchone()
        if row is None:
            continue
        problem_id = row["id"]
        changed = 0
        changed += _rewrite_notes(conn, problem_id, item["notes"])
        changed += _rewrite_media(conn, problem_id, item["media"])
        changed += _rewrite_calls(conn, problem_id, item["calls"])
        changed += _rewrite_threads(conn, problem_id, item.get("threads") or [])
        if changed:
            updated += changed
    updated += _rewrite_comments(conn, payload.get("comments") or [])
    return updated


def _restore_batch1_electrochemical_gloss(conn) -> int:
    """Undo the batch-2 edit that changed the batch-1 storage note."""
    cur = conn.execute(
        "UPDATE research_notes SET content = ? WHERE content = ?",
        (_B1_ELECTROCHEMICAL_OLD, _B1_ELECTROCHEMICAL_NEW),
    )
    return cur.rowcount or 0


def apply_copy_plain_language(conn) -> list[str]:
    """Rewrite catalog copy in place, once per batch marker.

    Batch 1 returns immediately when ``copy_plain_language_b1v3`` is already set.
    Batch 2 still runs when ``copy_plain_language_b2`` is absent, including on
    databases that already applied batch 1.
    """
    tables = _tables(conn)
    if "problems" not in tables or "research_notes" not in tables:
        return []
    actions = []
    if "schema_meta" not in tables or _meta(conn, COPY_PLAIN_LANGUAGE_KEY) is None:
        updated = _apply_payload(conn, _load_rewrites())
        if "schema_meta" in tables:
            _set_meta(conn, COPY_PLAIN_LANGUAGE_KEY, "done")
        if updated:
            actions.append(f"rewrote plain-language catalog copy on {updated} rows")
    if "schema_meta" not in tables or _meta(conn, COPY_PLAIN_LANGUAGE_B2_KEY) is None:
        updated = _apply_payload(conn, _load_rewrites_b2())
        if "schema_meta" in tables:
            _set_meta(conn, COPY_PLAIN_LANGUAGE_B2_KEY, "done")
        if updated:
            actions.append(f"rewrote batch 2 plain-language catalog copy on {updated} rows")
    if "schema_meta" not in tables or _meta(conn, COPY_PLAIN_LANGUAGE_B2V2_KEY) is None:
        updated = _apply_payload(conn, _load_rewrites_b2())
        if "schema_meta" in tables:
            _set_meta(conn, COPY_PLAIN_LANGUAGE_B2V2_KEY, "done")
        if updated:
            actions.append(f"revised batch 2 plain-language catalog copy on {updated} rows")
    if "schema_meta" not in tables or _meta(conn, COPY_PLAIN_LANGUAGE_B2V3_KEY) is None:
        updated = _apply_payload(conn, _load_rewrites_b2())
        restored = _restore_batch1_electrochemical_gloss(conn)
        if "schema_meta" in tables:
            _set_meta(conn, COPY_PLAIN_LANGUAGE_B2V3_KEY, "done")
        if updated:
            actions.append(f"revised batch 2 plain-language catalog copy on {updated} rows")
        if restored:
            actions.append("restored the batch 1 long-duration storage note")
    if "schema_meta" not in tables or _meta(conn, COPY_PLAIN_LANGUAGE_B3_KEY) is None:
        updated = _apply_payload(conn, _load_rewrites_b3())
        if "schema_meta" in tables:
            _set_meta(conn, COPY_PLAIN_LANGUAGE_B3_KEY, "done")
        if updated:
            actions.append(f"rewrote batch 3 plain-language catalog copy on {updated} rows")
    if "schema_meta" not in tables or _meta(conn, COPY_PLAIN_LANGUAGE_B3V2_KEY) is None:
        updated = _apply_payload(conn, _load_rewrites_b3())
        if "schema_meta" in tables:
            _set_meta(conn, COPY_PLAIN_LANGUAGE_B3V2_KEY, "done")
        if updated:
            actions.append(f"revised batch 3 plain-language catalog copy on {updated} rows")
    if "schema_meta" not in tables or _meta(conn, COPY_PLAIN_LANGUAGE_B3V3_KEY) is None:
        updated = _apply_payload(conn, _load_rewrites_b3())
        if "schema_meta" in tables:
            _set_meta(conn, COPY_PLAIN_LANGUAGE_B3V3_KEY, "done")
        if updated:
            actions.append(f"revised batch 3 plain-language catalog copy on {updated} rows")
    if "schema_meta" not in tables or _meta(conn, COPY_PLAIN_LANGUAGE_B3V4_KEY) is None:
        updated = _apply_payload(conn, _load_rewrites_b3())
        if "schema_meta" in tables:
            _set_meta(conn, COPY_PLAIN_LANGUAGE_B3V4_KEY, "done")
        if updated:
            actions.append(f"revised batch 3 plain-language catalog copy on {updated} rows")
    if "schema_meta" not in tables or _meta(conn, COPY_PLAIN_LANGUAGE_B4_KEY) is None:
        updated = _apply_payload(conn, _load_rewrites_b4())
        if "schema_meta" in tables:
            _set_meta(conn, COPY_PLAIN_LANGUAGE_B4_KEY, "done")
        if updated:
            actions.append(f"rewrote batch 4 plain-language catalog copy on {updated} rows")
    if "schema_meta" not in tables or _meta(conn, COPY_PLAIN_LANGUAGE_B4V2_KEY) is None:
        updated = _apply_payload(conn, _load_rewrites_b4())
        if "schema_meta" in tables:
            _set_meta(conn, COPY_PLAIN_LANGUAGE_B4V2_KEY, "done")
        if updated:
            actions.append(f"revised batch 4 plain-language catalog copy on {updated} rows")
    if "schema_meta" not in tables or _meta(conn, COPY_PLAIN_LANGUAGE_B4V3_KEY) is None:
        updated = _apply_payload(conn, _load_rewrites_b4())
        if "schema_meta" in tables:
            _set_meta(conn, COPY_PLAIN_LANGUAGE_B4V3_KEY, "done")
        if updated:
            actions.append(f"revised batch 4 plain-language catalog copy on {updated} rows")
    return actions
