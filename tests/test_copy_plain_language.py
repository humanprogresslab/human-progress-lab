"""Fingerprint-safe plain-language catalog migration."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from app import create_app
from app.config import TestConfig
from app.copy_plain_language import (
    COPY_PLAIN_LANGUAGE_B1_KEY,
    COPY_PLAIN_LANGUAGE_B1V2_KEY,
    COPY_PLAIN_LANGUAGE_KEY,
    apply_copy_plain_language,
)
from app.db import connect, init_db
from conftest import query

REWRITES = json.loads(
    (Path(__file__).resolve().parent.parent / "app" / "copy_plain_language_rewrites.json").read_text()
)
SAMPLE = next(item for item in REWRITES["problems"] if item["old_title"] != item["new_title"])
NOTE_SAMPLE = next(
    note
    for item in REWRITES["problems"]
    for note in item["notes"]
    if (note["old_title"], note["old_content"], note["old_author"])
    != (note["new_title"], note["new_content"], note["new_author"])
)
NOTE_SLUG = next(
    item["slug"]
    for item in REWRITES["problems"]
    if NOTE_SAMPLE in item["notes"]
)


def _seeded(db_path):
    return create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)


def test_fresh_seed_contains_plain_language_copy_and_marker(db_path):
    _seeded(db_path)
    assert query(db_path, "SELECT COUNT(*) AS c FROM problems")[0]["c"] == 98
    assert (
        query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_KEY,))[0][0]
        == "done"
    )
    row = query(
        db_path,
        "SELECT title, description FROM problems WHERE slug = ?",
        (SAMPLE["slug"],),
    )[0]
    assert row["title"] == SAMPLE["new_title"]
    assert row["description"] == SAMPLE["new_description"]
    later = query(db_path, "SELECT title FROM problems WHERE id = 26")[0]
    assert later["title"] == "Destroying per- and polyfluoroalkyl substances (PFAS), the 'forever chemicals,' in water and waste"
    rewritten = query(db_path, "SELECT title FROM problems WHERE id = 73")[0]
    assert rewritten["title"] == (
        "Preventing snakebite deaths and disability with lab-made and AI-designed antivenoms"
    )
    from app.copy_plain_language import (
        COPY_PLAIN_LANGUAGE_B2_KEY,
        COPY_PLAIN_LANGUAGE_B2V2_KEY,
        COPY_PLAIN_LANGUAGE_B2V3_KEY,
    )
    assert (
        query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B2_KEY,))[0][0]
        == "done"
    )
    assert (
        query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B2V2_KEY,))[0][0]
        == "done"
    )
    assert (
        query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B2V3_KEY,))[0][0]
        == "done"
    )


def test_plain_language_upgrade_rewrites_exact_originals_only(db_path):
    _seeded(db_path)
    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE problems SET title = ?, description = ? WHERE slug = ?",
        (SAMPLE["old_title"], SAMPLE["old_description"], SAMPLE["slug"]),
    )
    conn.execute(
        "UPDATE research_notes SET title = ?, content = ?, author = ? "
        "WHERE title = ? AND content = ?",
        (
            NOTE_SAMPLE["old_title"],
            NOTE_SAMPLE["old_content"],
            NOTE_SAMPLE["old_author"],
            NOTE_SAMPLE["new_title"],
            NOTE_SAMPLE["new_content"],
        ),
    )
    curator_slug = SAMPLE["slug"]
    # A second problem keeps a curator edit and must stay untouched.
    other = next(item for item in REWRITES["problems"] if item["slug"] != SAMPLE["slug"])
    conn.execute(
        "UPDATE problems SET description = ? WHERE slug = ?",
        ("Curator kept this plain-language summary.", other["slug"]),
    )
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_KEY,))
    conn.commit()
    conn.close()

    _seeded(db_path)
    row = query(
        db_path,
        "SELECT title, description FROM problems WHERE slug = ?",
        (SAMPLE["slug"],),
    )[0]
    assert row["title"] == SAMPLE["new_title"]
    assert row["description"] == SAMPLE["new_description"]
    notes = query(
        db_path,
        "SELECT n.title, n.content, n.author FROM research_notes n "
        "JOIN problems p ON p.id = n.problem_id WHERE p.slug = ?",
        (NOTE_SLUG,),
    )
    assert any(
        note["title"] == NOTE_SAMPLE["new_title"]
        and note["content"] == NOTE_SAMPLE["new_content"]
        and note["author"] == NOTE_SAMPLE["new_author"]
        for note in notes
    )
    kept = query(
        db_path,
        "SELECT description FROM problems WHERE slug = ?",
        (other["slug"],),
    )[0]["description"]
    assert kept == "Curator kept this plain-language summary."
    assert curator_slug == SAMPLE["slug"]


def test_plain_language_leaves_curator_edited_notes(db_path):
    _seeded(db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    problem_id = conn.execute(
        "SELECT id FROM problems WHERE slug = ?", (NOTE_SLUG,)
    ).fetchone()["id"]
    conn.execute(
        "UPDATE research_notes SET title = ?, content = ?, author = ? "
        "WHERE problem_id = ? AND title = ?",
        (
            NOTE_SAMPLE["old_title"],
            "Curator rewrote this note body.",
            NOTE_SAMPLE["old_author"],
            problem_id,
            NOTE_SAMPLE["new_title"],
        ),
    )
    conn.execute(
        "INSERT INTO research_notes (problem_id, title, note_type, content, source_url, author, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, ?, ?, '2026-12-30T00:00:00Z', '2026-12-30T00:00:00Z')",
        (
            problem_id,
            "Curator added a separate note",
            NOTE_SAMPLE["note_type"],
            "Curator kept this extra note.",
            NOTE_SAMPLE["source_url"],
            "Curator",
        ),
    )
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_KEY,))
    conn.commit()
    conn.close()

    _seeded(db_path)
    notes = query(
        db_path,
        "SELECT n.title, n.content, n.author FROM research_notes n "
        "JOIN problems p ON p.id = n.problem_id WHERE p.slug = ?",
        (NOTE_SLUG,),
    )
    edited = next(note for note in notes if note["title"] == NOTE_SAMPLE["old_title"])
    assert edited["content"] == "Curator rewrote this note body."
    added = next(note for note in notes if note["title"] == "Curator added a separate note")
    assert added["content"] == "Curator kept this extra note."
    assert added["author"] == "Curator"


def test_plain_language_marker_short_circuits_startup(db_path):
    _seeded(db_path)
    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE problems SET title = ?, description = ? WHERE slug = ?",
        (SAMPLE["old_title"], SAMPLE["old_description"], SAMPLE["slug"]),
    )
    conn.execute(
        "INSERT INTO schema_meta(key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (COPY_PLAIN_LANGUAGE_KEY, "done"),
    )
    conn.commit()
    conn.close()

    app = _seeded(db_path)
    row = query(
        db_path,
        "SELECT title, description FROM problems WHERE slug = ?",
        (SAMPLE["slug"],),
    )[0]
    assert row["title"] == SAMPLE["old_title"]
    assert row["description"] == SAMPLE["old_description"]
    with app.app_context():
        assert init_db() == "no changes"
    conn = connect(str(db_path))
    try:
        assert apply_copy_plain_language(conn) == []
        conn.commit()
    finally:
        conn.close()


def test_plain_language_leaves_identical_comment_from_another_user(db_path):
    _seeded(db_path)
    comment = REWRITES["comments"][0]
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    thread = conn.execute(
        "SELECT t.id FROM threads t JOIN problems p ON p.id = t.problem_id "
        "WHERE p.slug = ? AND t.title = ?",
        (comment["slug"], "More systems adopting teaching at the right level"),
    ).fetchone()
    other = conn.execute(
        "SELECT id FROM users WHERE handle = ?", ("sam_curious",)
    ).fetchone()
    conn.execute(
        "UPDATE comments SET body = ? WHERE body = ? AND user_id = ("
        "SELECT id FROM users WHERE handle = ?"
        ")",
        (comment["old_body"], comment["new_body"], comment["author"]),
    )
    conn.execute(
        "INSERT INTO comments (thread_id, user_id, body, created_at, updated_at) "
        "VALUES (?, ?, ?, '2026-12-30T00:00:00Z', '2026-12-30T00:00:00Z')",
        (thread["id"], other["id"], comment["old_body"]),
    )
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_KEY,))
    conn.commit()
    conn.close()

    _seeded(db_path)
    rows = query(
        db_path,
        "SELECT u.handle, c.body FROM comments c JOIN users u ON u.id = c.user_id "
        "WHERE c.body IN (?, ?)",
        (comment["old_body"], comment["new_body"]),
    )
    bodies = {(row["handle"], row["body"]) for row in rows}
    assert (comment["author"], comment["new_body"]) in bodies
    assert ("sam_curious", comment["old_body"]) in bodies
    assert ("sam_curious", comment["new_body"]) not in bodies


def _catalog_order_snapshot(app, db_path):
    from datetime import date

    from app.atlas import featured_shortlist, recently_updated, select_featured_problem
    from app.db import get_db
    from app.problems import fetch_related_problems

    problems = query(
        db_path,
        "SELECT id, slug, updated_at FROM problems ORDER BY id",
    )
    notes = query(
        db_path,
        "SELECT id, updated_at FROM research_notes ORDER BY id",
    )
    related = {}
    with app.app_context():
        db = get_db()
        for problem in problems:
            row = db.execute(
                "SELECT * FROM problems WHERE id = ?", (problem["id"],)
            ).fetchone()
            related[problem["slug"]] = [
                item["slug"] for item in fetch_related_problems(db, row)
            ]
        featured = select_featured_problem(db, today=date(2026, 12, 30))
        recent = [item["slug"] for item in recently_updated(db)]
        shortlist = list(featured_shortlist())
    return {
        "problem_updated_at": [(row["slug"], row["updated_at"]) for row in problems],
        "note_updated_at": [(row["id"], row["updated_at"]) for row in notes],
        "related": related,
        "featured": None if featured is None else featured["slug"],
        "recent": recent,
        "shortlist": shortlist,
    }


def _rewind_copy_keep_timestamps(db_path):
    from plain_copy import rewind_plain_language

    rewind_plain_language(db_path)


def test_plain_language_migration_preserves_related_and_featured_order(db_path, tmp_path):
    fresh_path = tmp_path / "fresh.db"
    fresh_app = _seeded(fresh_path)
    fresh_after_seed = _catalog_order_snapshot(fresh_app, fresh_path)
    _rewind_copy_keep_timestamps(fresh_path)
    fresh_before = _catalog_order_snapshot(fresh_app, fresh_path)
    fresh_app = _seeded(fresh_path)
    fresh_after = _catalog_order_snapshot(fresh_app, fresh_path)
    assert fresh_before["related"] == fresh_after["related"]
    assert fresh_before["featured"] == fresh_after["featured"]
    assert fresh_before["shortlist"] == fresh_after["shortlist"]
    assert fresh_before["recent"] == fresh_after["recent"]
    assert fresh_before["problem_updated_at"] == fresh_after["problem_updated_at"]
    assert fresh_before["note_updated_at"] == fresh_after["note_updated_at"]
    assert fresh_after_seed["related"] == fresh_after["related"]
    assert fresh_after_seed["featured"] == fresh_after["featured"]

    existing_app = _seeded(db_path)
    _rewind_copy_keep_timestamps(db_path)
    existing_before = _catalog_order_snapshot(existing_app, db_path)
    existing_app = _seeded(db_path)
    existing_after = _catalog_order_snapshot(existing_app, db_path)
    assert existing_before["related"] == existing_after["related"]
    assert existing_before["featured"] == existing_after["featured"]
    assert existing_before["shortlist"] == existing_after["shortlist"]
    assert existing_before["recent"] == existing_after["recent"]
    assert existing_before["problem_updated_at"] == existing_after["problem_updated_at"]
    assert existing_before["note_updated_at"] == existing_after["note_updated_at"]
    rewritten = query(
        db_path,
        "SELECT title FROM problems WHERE slug = ?",
        (SAMPLE["slug"],),
    )[0]["title"]
    assert rewritten == SAMPLE["new_title"]


def test_plain_language_upgrade_is_idempotent(db_path):
    _seeded(db_path)
    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE problems SET title = ?, description = ? WHERE slug = ?",
        (SAMPLE["old_title"], SAMPLE["old_description"], SAMPLE["slug"]),
    )
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_KEY,))
    conn.commit()
    conn.close()

    app = _seeded(db_path)
    snapshot = query(
        db_path,
        "SELECT slug, title, description FROM problems ORDER BY slug",
    )
    with app.app_context():
        assert init_db() == "no changes"
    again = query(
        db_path,
        "SELECT slug, title, description FROM problems ORDER BY slug",
    )
    assert [tuple(row) for row in again] == [tuple(row) for row in snapshot]
    assert query(db_path, "SELECT COUNT(*) AS c FROM problems")[0]["c"] == 98


def test_batch1_marker_upgrade_rewrites_previous_copy_and_keeps_timestamps(db_path):
    _seeded(db_path)
    previous = next(
        note
        for item in REWRITES["problems"]
        for note in item["notes"]
        if note.get("prev_new_content") and note["prev_new_content"] != note["new_content"]
    )
    slug = next(item["slug"] for item in REWRITES["problems"] if previous in item["notes"])
    before = query(
        db_path,
        "SELECT n.id, n.updated_at FROM research_notes n "
        "JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ? AND n.title = ? AND n.content = ?",
        (slug, previous["new_title"], previous["new_content"]),
    )[0]
    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE research_notes SET title = ?, content = ?, author = ? WHERE id = ?",
        (
            previous["prev_new_title"],
            previous["prev_new_content"],
            previous["prev_new_author"],
            before["id"],
        ),
    )
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_KEY,))
    conn.execute(
        "INSERT INTO schema_meta(key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (COPY_PLAIN_LANGUAGE_B1_KEY, "done"),
    )
    conn.commit()
    conn.close()

    _seeded(db_path)
    row = query(
        db_path,
        "SELECT title, content, author, updated_at FROM research_notes WHERE id = ?",
        (before["id"],),
    )[0]
    assert row["title"] == previous["new_title"]
    assert row["content"] == previous["new_content"]
    assert row["author"] == previous["new_author"]
    assert row["updated_at"] == before["updated_at"]
    assert (
        query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_KEY,))[0][0]
        == "done"
    )


def test_b1v2_marker_upgrade_rewrites_fusion_title_and_keeps_timestamps(db_path):
    _seeded(db_path)
    previous = next(
        note
        for item in REWRITES["problems"]
        for note in item["notes"]
        if note.get("prior_b1v2_title")
    )
    slug = next(item["slug"] for item in REWRITES["problems"] if previous in item["notes"])
    before = query(
        db_path,
        "SELECT n.id, n.updated_at FROM research_notes n "
        "JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ? AND n.title = ? AND n.content = ?",
        (slug, previous["new_title"], previous["new_content"]),
    )[0]
    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE research_notes SET title = ?, content = ?, author = ? WHERE id = ?",
        (
            previous["prior_b1v2_title"],
            previous["prior_b1v2_content"],
            previous["prior_b1v2_author"],
            before["id"],
        ),
    )
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_KEY,))
    conn.execute(
        "INSERT INTO schema_meta(key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (COPY_PLAIN_LANGUAGE_B1V2_KEY, "done"),
    )
    conn.commit()
    conn.close()

    _seeded(db_path)
    row = query(
        db_path,
        "SELECT title, content, author, updated_at FROM research_notes WHERE id = ?",
        (before["id"],),
    )[0]
    assert row["title"] == previous["new_title"]
    assert row["content"] == previous["new_content"]
    assert row["author"] == previous["new_author"]
    assert row["updated_at"] == before["updated_at"]
    assert (
        query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_KEY,))[0][0]
        == "done"
    )


def test_batch2_marker_upgrade_rewrites_later_pages_and_keeps_timestamps(db_path):
    from app.copy_plain_language import COPY_PLAIN_LANGUAGE_B2_KEY

    rewrites_b2 = json.loads(
        (Path(__file__).resolve().parent.parent / "app" / "copy_plain_language_rewrites_b2.json").read_text()
    )
    sample = next(item for item in rewrites_b2["problems"] if item["old_title"] != item["new_title"])
    _seeded(db_path)
    before = query(
        db_path,
        "SELECT title, updated_at FROM problems WHERE slug = ?",
        (sample["slug"],),
    )[0]
    untouched_before = query(db_path, "SELECT title, updated_at FROM problems WHERE id = 73")[0]
    batch1_before = query(
        db_path,
        "SELECT title FROM problems WHERE slug = ?",
        (SAMPLE["slug"],),
    )[0]["title"]
    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE problems SET title = ?, description = ? WHERE slug = ?",
        (sample["old_title"], sample["old_description"], sample["slug"]),
    )
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B2_KEY,))
    conn.commit()
    conn.close()

    _seeded(db_path)
    row = query(
        db_path,
        "SELECT title, description, updated_at FROM problems WHERE slug = ?",
        (sample["slug"],),
    )[0]
    assert row["title"] == sample["new_title"]
    assert row["description"] == sample["new_description"]
    assert row["updated_at"] == before["updated_at"]
    untouched = query(db_path, "SELECT title, updated_at FROM problems WHERE id = 73")[0]
    assert untouched["title"] == (
        "Preventing snakebite deaths and disability with lab-made and AI-designed antivenoms"
    )
    assert untouched["updated_at"] == untouched_before["updated_at"]
    assert (
        query(db_path, "SELECT title FROM problems WHERE slug = ?", (SAMPLE["slug"],))[0]["title"]
        == batch1_before
    )
    assert (
        query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B2_KEY,))[0][0]
        == "done"
    )
    assert (
        query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_KEY,))[0][0]
        == "done"
    )


def test_batch2_domain_review_keeps_names_and_quotes_verbatim(db_path):
    _seeded(db_path)
    wildfire = query(
        db_path,
        "SELECT n.title, n.content FROM research_notes n "
        "JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ?",
        ("detecting-wildfires-early-enough-to-stop-them-from-spreading",),
    )
    wildfire_text = " ".join(f"{row['title']} {row['content']}" for row in wildfire)
    assert "Pano AI camera systems" in wildfire_text
    assert "Pano artificial intelligence" not in wildfire_text
    assert "ASME Open Journal of Engineering" in wildfire_text
    arsenic = query(
        db_path,
        "SELECT n.title FROM research_notes n "
        "JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ?",
        ("removing-arsenic-from-drinking-water-with-low-cost-rural-treatment",),
    )
    assert any("RSC Sustainability" in row["title"] for row in arsenic)
    assert not any("Royal Society of Chemistry (RSC) Sustainability" in row["title"] for row in arsenic)
    heat = query(
        db_path,
        "SELECT n.content FROM research_notes n "
        "JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ?",
        ("warning-vulnerable-people-about-dangerous-heat-before-it-strikes",),
    )
    assert any("PLOS Climate" in (row["content"] or "") for row in heat)
    assert not any("Public Library of Science (PLOS) Climate" in (row["content"] or "") for row in heat)
    tutor = query(
        db_path,
        "SELECT n.content FROM research_notes n "
        "JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ?",
        ("giving-every-student-an-effective-personal-ai-tutor",),
    )
    quote = "resemble those from Khan Academy practice without AI assistance."
    assert any(quote in (row["content"] or "") for row in tutor)
    assert not any(
        "without artificial intelligence (AI) assistance" in (row["content"] or "")
        for row in tutor
    )


def test_batch2_review_upgrade_rewrites_previous_copy_and_keeps_timestamps(db_path):
    from app.copy_plain_language import COPY_PLAIN_LANGUAGE_B2V2_KEY

    rewrites_b2 = json.loads(
        (Path(__file__).resolve().parent.parent / "app" / "copy_plain_language_rewrites_b2.json").read_text()
    )
    sample = next(
        note
        for item in rewrites_b2["problems"]
        for note in item["notes"]
        if note.get("prev_new_title") and note["prev_new_title"] != note["new_title"]
    )
    slug = next(item["slug"] for item in rewrites_b2["problems"] if sample in item["notes"])
    _seeded(db_path)
    before = query(
        db_path,
        "SELECT n.id, n.updated_at FROM research_notes n "
        "JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ? AND n.title = ? AND n.content = ?",
        (slug, sample["new_title"], sample["new_content"]),
    )[0]
    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE research_notes SET title = ?, content = ?, author = ? WHERE id = ?",
        (
            sample["prev_new_title"],
            sample["prev_new_content"],
            sample["prev_new_author"],
            before["id"],
        ),
    )
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B2V2_KEY,))
    conn.commit()
    conn.close()

    _seeded(db_path)
    row = query(
        db_path,
        "SELECT title, content, author, updated_at FROM research_notes WHERE id = ?",
        (before["id"],),
    )[0]
    assert row["title"] == sample["new_title"]
    assert row["content"] == sample["new_content"]
    assert row["author"] == sample["new_author"]
    assert row["updated_at"] == before["updated_at"]
    assert (
        query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B2V2_KEY,))[0][0]
        == "done"
    )


def _catalog_copy_outside_batch2(db_path):
    problems = query(
        db_path,
        "SELECT id, slug, title, description, updated_at FROM problems "
        "WHERE id < 25 OR id > 48 ORDER BY id",
    )
    notes = query(
        db_path,
        "SELECT n.id, n.problem_id, n.title, n.content, n.author, n.updated_at "
        "FROM research_notes n JOIN problems p ON p.id = n.problem_id "
        "WHERE p.id < 25 OR p.id > 48 ORDER BY n.id",
    )
    media = query(
        db_path,
        "SELECT m.id, m.problem_id, m.caption FROM problem_media m "
        "JOIN problems p ON p.id = m.problem_id "
        "WHERE p.id < 25 OR p.id > 48 ORDER BY m.id",
    )
    calls = query(
        db_path,
        "SELECT c.id, c.problem_id, c.title, c.brief_hint FROM open_calls c "
        "JOIN problems p ON p.id = c.problem_id "
        "WHERE p.id < 25 OR p.id > 48 ORDER BY c.id",
    )
    return {
        "problems": [dict(row) for row in problems],
        "notes": [dict(row) for row in notes],
        "media": [dict(row) for row in media],
        "calls": [dict(row) for row in calls],
    }


def _rewind_rewrites(conn, problems, *, improved=False):
    for item in problems:
        if improved and item.get("improved_new_description"):
            conn.execute(
                "UPDATE problems SET title = ? WHERE slug = ? AND title = ?",
                (item["old_title"], item["slug"], item["new_title"]),
            )
            conn.execute(
                "UPDATE problems SET description = ? WHERE slug = ? AND description = ?",
                (item["improved_description"], item["slug"], item["improved_new_description"]),
            )
        else:
            conn.execute(
                "UPDATE problems SET title = ?, description = ? WHERE slug = ? AND title = ?",
                (item["old_title"], item["old_description"], item["slug"], item["new_title"]),
            )
        problem_id = conn.execute(
            "SELECT id FROM problems WHERE slug = ?", (item["slug"],)
        ).fetchone()[0]
        for note in item["notes"]:
            conn.execute(
                "UPDATE research_notes SET title = ?, content = ?, author = ? "
                "WHERE problem_id = ? AND source_url = ? AND note_type = ? AND title = ?",
                (
                    note["old_title"],
                    note["old_content"],
                    note["old_author"],
                    problem_id,
                    note["source_url"],
                    note["note_type"],
                    note["new_title"],
                ),
            )
        for media in item["media"]:
            conn.execute(
                "UPDATE problem_media SET caption = ? WHERE problem_id = ? AND url = ? AND caption = ?",
                (media["old_caption"], problem_id, media["url"], media["new_caption"]),
            )
        for call in item["calls"]:
            conn.execute(
                "UPDATE open_calls SET title = ?, brief_hint = ? "
                "WHERE problem_id = ? AND title = ?",
                (call["old_title"], call["old_hint"], problem_id, call["new_title"]),
            )


def test_batch2_migration_leaves_pages_outside_25_to_48_unchanged(db_path):
    from app.copy_plain_language import (
        COPY_PLAIN_LANGUAGE_B2_KEY,
        COPY_PLAIN_LANGUAGE_B2V2_KEY,
        COPY_PLAIN_LANGUAGE_B2V3_KEY,
        COPY_PLAIN_LANGUAGE_B3_KEY,
        COPY_PLAIN_LANGUAGE_B3V2_KEY,
        COPY_PLAIN_LANGUAGE_B3V3_KEY,
        COPY_PLAIN_LANGUAGE_B3V4_KEY,
    )

    rewrites_b2 = json.loads(
        (Path(__file__).resolve().parent.parent / "app" / "copy_plain_language_rewrites_b2.json").read_text()
    )
    rewrites_b3 = json.loads(
        (Path(__file__).resolve().parent.parent / "app" / "copy_plain_language_rewrites_b3.json").read_text()
    )
    _seeded(db_path)
    conn = sqlite3.connect(db_path)
    _rewind_rewrites(conn, rewrites_b3["problems"], improved=True)
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B3_KEY,))
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B3V2_KEY,))
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B3V3_KEY,))
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B3V4_KEY,))
    _rewind_rewrites(conn, rewrites_b2["problems"])
    for key in (
        COPY_PLAIN_LANGUAGE_B2_KEY,
        COPY_PLAIN_LANGUAGE_B2V2_KEY,
        COPY_PLAIN_LANGUAGE_B2V3_KEY,
    ):
        conn.execute("DELETE FROM schema_meta WHERE key = ?", (key,))
    # Hold batch 3 so this check measures batch 2 alone.
    for key in (
        COPY_PLAIN_LANGUAGE_B3_KEY,
        COPY_PLAIN_LANGUAGE_B3V2_KEY,
        COPY_PLAIN_LANGUAGE_B3V3_KEY,
        COPY_PLAIN_LANGUAGE_B3V4_KEY,
    ):
        conn.execute(
            "INSERT OR REPLACE INTO schema_meta (key, value) VALUES (?, ?)",
            (key, "done"),
        )
    conn.commit()
    conn.close()

    before = _catalog_copy_outside_batch2(db_path)
    storage = query(
        db_path,
        "SELECT n.content FROM research_notes n "
        "JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ? AND n.content LIKE ?",
        ("long-duration-energy-storage", "%electrochemical%"),
    )
    assert storage
    assert "chemical reaction to store and release electricity" in storage[0]["content"]
    assert "electricity to drive a chemical change to store and release electricity" not in storage[0]["content"]

    _seeded(db_path)
    after = _catalog_copy_outside_batch2(db_path)
    assert after == before
    page26 = query(db_path, "SELECT title FROM problems WHERE id = 26")[0]
    assert page26["title"].startswith("Destroying per- and polyfluoroalkyl substances (PFAS)")
    page73 = query(db_path, "SELECT title FROM problems WHERE id = 73")[0]
    assert page73["title"] == (
        "Preventing snakebite deaths and disability with lab-made and AI-designed antivenoms"
    )


def test_batch2_qa_upgrade_rewrites_review_copy_and_keeps_timestamps(db_path):
    from app.copy_plain_language import COPY_PLAIN_LANGUAGE_B2V3_KEY

    rewrites_b2 = json.loads(
        (Path(__file__).resolve().parent.parent / "app" / "copy_plain_language_rewrites_b2.json").read_text()
    )
    sample = next(
        note
        for item in rewrites_b2["problems"]
        if item["slug"] == "destroying-pfas-forever-chemicals-in-water-and-waste"
        for note in item["notes"]
        if note.get("prev_new_title") and note["prev_new_title"] != note["new_title"]
    )
    _seeded(db_path)
    before = query(
        db_path,
        "SELECT n.id, n.updated_at FROM research_notes n "
        "JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ? AND n.title = ?",
        ("destroying-pfas-forever-chemicals-in-water-and-waste", sample["new_title"]),
    )[0]
    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE research_notes SET title = ?, content = ?, author = ? WHERE id = ?",
        (
            sample["prev_new_title"],
            sample["prev_new_content"],
            sample["prev_new_author"],
            before["id"],
        ),
    )
    conn.execute(
        "UPDATE research_notes SET content = ? WHERE content = ?",
        (
            "Industry council tracking long-duration energy storage technologies "
            "(thermal, mechanical, electrochemical, meaning batteries and other storage "
            "that use electricity to drive a chemical change to store and release electricity, "
            "and chemical) and deployment pathways.",
            "Industry council tracking long-duration energy storage technologies "
            "(thermal, mechanical, electrochemical, meaning batteries and other storage "
            "that use a chemical reaction to store and release electricity, "
            "and chemical) and deployment pathways.",
        ),
    )
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B2V3_KEY,))
    conn.commit()
    conn.close()

    _seeded(db_path)
    row = query(
        db_path,
        "SELECT title, content, updated_at FROM research_notes WHERE id = ?",
        (before["id"],),
    )[0]
    assert row["title"] == sample["new_title"]
    assert "Destruction technologies like" in row["title"]
    assert "breaking chemicals down with extremely hot, high-pressure water" in row["title"]
    assert row["updated_at"] == before["updated_at"]
    storage = query(
        db_path,
        "SELECT content FROM research_notes WHERE content LIKE ?",
        ("%electrochemical, meaning batteries%",),
    )[0]
    assert "chemical reaction to store and release electricity" in storage["content"]
    assert (
        query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B2V3_KEY,))[0][0]
        == "done"
    )


def _catalog_copy_outside_batch3(db_path):
    excluded = (
        "recycling-hard-to-recycle-pet-plastics-with-engineered-enzymes",
        "producing-low-carbon-cement-and-concrete-at-commercial-scale",
    )
    problems = query(
        db_path,
        "SELECT id, slug, title, description, updated_at FROM problems "
        "WHERE (id < 49 OR id > 72) AND slug NOT IN (?, ?) ORDER BY id",
        excluded,
    )
    notes = query(
        db_path,
        "SELECT n.id, n.problem_id, n.title, n.content, n.author, n.updated_at "
        "FROM research_notes n JOIN problems p ON p.id = n.problem_id "
        "WHERE (p.id < 49 OR p.id > 72) AND p.slug NOT IN (?, ?) ORDER BY n.id",
        excluded,
    )
    media = query(
        db_path,
        "SELECT m.id, m.problem_id, m.caption FROM problem_media m "
        "JOIN problems p ON p.id = m.problem_id "
        "WHERE (p.id < 49 OR p.id > 72) AND p.slug NOT IN (?, ?) ORDER BY m.id",
        excluded,
    )
    calls = query(
        db_path,
        "SELECT c.id, c.problem_id, c.title, c.brief_hint FROM open_calls c "
        "JOIN problems p ON p.id = c.problem_id "
        "WHERE (p.id < 49 OR p.id > 72) AND p.slug NOT IN (?, ?) ORDER BY c.id",
        excluded,
    )
    return {
        "problems": [dict(row) for row in problems],
        "notes": [dict(row) for row in notes],
        "media": [dict(row) for row in media],
        "calls": [dict(row) for row in calls],
    }


def test_batch3_migration_leaves_pages_outside_the_batch_unchanged(db_path):
    from app.copy_plain_language import (
        COPY_PLAIN_LANGUAGE_B3_KEY,
        COPY_PLAIN_LANGUAGE_B3V2_KEY,
        COPY_PLAIN_LANGUAGE_B3V3_KEY,
        COPY_PLAIN_LANGUAGE_B3V4_KEY,
    )
    from app.page_improvements import ITEM2_TEXT, ITEM6_GLOSS, ITEM6_TEXT

    rewrites_b3 = json.loads(
        (Path(__file__).resolve().parent.parent / "app" / "copy_plain_language_rewrites_b3.json").read_text()
    )
    _seeded(db_path)
    conn = sqlite3.connect(db_path)
    _rewind_rewrites(conn, rewrites_b3["problems"], improved=True)
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B3_KEY,))
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B3V2_KEY,))
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B3V3_KEY,))
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B3V4_KEY,))
    conn.commit()
    conn.close()

    before = _catalog_copy_outside_batch3(db_path)
    _seeded(db_path)
    after = _catalog_copy_outside_batch3(db_path)
    assert after == before

    pet = query(
        db_path,
        "SELECT title, description FROM problems WHERE slug = ?",
        ("recycling-hard-to-recycle-pet-plastics-with-engineered-enzymes",),
    )[0]
    assert pet["title"] == "Recycling hard-to-recycle polyethylene terephthalate (PET) plastics with engineered enzymes"
    assert pet["description"].startswith(
        "Engineered enzymes, meaning lab-designed proteins that drive chemical reactions,"
    )
    cement = query(
        db_path,
        "SELECT n.content FROM research_notes n JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ? AND n.content LIKE ?",
        ("producing-low-carbon-cement-and-concrete-at-commercial-scale", "%concrete accelerator%"),
    )
    assert cement
    assert cement[0]["content"].startswith(
        "December 2026 concrete accelerator findings from RMI, a nonprofit energy research group, highlight"
    )

    grid = query(
        db_path,
        "SELECT description FROM problems WHERE slug = ?",
        ("connecting-new-clean-power-and-storage-to-the-grid-faster",),
    )[0]["description"]
    malaria = query(
        db_path,
        "SELECT description FROM problems WHERE slug = ?",
        ("eliminating-malaria-with-next-generation-vaccines-and-vector-control",),
    )[0]["description"]
    assert ITEM6_TEXT in grid
    assert ITEM6_GLOSS in grid
    from app.mustfix_copy import MALARIA_NEW_DESCRIPTION, MALARIA_STUDY_PARENTHETICAL

    assert malaria == MALARIA_NEW_DESCRIPTION
    assert MALARIA_STUDY_PARENTHETICAL in malaria
    assert ITEM2_TEXT not in malaria
    assert (
        query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B3_KEY,))[0][0]
        == "done"
    )


def test_batch3_upgrade_rewrites_exact_originals_and_keeps_timestamps(db_path):
    from app.copy_plain_language import (
        COPY_PLAIN_LANGUAGE_B3_KEY,
        COPY_PLAIN_LANGUAGE_B3V2_KEY,
        COPY_PLAIN_LANGUAGE_B3V3_KEY,
        COPY_PLAIN_LANGUAGE_B3V4_KEY,
    )

    rewrites_b3 = json.loads(
        (Path(__file__).resolve().parent.parent / "app" / "copy_plain_language_rewrites_b3.json").read_text()
    )
    sample = next(
        item
        for item in rewrites_b3["problems"]
        if item["slug"] == "making-speech-technology-work-for-low-resource-languages"
    )
    _seeded(db_path)
    before = query(
        db_path,
        "SELECT title, updated_at FROM problems WHERE slug = ?",
        (sample["slug"],),
    )[0]
    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE problems SET title = ?, description = ? WHERE slug = ?",
        (sample["old_title"], sample["old_description"], sample["slug"]),
    )
    conn.execute(
        "UPDATE problems SET description = ? WHERE slug = ?",
        ("Curator kept this overview.", "helping-blind-and-low-vision-people-understand-the-visual-world-with-ai"),
    )
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B3_KEY,))
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B3V2_KEY,))
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B3V3_KEY,))
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B3V4_KEY,))
    conn.commit()
    conn.close()

    _seeded(db_path)
    row = query(
        db_path,
        "SELECT title, description, updated_at FROM problems WHERE slug = ?",
        (sample["slug"],),
    )[0]
    assert row["title"] == sample["new_title"]
    assert row["description"] == sample["new_description"]
    assert row["updated_at"] == before["updated_at"]
    curator = query(
        db_path,
        "SELECT description FROM problems WHERE slug = ?",
        ("helping-blind-and-low-vision-people-understand-the-visual-world-with-ai",),
    )[0]
    assert curator["description"] == "Curator kept this overview."


def test_batch3_review_upgrade_rewrites_first_batch3_wording_and_keeps_timestamps(db_path):
    from app.copy_plain_language import (
        COPY_PLAIN_LANGUAGE_B3V2_KEY,
        COPY_PLAIN_LANGUAGE_B3V3_KEY,
        COPY_PLAIN_LANGUAGE_B3V4_KEY,
    )

    rewrites_b3 = json.loads(
        (Path(__file__).resolve().parent.parent / "app" / "copy_plain_language_rewrites_b3.json").read_text()
    )
    sample = next(
        item
        for item in rewrites_b3["problems"]
        if item["slug"] == "decarbonizing-ocean-shipping-with-green-methanol-ammonia-and-wind-propulsion"
    )
    _seeded(db_path)
    before = query(
        db_path,
        "SELECT updated_at FROM problems WHERE slug = ?",
        (sample["slug"],),
    )[0]
    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE problems SET description = ? WHERE slug = ?",
        (sample["prev_new_description"], sample["slug"]),
    )
    conn.execute(
        "UPDATE problems SET description = ? WHERE slug = ?",
        ("Curator kept this shipping overview.", "scaling-sustainable-aviation-fuel-beyond-waste-oils-with-e-fuels-and-atj"),
    )
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B3V2_KEY,))
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B3V3_KEY,))
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B3V4_KEY,))
    conn.commit()
    conn.close()

    _seeded(db_path)
    row = query(
        db_path,
        "SELECT description, updated_at FROM problems WHERE slug = ?",
        (sample["slug"],),
    )[0]
    assert row["description"] == sample["new_description"]
    assert "green e-fuels, meaning synthetic fuels made with renewable electricity" in row["description"]
    assert row["updated_at"] == before["updated_at"]
    curator = query(
        db_path,
        "SELECT description FROM problems WHERE slug = ?",
        ("scaling-sustainable-aviation-fuel-beyond-waste-oils-with-e-fuels-and-atj",),
    )[0]
    assert curator["description"] == "Curator kept this shipping overview."
    assert (
        query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B3V2_KEY,))[0][0]
        == "done"
    )


def test_batch3_qa_upgrade_explains_remaining_jargon_and_keeps_timestamps(db_path):
    from app.copy_plain_language import COPY_PLAIN_LANGUAGE_B3V3_KEY, COPY_PLAIN_LANGUAGE_B3V4_KEY

    rewrites_b3 = json.loads(
        (Path(__file__).resolve().parent.parent / "app" / "copy_plain_language_rewrites_b3.json").read_text()
    )
    sample = next(
        item
        for item in rewrites_b3["problems"]
        if item["slug"] == "helping-blind-and-low-vision-people-understand-the-visual-world-with-ai"
    )
    note = sample["notes"][3]
    _seeded(db_path)
    before = query(
        db_path,
        "SELECT n.updated_at FROM research_notes n JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ? AND n.title = ?",
        (sample["slug"], note["new_title"]),
    )[0]
    cement_note = next(
        item["notes"][0]
        for item in rewrites_b3["problems"]
        if item["slug"] == "producing-low-carbon-cement-and-concrete-at-commercial-scale"
    )
    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE research_notes SET title = ? WHERE title = ?",
        (note["prior_v2_title"], note["new_title"]),
    )
    conn.execute(
        "UPDATE research_notes SET content = ? WHERE content = ?",
        (cement_note["prior_v2_content"], cement_note["new_content"]),
    )
    conn.execute(
        "UPDATE research_notes SET title = ? WHERE title = ?",
        (
            "Curator kept this bottleneck.",
            next(
                item["notes"][3]["new_title"]
                for item in rewrites_b3["problems"]
                if item["slug"] == "stopping-illegal-unreported-and-unregulated-fishing-with-satellite-tracking-and-ai"
            ),
        ),
    )
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B3V3_KEY,))
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B3V4_KEY,))
    conn.commit()
    conn.close()

    _seeded(db_path)
    row = query(
        db_path,
        "SELECT n.title, n.updated_at FROM research_notes n JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ? AND n.source_url = ?",
        (sample["slug"], note["source_url"]),
    )[0]
    assert row["title"] == note["new_title"]
    assert "camera-aiming friction, meaning the difficulty users have pointing the phone camera at the right thing" in row["title"]
    assert row["updated_at"] == before["updated_at"]
    curator = query(
        db_path,
        "SELECT n.title FROM research_notes n JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ? AND n.title = ?",
        (
            "stopping-illegal-unreported-and-unregulated-fishing-with-satellite-tracking-and-ai",
            "Curator kept this bottleneck.",
        ),
    )
    assert curator
    cement = query(
        db_path,
        "SELECT n.content FROM research_notes n JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ? AND n.content LIKE ?",
        ("producing-low-carbon-cement-and-concrete-at-commercial-scale", "%concrete accelerator%"),
    )[0]
    assert cement["content"].startswith(
        "December 2026 concrete accelerator findings from RMI, a nonprofit energy research group, highlight"
    )
    assert (
        query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B3V3_KEY,))[0][0]
        == "done"
    )


def _catalog_copy_outside_batch4(db_path):
    problems = query(
        db_path,
        "SELECT id, slug, title, description, updated_at FROM problems "
        "WHERE id < 73 ORDER BY id",
    )
    notes = query(
        db_path,
        "SELECT n.id, n.problem_id, n.title, n.content, n.author, n.updated_at "
        "FROM research_notes n JOIN problems p ON p.id = n.problem_id "
        "WHERE p.id < 73 ORDER BY n.id",
    )
    media = query(
        db_path,
        "SELECT m.id, m.problem_id, m.caption FROM problem_media m "
        "JOIN problems p ON p.id = m.problem_id "
        "WHERE p.id < 73 ORDER BY m.id",
    )
    calls = query(
        db_path,
        "SELECT c.id, c.problem_id, c.title, c.brief_hint FROM open_calls c "
        "JOIN problems p ON p.id = c.problem_id "
        "WHERE p.id < 73 ORDER BY c.id",
    )
    return {
        "problems": [dict(row) for row in problems],
        "notes": [dict(row) for row in notes],
        "media": [dict(row) for row in media],
        "calls": [dict(row) for row in calls],
    }


def test_batch4_migration_leaves_pages_outside_the_batch_unchanged(db_path):
    from app.copy_plain_language import COPY_PLAIN_LANGUAGE_B4_KEY
    from app.page_improvements import ITEM1_PRELIMINARY, ITEM1_TEXT, ITEM3_TEXT

    rewrites_b4 = json.loads(
        (Path(__file__).resolve().parent.parent / "app" / "copy_plain_language_rewrites_b4.json").read_text()
    )
    _seeded(db_path)
    conn = sqlite3.connect(db_path)
    _rewind_rewrites(conn, rewrites_b4["problems"], improved=True)
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B4_KEY,))
    conn.commit()
    conn.close()

    before = _catalog_copy_outside_batch4(db_path)
    _seeded(db_path)
    after = _catalog_copy_outside_batch4(db_path)
    assert after == before

    textile = query(
        db_path,
        "SELECT description FROM problems WHERE slug = ?",
        ("scaling-textile-to-textile-recycling-to-end-apparel-landfill-waste",),
    )[0]["description"]
    forest = query(
        db_path,
        "SELECT description FROM problems WHERE slug = ?",
        ("halting-deforestation-by-protecting-standing-forests",),
    )[0]["description"]
    assert ITEM3_TEXT in textile
    assert "turned into a lower-value product" in textile
    assert ITEM1_TEXT in forest
    assert ITEM1_PRELIMINARY in forest
    assert "Food and Agriculture Organization (FAO) reported" in forest
    assert (
        query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B4_KEY,))[0][0]
        == "done"
    )


def test_batch4_upgrade_rewrites_exact_originals_and_keeps_timestamps(db_path):
    from app.copy_plain_language import COPY_PLAIN_LANGUAGE_B4_KEY

    rewrites_b4 = json.loads(
        (Path(__file__).resolve().parent.parent / "app" / "copy_plain_language_rewrites_b4.json").read_text()
    )
    sample = next(
        item
        for item in rewrites_b4["problems"]
        if item["slug"]
        == "preventing-deaths-and-disability-from-snakebite-envenoming-with-recombinant-and-ai-designed-antivenoms"
    )
    _seeded(db_path)
    before = query(
        db_path,
        "SELECT title, updated_at FROM problems WHERE slug = ?",
        (sample["slug"],),
    )[0]
    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE problems SET title = ?, description = ? WHERE slug = ?",
        (sample["old_title"], sample["old_description"], sample["slug"]),
    )
    conn.execute(
        "UPDATE problems SET description = ? WHERE slug = ?",
        (
            "Curator kept this overview.",
            "replacing-lead-drinking-water-pipes-faster-with-predictive-mapping-and-lower-cost-removal",
        ),
    )
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B4_KEY,))
    conn.commit()
    conn.close()

    _seeded(db_path)
    row = query(
        db_path,
        "SELECT title, description, updated_at FROM problems WHERE slug = ?",
        (sample["slug"],),
    )[0]
    assert row["title"] == sample["new_title"]
    assert row["description"] == sample["new_description"]
    assert row["updated_at"] == before["updated_at"]
    curator = query(
        db_path,
        "SELECT description FROM problems WHERE slug = ?",
        ("replacing-lead-drinking-water-pipes-faster-with-predictive-mapping-and-lower-cost-removal",),
    )[0]
    assert curator["description"] == "Curator kept this overview."


def test_batch4_review_upgrade_rewrites_previous_copy_and_keeps_timestamps(db_path):
    from app.copy_plain_language import COPY_PLAIN_LANGUAGE_B4V2_KEY

    rewrites_b4 = json.loads(
        (Path(__file__).resolve().parent.parent / "app" / "copy_plain_language_rewrites_b4.json").read_text()
    )
    sample = next(
        item
        for item in rewrites_b4["problems"]
        if item["slug"]
        == "preventing-deaths-and-disability-from-snakebite-envenoming-with-recombinant-and-ai-designed-antivenoms"
    )
    note = sample["notes"][3]
    call = sample["calls"][1]
    _seeded(db_path)
    before = query(
        db_path,
        "SELECT title, updated_at FROM problems WHERE slug = ?",
        (sample["slug"],),
    )[0]
    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE problems SET title = ?, description = ? WHERE slug = ?",
        (sample["prev_new_title"], sample["prev_new_description"], sample["slug"]),
    )
    conn.execute(
        "UPDATE research_notes SET title = ? WHERE problem_id = ("
        "SELECT id FROM problems WHERE slug = ?"
        ") AND title = ?",
        (note["prev_new_title"], sample["slug"], note["new_title"]),
    )
    conn.execute(
        "UPDATE open_calls SET brief_hint = ? WHERE problem_id = ("
        "SELECT id FROM problems WHERE slug = ?"
        ") AND title = ? AND brief_hint = ?",
        (call["prev_new_hint"], sample["slug"], call["new_title"], call["new_hint"]),
    )
    conn.execute(
        "UPDATE problems SET description = ? WHERE slug = ?",
        (
            "Curator kept this overview.",
            "replacing-lead-drinking-water-pipes-faster-with-predictive-mapping-and-lower-cost-removal",
        ),
    )
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B4V2_KEY,))
    conn.commit()
    conn.close()

    _seeded(db_path)
    row = query(
        db_path,
        "SELECT title, description, updated_at FROM problems WHERE slug = ?",
        (sample["slug"],),
    )[0]
    assert row["title"] == sample["new_title"]
    assert row["description"] == sample["new_description"]
    assert row["updated_at"] == before["updated_at"]
    stored_note = query(
        db_path,
        "SELECT n.title FROM research_notes n JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ? AND n.title = ?",
        (sample["slug"], note["new_title"]),
    )
    assert stored_note
    stored_call = query(
        db_path,
        "SELECT c.brief_hint FROM open_calls c JOIN problems p ON p.id = c.problem_id "
        "WHERE p.slug = ? AND c.title = ?",
        (sample["slug"], call["new_title"]),
    )[0]
    assert stored_call["brief_hint"] == call["new_hint"]
    curator = query(
        db_path,
        "SELECT description FROM problems WHERE slug = ?",
        ("replacing-lead-drinking-water-pipes-faster-with-predictive-mapping-and-lower-cost-removal",),
    )[0]
    assert curator["description"] == "Curator kept this overview."
    assert (
        query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B4V2_KEY,))[0][0]
        == "done"
    )


def test_batch4_qa_upgrade_rewrites_previous_descriptions_and_keeps_timestamps(db_path):
    from app.copy_plain_language import COPY_PLAIN_LANGUAGE_B4V3_KEY

    rewrites_b4 = json.loads(
        (Path(__file__).resolve().parent.parent / "app" / "copy_plain_language_rewrites_b4.json").read_text()
    )
    slugs = (
        "phasing-down-super-polluting-hfc-refrigerants-with-low-gwp-and-efficient-cooling",
        "expanding-access-to-sickle-cell-screening-pediatric-hydroxyurea-and-curative-therapies",
        "diagnosing-and-curing-hepatitis-c-with-direct-acting-antivirals",
    )
    samples = [item for item in rewrites_b4["problems"] if item["slug"] in slugs]
    _seeded(db_path)
    before = {
        row["slug"]: row["updated_at"]
        for row in query(
            db_path,
            "SELECT slug, updated_at FROM problems WHERE slug IN (?, ?, ?)",
            slugs,
        )
    }
    conn = sqlite3.connect(db_path)
    for sample in samples:
        conn.execute(
            "UPDATE problems SET description = ? WHERE slug = ?",
            (sample["prev_new_description"], sample["slug"]),
        )
    conn.execute(
        "UPDATE problems SET description = ? WHERE slug = ?",
        (
            "Curator kept this overview.",
            "replacing-lead-drinking-water-pipes-faster-with-predictive-mapping-and-lower-cost-removal",
        ),
    )
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B4V3_KEY,))
    conn.commit()
    conn.close()

    _seeded(db_path)
    for sample in samples:
        row = query(
            db_path,
            "SELECT description, updated_at FROM problems WHERE slug = ?",
            (sample["slug"],),
        )[0]
        assert row["description"] == sample["new_description"]
        assert row["updated_at"] == before[sample["slug"]]
    curator = query(
        db_path,
        "SELECT description FROM problems WHERE slug = ?",
        ("replacing-lead-drinking-water-pipes-faster-with-predictive-mapping-and-lower-cost-removal",),
    )[0]
    assert curator["description"] == "Curator kept this overview."
    assert (
        query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (COPY_PLAIN_LANGUAGE_B4V3_KEY,))[0][0]
        == "done"
    )

