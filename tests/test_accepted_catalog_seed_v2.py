"""Accepted batch 004/005/006-r2 catalog seed: presence, exclusions, idempotency."""
from __future__ import annotations

import html as html_lib
import sqlite3
from urllib.parse import quote

from app import create_app
from app.config import TestConfig
from app.content_review import polish_text
from app.db import NOTE_TYPES, PRIORITIES, STAGES, STATUSES, init_db
from app.seed_accepted_catalog_v2 import (
    ACCEPTED_CATALOG_SEED_V2_KEY,
    EXISTING_BOTTLENECK_NOTES,
    EXISTING_PROBLEM_UPDATES,
    GRANTS,
    MEDIA_UPDATES,
    NEW_PROBLEMS,
    NEW_PROBLEM_SLUGS,
    REJECTED_GRANTS,
    SKIPPED_DUPLICATE_CANDIDATES,
    WATCHLIST_GRANTS,
    catalog_description,
)
from conftest import query, strip_accepted_catalog_seed

ALLOWED_DOMAINS = {
    "Biosecurity", "Climate", "Education", "Energy", "Food",
    "Health", "Infrastructure", "Materials", "Robotics", "Water & Sanitation",
}


def _count(db_path, table):
    return query(db_path, f"SELECT COUNT(*) AS c FROM {table}")[0]["c"]


def _notes_for_slug(db_path, slug):
    return query(
        db_path,
        "SELECT n.title, n.note_type, n.source_url, n.content FROM research_notes n "
        "JOIN problems p ON p.id = n.problem_id WHERE p.slug = ? ORDER BY n.id",
        (slug,),
    )


def test_v2_seed_source_is_valid():
    assert len(NEW_PROBLEMS) == 13
    assert len(NEW_PROBLEM_SLUGS) == len(set(NEW_PROBLEM_SLUGS))
    assert len(EXISTING_BOTTLENECK_NOTES) == 2
    assert len(EXISTING_PROBLEM_UPDATES) == 11
    assert len(MEDIA_UPDATES) == 1
    assert len(GRANTS) == 8
    assert {g["grant_name"] for g in REJECTED_GRANTS} == {
        "CooperVision Science & Technology Awards — Seedling Award",
    }
    assert {g["grant_name"] for g in WATCHLIST_GRANTS} == {
        "Peatland Restoration Grant Scheme 2027–2029",
    }
    seeded_grant_names = {g["grant_name"] for g in GRANTS}
    assert seeded_grant_names.isdisjoint({g["grant_name"] for g in REJECTED_GRANTS})
    assert seeded_grant_names.isdisjoint({g["grant_name"] for g in WATCHLIST_GRANTS})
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
        assert problem["media"] and problem["media"][0]["url"]
        assert problem["media"][0]["caption"]
        for note in problem["research_notes"]:
            assert note["note_type"] in NOTE_TYPES
            assert note["title"].strip()
            assert note["source_url"]
    skipped_urls = {item["candidate_url"] for item in SKIPPED_DUPLICATE_CANDIDATES}
    seeded_update_urls = {n.get("source_url") for n in EXISTING_PROBLEM_UPDATES}
    assert skipped_urls.isdisjoint(seeded_update_urls)
    cdc = next(g for g in GRANTS if "CDC-RFA-PS-27-0009" in g["grant_name"])
    assert cdc["scope_note"].startswith(
        "Only US state, local, and territorial health departments"
    )
    drown = next(p for p in NEW_PROBLEMS if p["slug"].startswith("preventing-drowning"))
    bottleneck = next(n for n in drown["research_notes"] if n["note_type"] == "Bottleneck")
    assert "Many countries lack national programmes" in bottleneck["title"]
    assert "teaching children to float" in drown["media"][0]["caption"].lower() or (
        "floating" in drown["media"][0]["caption"].lower()
    )


