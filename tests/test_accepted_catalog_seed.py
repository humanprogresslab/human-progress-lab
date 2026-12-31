"""Accepted revised-batch catalog seed: presence, exclusions, idempotency."""
from __future__ import annotations

import sqlite3

from app import create_app
from app.catalog_50 import CATALOG_PROBLEMS
from app.config import TestConfig
from app.db import NOTE_TYPES, PRIORITIES, STAGES, STATUSES, init_db
from app.seed_accepted_catalog import (
    ACCEPTED_CATALOG_SEED_KEY,
    EXISTING_BOTTLENECK_NOTES,
    EXISTING_PROBLEM_UPDATES,
    NEW_PROBLEMS,
    NEW_PROBLEM_SLUGS,
    REJECTED_EXISTING_PROBLEM_UPDATES,
    REJECTED_GRANTS,
    SKIPPED_DUPLICATE_CANDIDATES,
    catalog_description,
)
from app.seed_catalog_updates import BIOSECURITY_EXPANSION_5
from app.seed_data import SAMPLE_PROBLEMS
from conftest import query, strip_accepted_catalog_seed

ALLOWED_DOMAINS = {
    "Biosecurity", "Climate", "Education", "Energy", "Food",
    "Health", "Infrastructure", "Materials", "Robotics", "Water & Sanitation",
}
BASELINE_SLUGS = (
    {p["slug"] for p in CATALOG_PROBLEMS}
    | {p["slug"] for p in BIOSECURITY_EXPANSION_5}
)


def _count(db_path, table):
    return query(db_path, f"SELECT COUNT(*) AS c FROM {table}")[0]["c"]


def _notes_for_slug(db_path, slug):
    return query(
        db_path,
        "SELECT n.title, n.note_type, n.source_url, n.content FROM research_notes n "
        "JOIN problems p ON p.id = n.problem_id WHERE p.slug = ? ORDER BY n.id",
        (slug,),
    )


def test_accepted_seed_source_is_valid():
    assert len(NEW_PROBLEMS) == 21
    assert len(NEW_PROBLEM_SLUGS) == len(set(NEW_PROBLEM_SLUGS))
    assert set(NEW_PROBLEM_SLUGS).isdisjoint(BASELINE_SLUGS)
    assert len(EXISTING_BOTTLENECK_NOTES) == 59
    assert len(EXISTING_PROBLEM_UPDATES) == 12
    assert len(REJECTED_EXISTING_PROBLEM_UPDATES) == 3
    assert {item["problem_id"] for item in REJECTED_EXISTING_PROBLEM_UPDATES} == {19, 30, 37}
    assert {g["grant_name"] for g in REJECTED_GRANTS} == {
        "Wellcome Discovery Awards",
        "Grand Solutions 2027 (Phase 1): Green research, technology and innovation",
    }
    for problem in NEW_PROBLEMS:
        assert problem["domain"] in ALLOWED_DOMAINS
        assert problem["status"] in STATUSES
        assert problem["priority"] in PRIORITIES
        assert problem["stage"] in STAGES
        assert 0 <= problem["progress"] <= 100
        bottlenecks = [n for n in problem["research_notes"] if n["note_type"] == "Bottleneck"]
        assert len(bottlenecks) == 1, problem["slug"]
        assert len(bottlenecks[0]["title"]) <= 180
        assert "Existing work:" in catalog_description(problem)
        for note in problem["research_notes"]:
            assert note["note_type"] in NOTE_TYPES
            assert note["title"].strip()
    sample_slugs = {
        "antimicrobial-resistance",
        "long-duration-energy-storage",
        "foundational-learning-in-low-income-countries",
        "safe-drinking-water-and-sanitation-access",
        "carbon-dioxide-removal-at-scale",
        "pandemic-early-detection-and-rapid-response",
    }
    existing_slugs = BASELINE_SLUGS | sample_slugs
    for note in EXISTING_BOTTLENECK_NOTES + EXISTING_PROBLEM_UPDATES:
        assert note["slug"] in existing_slugs
        assert note["title"].strip()
        if note["note_type"] == "Bottleneck":
            assert len(note["title"]) <= 180
    rejected_titles = {item["title"] for item in REJECTED_EXISTING_PROBLEM_UPDATES}
    update_titles = {item["title"] for item in EXISTING_PROBLEM_UPDATES}
    assert rejected_titles.isdisjoint(update_titles)
    skipped_urls = {item["candidate_url"] for item in SKIPPED_DUPLICATE_CANDIDATES}
    seeded_update_urls = {n.get("source_url") for n in EXISTING_PROBLEM_UPDATES}
    assert skipped_urls.isdisjoint(seeded_update_urls)


