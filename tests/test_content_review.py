"""Dec 27–28 content review: dates, notes, copy, empty states, and DB upgrades."""
from __future__ import annotations

import re
import sqlite3
from datetime import datetime

from app import create_app
from app.config import TestConfig
from app.content_review import (
    CONTENT_REVIEW_KEY,
    FRAGMENT_DELETES,
    NOTE_REWRITES,
    apply_content_review_fixes,
    note_body_duplicates_heading,
)
from app.db import connect, init_db
from conftest import query, without_jsonld, without_short_answer

ALLOWED_LOWERCASE_STARTS = ("iRAP", "dsm-firmenich")
SENTENCE_END = re.compile(r"[.!?]$")
META_RE = re.compile(
    r'<meta (?:name|property)="(?:description|og:description|twitter:description)" content="([^"]*)">'
)


def _seeded(db_path):
    return create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)


def _parse_day(value: str) -> str:
    raw = str(value or "")
    match = re.match(r"^(\d{4}-\d{2}-\d{2})", raw)
    return match.group(1) if match else ""


def test_problem_updated_dates_are_not_older_than_newest_note(db_path):
    client = _seeded(db_path).test_client()
    stale = []
    for problem in query(db_path, "SELECT id, slug, updated_at FROM problems"):
        newest = query(
            db_path,
            "SELECT MAX(updated_at) AS u, MAX(created_at) AS c FROM research_notes WHERE problem_id = ?",
            (problem["id"],),
        )[0]
        latest_note = max(newest["u"] or "", newest["c"] or "")
        if latest_note and (problem["updated_at"] or "") < latest_note:
            stale.append(problem["slug"])
        page = client.get(f"/problems/{problem['slug']}").get_data(as_text=True)
        displayed = re.search(r"<dt>Updated</dt><dd>([^<]+)</dd>", page)
        assert displayed, problem["slug"]
        if latest_note:
            note_day = datetime.strptime(_parse_day(latest_note), "%Y-%m-%d")
            shown = datetime.strptime(displayed.group(1), "%b %d, %Y")
            assert shown.date() >= note_day.date(), problem["slug"]
            citation = re.search(r'id="cite-citation"[^>]*>([^<]+)', page)
            if citation and "Updated " in citation.group(1):
                cite_day = re.search(r"Updated ([A-Z][a-z]{2} \d{1,2}, \d{4})", citation.group(1))
                assert cite_day, problem["slug"]
                assert datetime.strptime(cite_day.group(1), "%b %d, %Y").date() >= note_day.date()
    assert stale == []


def test_fragment_and_lowercase_notes_are_rewritten(db_path):
    _seeded(db_path)
    titles = [row["title"] for row in query(db_path, "SELECT title FROM research_notes")]
    for item in FRAGMENT_DELETES:
        assert item["title"] not in titles
    for item in NOTE_REWRITES:
        if item.get("new_title"):
            assert item["old_title"] not in titles or item["old_title"] == item["new_title"]
            if item["old_title"] != item.get("new_title"):
                from plain_copy import shown_note_title

                shown = shown_note_title(item["slug"], item["new_title"])
                assert item["new_title"] in titles or shown in titles
    leftover = [
        title
        for title in titles
        if title[:1].islower() and not title.startswith(ALLOWED_LOWERCASE_STARTS)
    ]
    assert leftover == []


def test_note_bodies_do_not_repeat_headings(db_path):
    client = _seeded(db_path).test_client()
    duplicates = [
        (row["id"], row["title"])
        for row in query(db_path, "SELECT id, title, content FROM research_notes")
        if note_body_duplicates_heading(row["title"], row["content"])
    ]
    assert duplicates == []
    html = without_short_answer(without_jsonld(client.get(
        "/problems/helping-smallholder-farmers-use-the-right-fertilizer-with-fast-low-cost-soil-tes"
    ).get_data(as_text=True)))
    heading = "AgroCares SoilCares handheld nutrient scanner with smartphone app"
    assert heading in html
    assert html.count(heading) == 1
    assert "Used by farmers and agri-service providers in Africa and elsewhere." in html


def test_claimed_and_answered_empty_states(db_path):
    client = _seeded(db_path).test_client()
    claimed = client.get("/open-questions?status=claimed").get_data(as_text=True)
    answered = client.get("/open-questions?status=answered").get_data(as_text=True)
    assert "0 claimed questions matching your filters" in claimed
    assert "0 answered questions matching your filters" in answered
    assert "0 open questions matching your filters" not in claimed
    assert "0 open questions matching your filters" not in answered


def test_all_problem_meta_descriptions_are_complete_sentences(db_path):
    client = _seeded(db_path).test_client()
    slugs = [row["slug"] for row in query(db_path, "SELECT slug FROM problems ORDER BY id")]
    assert len(slugs) == 95
    for slug in slugs:
        html = client.get(f"/problems/{slug}").get_data(as_text=True)
        descriptions = META_RE.findall(html)
        assert len(descriptions) >= 3, slug
        for desc in descriptions:
            assert desc, slug
            assert "…" not in desc and "..." not in desc, (slug, desc)
            assert SENTENCE_END.search(desc), (slug, desc)
            assert not desc.endswith(" and."), (slug, desc)