def test_fresh_db_seeds_v2_catalog_grants_and_pages(db_path):
    client = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True).test_client()
    rows = query(db_path, "SELECT id, slug, title FROM problems ORDER BY id")
    assert len(rows) == 99
    slugs = {r["slug"] for r in rows}
    assert set(NEW_PROBLEM_SLUGS) <= slugs

    for problem in NEW_PROBLEMS:
        row = query(
            db_path,
            "SELECT domain, status, description, slug FROM problems WHERE slug = ?",
            (problem["slug"],),
        )[0]
        assert row["slug"] == problem["slug"]
        assert row["domain"] == problem["domain"]
        assert row["status"] == problem["status"]
        notes = _notes_for_slug(db_path, problem["slug"])
        titles = {n["title"] for n in notes}
        urls = {n["source_url"] for n in notes}
        for note in problem["research_notes"]:
            expected_title = polish_text(note["title"])
            from plain_copy import shown_note_title

            shown = shown_note_title(problem["slug"], expected_title)
            shown_seed = shown_note_title(problem["slug"], note["title"])
            assert (
                note["title"] in titles
                or expected_title in titles
                or shown in titles
                or shown_seed in titles
            )
            assert note["source_url"] in urls
        media = query(
            db_path,
            "SELECT pm.url, pm.caption FROM problem_media pm "
            "JOIN problems p ON p.id = pm.problem_id WHERE p.slug = ?",
            (problem["slug"],),
        )
        assert media
        assert media[0]["url"] == problem["media"][0]["url"]
        from plain_copy import REWRITES, REWRITES_B2, REWRITES_B3, REWRITES_B4

        rewritten_captions = {
            media["new_caption"]
            for item in (
                REWRITES["problems"]
                + REWRITES_B2["problems"]
                + REWRITES_B3["problems"]
                + REWRITES_B4["problems"]
            )
            if item["slug"] == problem["slug"]
            for media in item["media"]
        }
        assert media[0]["caption"] in {
            problem["media"][0]["caption"],
            polish_text(problem["media"][0]["caption"]),
            *rewritten_captions,
        }
        detail = client.get(f"/problems/{problem['slug']}")
        assert detail.status_code == 200
        html = detail.get_data(as_text=True)
        text = html_lib.unescape(html)
        from plain_copy import shown_problem_title

        shown_title = shown_problem_title(problem["title"])
        assert shown_title in text
        assert problem["media"][0]["url"] in html
        caption = media[0]["caption"]
        assert caption in text
        needle = shown_title
        q = quote(needle)
        search = client.get("/?q=" + q)
        assert search.status_code == 200
        search_html = html_lib.unescape(search.get_data(as_text=True))
        assert needle in search_html
        domain = client.get("/?domain=" + quote(problem["domain"]) + "&q=" + q)
        assert needle in html_lib.unescape(domain.get_data(as_text=True))
        stage = client.get("/?stage=" + quote(problem["stage"]) + "&q=" + q)
        assert needle in html_lib.unescape(stage.get_data(as_text=True))
        og = client.get(f"/og/problems/{problem['slug']}.png")
        assert og.status_code == 200
        assert og.mimetype == "image/png"

    for note in EXISTING_BOTTLENECK_NOTES + EXISTING_PROBLEM_UPDATES:
        titles = {n["title"] for n in _notes_for_slug(db_path, note["slug"])}
        expected = polish_text(note["title"])
        from plain_copy import shown_note_title

        shown = shown_note_title(note["slug"], expected)
        shown_seed = shown_note_title(note["slug"], note["title"])
        assert (
            note["title"] in titles
            or expected in titles
            or shown in titles
            or shown_seed in titles
        ), (note["slug"], note["title"])

    for item in MEDIA_UPDATES:
        media = query(
            db_path,
            "SELECT pm.url, pm.caption FROM problem_media pm "
            "JOIN problems p ON p.id = pm.problem_id WHERE p.slug = ?",
            (item["slug"],),
        )
        urls = {row["url"] for row in media}
        assert item["media"][0]["url"] in urls
        detail = client.get(f"/problems/{item['slug']}")
        html = html_lib.unescape(detail.get_data(as_text=True))
        assert item["media"][0]["url"] in html
        caption = item["media"][0]["caption"]
        polished = polish_text(caption)
        from plain_copy import REWRITES, REWRITES_B2, REWRITES_B3, REWRITES_B4

        rewritten = {
            media["new_caption"]
            for problem in (
                REWRITES["problems"]
                + REWRITES_B2["problems"]
                + REWRITES_B3["problems"]
                + REWRITES_B4["problems"]
            )
            if problem["slug"] == item["slug"]
            for media in problem["media"]
        }
        assert caption in html or polished in html or any(cap in html for cap in rewritten)

    grants = query(db_path, "SELECT funder, grant_name, problem_slug, scope_note FROM grants")
    assert len(grants) == 8
    grant_names = {row["grant_name"] for row in grants}
    assert {g["grant_name"] for g in GRANTS} == grant_names
    assert all("CooperVision" not in (row["funder"] or "") for row in grants)
    assert all("CooperVision" not in (row["grant_name"] or "") for row in grants)
    assert all("Peatland Restoration" not in (row["grant_name"] or "") for row in grants)
    note_hits = query(
        db_path,
        "SELECT title FROM research_notes WHERE title LIKE ? OR content LIKE ? "
        "OR title LIKE ? OR content LIKE ?",
        ("%CooperVision%", "%CooperVision%", "%Peatland Restoration Grant Scheme%",
         "%Peatland Restoration Grant Scheme%"),
    )
    assert note_hits == []

    sitemap = client.get("/sitemap.xml").get_data(as_text=True)
    for slug in NEW_PROBLEM_SLUGS:
        assert f"/problems/{slug}" in sitemap
        assert client.get(f"/problems/{slug}").status_code == 200

    metrics = client.get("/api/metrics").get_json()
    assert metrics["total_problems"] == 99
    home = client.get("/").get_data(as_text=True)
    assert "99" in home
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = ?",
                 (ACCEPTED_CATALOG_SEED_V2_KEY,))[0][0] == "done"