def test_fresh_db_seeds_accepted_catalog_and_preserves_existing(db_path):
    client = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True).test_client()
    rows = query(db_path, "SELECT id, slug, title FROM problems ORDER BY id")
    assert len(rows) == 97
    slugs = {r["slug"] for r in rows}
    assert set(NEW_PROBLEM_SLUGS) <= slugs
    original_titles = {p["title"] for p in SAMPLE_PROBLEMS}
    assert original_titles <= {r["title"] for r in rows}
    assert {p["slug"] for p in CATALOG_PROBLEMS} <= slugs
    assert {p["slug"] for p in BIOSECURITY_EXPANSION_5} <= slugs

    for problem in NEW_PROBLEMS:
        row = query(db_path, "SELECT domain, status, description FROM problems WHERE slug = ?", (problem["slug"],))[0]
        assert row["domain"] == problem["domain"]
        assert row["status"] == problem["status"]
        assert "Existing work:" in row["description"]
        notes = _notes_for_slug(db_path, problem["slug"])
        titles = {n["title"] for n in notes}
        from app.content_review import NOTE_REWRITES, polish_text

        rewritten = {
            (item["slug"], item["old_title"]): item.get("new_title") or item["old_title"]
            for item in NOTE_REWRITES
        }
        for note in problem["research_notes"]:
            expected = rewritten.get((problem["slug"], note["title"]), polish_text(note["title"]))
            from plain_copy import shown_note_title

            shown = shown_note_title(problem["slug"], expected)
            shown_seed = shown_note_title(problem["slug"], note["title"])
            assert (
                note["title"] in titles
                or expected in titles
                or shown in titles
                or shown_seed in titles
            )
        assert any(n["note_type"] == "Bottleneck" for n in notes)
        detail = client.get(f"/problems/{problem['slug']}")
        assert detail.status_code == 200
        from plain_copy import shown_problem_title

        assert shown_problem_title(problem["title"]).encode() in detail.data

    for note in EXISTING_BOTTLENECK_NOTES + EXISTING_PROBLEM_UPDATES:
        titles = {n["title"] for n in _notes_for_slug(db_path, note["slug"])}
        from app.content_review import NOTE_REWRITES, polish_text

        rewritten = {
            (item["slug"], item["old_title"]): item.get("new_title") or item["old_title"]
            for item in NOTE_REWRITES
        }
        expected = rewritten.get((note["slug"], note["title"]), polish_text(note["title"]))
        from plain_copy import shown_note_title

        shown = shown_note_title(note["slug"], expected)
        shown_seed = shown_note_title(note["slug"], note["title"])
        assert (
            note["title"] in titles
            or expected in titles
            or shown in titles
            or shown_seed in titles
        ), (note["slug"], note["title"])

    all_titles = {r["title"] for r in query(db_path, "SELECT title FROM research_notes")}
    all_urls = {r["source_url"] for r in query(db_path, "SELECT source_url FROM research_notes")}
    for item in REJECTED_EXISTING_PROBLEM_UPDATES:
        assert item["title"] not in all_titles
    for item in SKIPPED_DUPLICATE_CANDIDATES:
        # Skipped candidates were omitted because they were already live or out of
        # scope; this seed must not add them as new update titles.
        assert item["candidate_url"] not in {
            n.get("source_url") for n in EXISTING_PROBLEM_UPDATES
        }

    tables = {row[0] for row in query(db_path, "SELECT name FROM sqlite_master WHERE type='table'")}
    assert "grants" in tables
    grant_hits = query(
        db_path,
        "SELECT title FROM research_notes WHERE title LIKE ? OR content LIKE ?",
        ("%Wellcome Discovery Awards%", "%Wellcome Discovery Awards%"),
    )
    assert grant_hits == []
    if_denmark = query(
        db_path,
        "SELECT title FROM research_notes WHERE title LIKE ? OR content LIKE ?",
        ("%Grand Solutions 2027%", "%Grand Solutions 2027%"),
    )
    assert if_denmark == []
    heat_auction = query(
        db_path,
        "SELECT title FROM research_notes WHERE title LIKE ? OR content LIKE ?",
        ("%IF26 Heat Auction%", "%IF26 Heat Auction%"),
    )
    assert heat_auction == []

    leak = _notes_for_slug(db_path, "finding-and-fixing-hidden-leaks-in-urban-water-networks")
    leak_bn = next(n for n in leak if n["note_type"] == "Bottleneck")
    assert "Environmental Research Letters, 2022" in leak_bn["content"]
    assert "https://iopscience.iop.org/article/10.1088/1748-9326/ac54cb" not in leak_bn["content"]
    assert leak_bn["source_url"] == (
        "https://documents1.worldbank.org/curated/en/539681593009432732/pdf/Guidance-Note.pdf"
    )

    assert query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (ACCEPTED_CATALOG_SEED_KEY,))[0][0] == "done"
    home = client.get("/")
    assert home.status_code == 200
    metrics = client.get("/api/metrics").get_json()
    assert metrics["total_problems"] == 97