def test_labels_and_contribution_copy(db_path):
    client = _seeded(db_path).test_client()
    home = client.get("/").get_data(as_text=True)
    assert ">All stages</option>" in home
    assert 'name="stage"' in home
    assert ">In Progress</option>" not in home
    detail = client.get("/problems/antimicrobial-resistance").get_data(as_text=True)
    assert "Back to catalog" in detail
    assert "Back to tracker" not in detail
    assert "Media &amp; visuals" in detail or "Media & visuals" in detail
    assert "Research note" in detail
    assert "Help map what’s blocking progress here. A short sourced answer (150–400 words) is reviewed, added to this problem’s public record, and credited to you." in detail
    assert "Pick one, write a sourced note, and it becomes part of the record." not in detail
    assert "Log in or create an account to add a community post." in detail
    assert "Sign in or create an account to start a thread." not in detail
    signup = client.get("/signup").get_data(as_text=True)
    assert "Which best describes you?" in signup
    assert "I am a…" not in signup


def test_upgrade_from_pre_review_database_is_idempotent(db_path):
    _seeded(db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    soil_id = conn.execute(
        "SELECT id FROM problems WHERE slug = ?",
        ("helping-smallholder-farmers-use-the-right-fertilizer-with-fast-low-cost-soil-tes",),
    ).fetchone()[0]
    conn.execute(
        "UPDATE research_notes SET title = ?, content = ? WHERE problem_id = ? AND title = ?",
        (
            "AgroCares SoilCares handheld nutrient scanner with smartphone app",
            "AgroCares SoilCares handheld nutrient scanner with smartphone app.",
            soil_id,
            "AgroCares SoilCares handheld nutrient scanner with smartphone app",
        ),
    )
    conn.execute(
        "INSERT INTO research_notes (problem_id, title, note_type, content, source_url, author, created_at, updated_at) "
        "VALUES (?, ?, 'Existing Work', ?, ?, 'Human Progress Lab', '2026-12-27T00:00:00Z', '2026-12-27T00:00:00Z')",
        (
            soil_id,
            "used by farmers and agri-service providers in Africa and elsewhere",
            "used by farmers and agri-service providers in Africa and elsewhere.",
            "https://example.com/agrocares",
        ),
    )
    conn.execute(
        "UPDATE problems SET description = ?, updated_at = ? WHERE slug = ?",
        (
            "Thermal energy storage ('thermal batteries') from companies like Rondo Energy and Antora Energy charge on low-cost intermittent renewable electricity.",
            "2026-12-20T00:00:00Z",
            "electrifying-industrial-process-heat-with-thermal-batteries-and-high-temperature-heat-pumps",
        ),
    )
    conn.execute(
        "UPDATE research_notes SET created_at = ?, updated_at = ? WHERE problem_id = ("
        "SELECT id FROM problems WHERE slug = ?)",
        (
            "2026-12-27T12:00:00Z",
            "2026-12-27T12:00:00Z",
            "electrifying-industrial-process-heat-with-thermal-batteries-and-high-temperature-heat-pumps",
        ),
    )
    conn.execute(
        "INSERT INTO problems (slug, title, description, domain, status, priority, stage, progress, created_at, updated_at) "
        "VALUES ('curator-kept-problem', 'Curator kept problem', 'Keep this row.', 'Health', 'Open', 'Low', 'Exploring', 5, '2026-12-28T00:00:00Z', '2026-12-28T00:00:00Z')"
    )
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (CONTENT_REVIEW_KEY,))
    before_problems = conn.execute("SELECT COUNT(*) FROM problems").fetchone()[0]
    conn.commit()
    conn.close()

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    titles = {row["title"] for row in query(db_path, "SELECT title FROM research_notes")}
    assert "used by farmers and agri-service providers in Africa and elsewhere" not in titles
    agro = query(
        db_path,
        "SELECT content FROM research_notes WHERE title = ?",
        ("AgroCares SoilCares handheld nutrient scanner with smartphone app",),
    )[0]
    assert (agro["content"] or "") == "Used by farmers and agri-service providers in Africa and elsewhere."
    heat = query(
        db_path,
        "SELECT description, updated_at FROM problems WHERE slug = ?",
        ("electrifying-industrial-process-heat-with-thermal-batteries-and-high-temperature-heat-pumps",),
    )[0]
    assert "Thermal energy storage systems" in heat["description"]
    assert heat["updated_at"] >= "2026-12-27T12:00:00Z"
    assert query(db_path, "SELECT COUNT(*) AS c FROM problems")[0]["c"] == before_problems
    assert query(db_path, "SELECT title FROM problems WHERE slug = 'curator-kept-problem'")[0]["title"] == (
        "Curator kept problem"
    )
    catalog = query(
        db_path,
        "SELECT COUNT(*) AS c FROM problems WHERE slug != 'curator-kept-problem'",
    )[0]["c"]
    assert catalog == 95

    with app.app_context():
        assert init_db() == "no changes"
    again = query(
        db_path,
        "SELECT description FROM problems WHERE slug = ?",
        ("electrifying-industrial-process-heat-with-thermal-batteries-and-high-temperature-heat-pumps",),
    )[0]
    assert again["description"] == heat["description"]


def test_content_review_direct_apply_on_sqlite(db_path):
    _seeded(db_path)
    conn = connect(str(db_path))
    try:
        actions = apply_content_review_fixes(conn)
        conn.commit()
        assert actions == []
    finally:
        conn.close()