def test_upgrade_from_82_problem_db_adds_v2_items_once(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    # Rebuild an 82-problem DB by removing the v2 additions and later batch-007 pages.
    from app.seed_accepted_catalog_batch_007 import (
        ACCEPTED_CATALOG_BATCH_007_COPY_KEY,
        ACCEPTED_CATALOG_BATCH_007_KEY,
        ACCEPTED_CATALOG_BATCH_007_R3_KEY,
        NEW_PROBLEM_SLUGS as BATCH_007_SLUGS,
    )
    from app.seed_accepted_catalog_obesity_glp1 import (
        ACCEPTED_CATALOG_OBESITY_GLP1_KEY,
        ACCEPTED_CATALOG_OBESITY_GLP1_V2_KEY,
        NEW_PROBLEM_SLUGS as OBESITY_GLP1_SLUGS,
    )
    from app.seed_accepted_catalog_cancer_vaccines import (
        ACCEPTED_CATALOG_CANCER_VACCINES_KEY,
        NEW_PROBLEM_SLUGS as CANCER_VACCINES_SLUGS,
    )

    conn = sqlite3.connect(db_path)
    remove_slugs = (
        tuple(NEW_PROBLEM_SLUGS)
        + tuple(BATCH_007_SLUGS)
        + tuple(OBESITY_GLP1_SLUGS)
        + tuple(CANCER_VACCINES_SLUGS)
    )
    marks = ",".join("?" for _ in remove_slugs)
    ids = [
        row[0]
        for row in conn.execute(
            f"SELECT id FROM problems WHERE slug IN ({marks})", remove_slugs
        )
    ]
    if ids:
        id_marks = ",".join("?" for _ in ids)
        conn.execute(f"DELETE FROM open_calls WHERE problem_id IN ({id_marks})", ids)
        conn.execute(f"DELETE FROM problem_media WHERE problem_id IN ({id_marks})", ids)
        conn.execute(f"DELETE FROM research_notes WHERE problem_id IN ({id_marks})", ids)
        conn.execute(f"DELETE FROM problems WHERE id IN ({id_marks})", ids)
    for note in list(EXISTING_BOTTLENECK_NOTES) + list(EXISTING_PROBLEM_UPDATES):
        row = conn.execute("SELECT id FROM problems WHERE slug = ?", (note["slug"],)).fetchone()
        if row:
            for title in {note["title"], polish_text(note["title"])}:
                conn.execute(
                    "DELETE FROM research_notes WHERE problem_id = ? AND title = ?",
                    (row[0], title),
                )
    for item in MEDIA_UPDATES:
        row = conn.execute("SELECT id FROM problems WHERE slug = ?", (item["slug"],)).fetchone()
        if row:
            for media in item["media"]:
                conn.execute(
                    "DELETE FROM problem_media WHERE problem_id = ? AND url = ?",
                    (row[0], media["url"]),
                )
    conn.execute("DELETE FROM grants")
    conn.execute(
        "DELETE FROM schema_meta WHERE key IN (?, ?, ?, ?, ?, ?, ?)",
        (
            ACCEPTED_CATALOG_SEED_V2_KEY,
            ACCEPTED_CATALOG_BATCH_007_KEY,
            ACCEPTED_CATALOG_BATCH_007_R3_KEY,
            ACCEPTED_CATALOG_BATCH_007_COPY_KEY,
            ACCEPTED_CATALOG_OBESITY_GLP1_KEY,
            ACCEPTED_CATALOG_OBESITY_GLP1_V2_KEY,
            ACCEPTED_CATALOG_CANCER_VACCINES_KEY,
        ),
    )
    conn.commit()
    conn.close()

    before = [tuple(r) for r in query(db_path, "SELECT id, slug, title FROM problems ORDER BY id")]
    assert len(before) == 82
    before_slugs = [r[1] for r in before]

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    after = [tuple(r) for r in query(db_path, "SELECT id, slug, title FROM problems ORDER BY id")]
    assert after[:82] == before
    assert [r[1] for r in after[:82]] == before_slugs
    assert len(after) == 99

    problems = _count(db_path, "problems")
    notes = _count(db_path, "research_notes")
    media = _count(db_path, "problem_media")
    grants = _count(db_path, "grants")
    with app.app_context():
        assert init_db() == "no changes"
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    assert _count(db_path, "problems") == problems == 99
    assert _count(db_path, "research_notes") == notes
    assert _count(db_path, "problem_media") == media
    assert _count(db_path, "grants") == grants == 8
    dupes = query(db_path, "SELECT slug FROM problems GROUP BY slug HAVING COUNT(*) > 1")
    assert dupes == []
    note_dupes = query(
        db_path,
        "SELECT problem_id, title FROM research_notes GROUP BY problem_id, title HAVING COUNT(*) > 1",
    )
    assert note_dupes == []
    grant_dupes = query(
        db_path,
        "SELECT grant_name, problem_slug FROM grants GROUP BY grant_name, problem_slug HAVING COUNT(*) > 1",
    )
    assert grant_dupes == []


def test_v2_seed_is_idempotent_when_run_twice(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    problems = _count(db_path, "problems")
    notes = _count(db_path, "research_notes")
    media = _count(db_path, "problem_media")
    grants = _count(db_path, "grants")
    with app.app_context():
        for _ in range(3):
            assert init_db() == "no changes"
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    assert _count(db_path, "problems") == problems == 99
    assert _count(db_path, "research_notes") == notes
    assert _count(db_path, "problem_media") == media
    assert _count(db_path, "grants") == grants == 8


def test_v2_not_seeded_when_sample_seeding_disabled(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=False)
    assert _count(db_path, "problems") == 0
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = ?",
                 (ACCEPTED_CATALOG_SEED_V2_KEY,)) == []


def test_deleted_v2_problem_is_not_reseeded(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    conn = sqlite3.connect(db_path)
    conn.execute("DELETE FROM problems WHERE slug = ?", (NEW_PROBLEM_SLUGS[0],))
    conn.commit()
    conn.close()
    with app.app_context():
        assert init_db() == "no changes"
    assert _count(db_path, "problems") == 98


def test_strip_helper_still_leaves_61_problem_baseline(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    strip_accepted_catalog_seed(db_path)
    assert _count(db_path, "problems") == 61