def test_upgrade_from_61_problem_db_adds_accepted_items_once(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    strip_accepted_catalog_seed(db_path)
    before = [tuple(r) for r in query(db_path, "SELECT id, slug, title FROM problems ORDER BY id")]
    before_notes = [tuple(r) for r in query(db_path, "SELECT id, problem_id, title FROM research_notes ORDER BY id")]
    assert len(before) == 61

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    after = [tuple(r) for r in query(db_path, "SELECT id, slug, title FROM problems ORDER BY id")]
    from plain_copy import shown_note_title, shown_problem_title

    slug_by_id = {row[0]: row[1] for row in before}
    assert [(row[0], row[1], shown_problem_title(row[2])) for row in before] == after[:61]
    assert len(after) == 97
    after_notes = [tuple(r) for r in query(db_path, "SELECT id, problem_id, title FROM research_notes ORDER BY id")]
    assert [
        (row[0], row[1], shown_note_title(slug_by_id[row[1]], row[2]))
        for row in before_notes
    ] == after_notes[: len(before_notes)]

    problems = _count(db_path, "problems")
    notes = _count(db_path, "research_notes")
    media = _count(db_path, "problem_media")
    with app.app_context():
        assert init_db() == "no changes"
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    assert _count(db_path, "problems") == problems == 97
    assert _count(db_path, "research_notes") == notes
    assert _count(db_path, "problem_media") == media
    dupes = query(db_path, "SELECT slug FROM problems GROUP BY slug HAVING COUNT(*) > 1")
    assert dupes == []
    note_dupes = query(
        db_path,
        "SELECT problem_id, title FROM research_notes GROUP BY problem_id, title HAVING COUNT(*) > 1",
    )
    assert note_dupes == []


def test_accepted_catalog_not_seeded_when_sample_seeding_disabled(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=False)
    assert _count(db_path, "problems") == 0
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (ACCEPTED_CATALOG_SEED_KEY,)) == []


def test_deleted_accepted_problem_is_not_reseeded(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    conn = sqlite3.connect(db_path)
    conn.execute("DELETE FROM problems WHERE slug = ?", (NEW_PROBLEM_SLUGS[0],))
    conn.commit()
    conn.close()
    with app.app_context():
        assert init_db() == "no changes"
    assert _count(db_path, "problems") == 96
