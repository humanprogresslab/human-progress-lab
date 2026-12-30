"""Dated, sourced copy on five existing problem pages."""
from __future__ import annotations

import html as html_lib
import os
import sqlite3

import pytest

from app import create_app
from app.config import TestConfig, normalize_database_url
from app.copy_findings import (
    CARE_NEW_NOTE,
    CARE_OLD_NOTES,
    CARE_OLD_TITLES,
    CARE_ROBOT_DOI_URL,
    CARE_SLUG,
    CERVICAL_NEW_OPENING,
    CERVICAL_NOTE_TITLE,
    CERVICAL_OLD_NOTE_CONTENT,
    CERVICAL_OLD_OPENING,
    CERVICAL_V1_OPENING,
    CERVICAL_SLUG,
    COPY_FINDINGS_KEY,
    CORAL_NEW_NOTE_CONTENT,
    CORAL_NEW_NOTE_TITLE,
    CORAL_NEW_SENTENCE,
    CORAL_OLD_NOTE_CONTENT,
    CORAL_OLD_NOTE_TITLE,
    CORAL_OLD_SENTENCE,
    CORAL_SLUG,
    ELECTRICITY_NEW_EXISTING,
    ELECTRICITY_NEW_NOTE_CONTENT,
    ELECTRICITY_NOTE_TITLE,
    ELECTRICITY_OLD_EXISTING,
    ELECTRICITY_OLD_NOTE_CONTENT,
    ELECTRICITY_SLUG,
    LANCET_CERVICAL_DOI_URL,
    LANCET_CERVICAL_EUROPEPMC_URL,
    NOAA_CORAL_URL,
    ROAD_2026_NOTE_TITLE,
    ROAD_NEW_EXISTING,
    ROAD_NEW_OPENING,
    ROAD_OLD_EXISTING,
    ROAD_OLD_NOTE_CONTENT,
    ROAD_OLD_NOTE_TITLE,
    ROAD_OLD_OPENING,
    ROAD_SLUG,
    STANFORD_CARE_URL,
    WHO_ROAD_2026_URL,
    apply_copy_findings,
)
from app.db import connect, init_db
from conftest import query

CONTROL_SLUG = "antimicrobial-resistance"
TARGET_SLUGS = (ROAD_SLUG, CARE_SLUG, CERVICAL_SLUG, CORAL_SLUG, ELECTRICITY_SLUG)


def _seeded(db_path):
    return create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)


def _page(client, slug):
    response = client.get(f"/problems/{slug}")
    assert response.status_code == 200
    return html_lib.unescape(response.get_data(as_text=True))


def _notes(db_path, slug):
    return query(
        db_path,
        "SELECT n.title, n.content, n.source_url, n.note_type FROM research_notes n "
        "JOIN problems p ON p.id = n.problem_id WHERE p.slug = ? ORDER BY n.id",
        (slug,),
    )


def _description(db_path, slug):
    return query(db_path, "SELECT description FROM problems WHERE slug = ?", (slug,))[0]["description"]


def _restore_pre_fix_copy(db_path, *, clear_marker=True, care_content="cleared"):
    """Put a seeded DB back into the live pre-fix catalog wording."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    road = conn.execute("SELECT id, description FROM problems WHERE slug = ?", (ROAD_SLUG,)).fetchone()
    conn.execute(
        "UPDATE problems SET description = ? WHERE id = ?",
        (
            road["description"]
            .replace(ROAD_NEW_OPENING, ROAD_OLD_OPENING, 1)
            .replace(ROAD_NEW_EXISTING, ROAD_OLD_EXISTING, 1),
            road["id"],
        ),
    )
    conn.execute(
        "INSERT INTO research_notes (problem_id, title, note_type, content, source_url, author, created_at, updated_at) "
        "VALUES (?, ?, 'Research Note', ?, ?, 'World Health Organization (WHO)', '2026-12-27T00:00:00Z', '2026-12-27T00:00:00Z')",
        (
            road["id"],
            ROAD_OLD_NOTE_TITLE,
            ROAD_OLD_NOTE_CONTENT,
            "https://www.who.int/publications/i/item/9789240086517",
        ),
    )

    care = conn.execute("SELECT id FROM problems WHERE slug = ?", (CARE_SLUG,)).fetchone()
    conn.execute(
        "DELETE FROM research_notes WHERE problem_id = ? AND title = ?",
        (care["id"], CARE_NEW_NOTE["title"]),
    )
    originals = {note["title"]: note["content"] for note in CARE_OLD_NOTES}
    for title in CARE_OLD_TITLES:
        content = "" if care_content == "cleared" else originals[title]
        conn.execute(
            "INSERT INTO research_notes (problem_id, title, note_type, content, source_url, author, created_at, updated_at) "
            "VALUES (?, ?, 'Existing Work', ?, ?, 'Human Progress Lab', '2026-12-26T00:00:00Z', '2026-12-26T00:00:00Z')",
            (care["id"], title, content, STANFORD_CARE_URL),
        )

    cervical = conn.execute(
        "SELECT id, description FROM problems WHERE slug = ?", (CERVICAL_SLUG,)
    ).fetchone()
    conn.execute(
        "UPDATE problems SET description = ? WHERE id = ?",
        (cervical["description"].replace(CERVICAL_NEW_OPENING, CERVICAL_OLD_OPENING, 1), cervical["id"]),
    )
    conn.execute(
        "UPDATE research_notes SET source_url = ?, content = ? WHERE problem_id = ? AND title = ?",
        (LANCET_CERVICAL_EUROPEPMC_URL, CERVICAL_OLD_NOTE_CONTENT, cervical["id"], CERVICAL_NOTE_TITLE),
    )

    coral = conn.execute("SELECT id, description FROM problems WHERE slug = ?", (CORAL_SLUG,)).fetchone()
    conn.execute(
        "UPDATE problems SET description = ? WHERE id = ?",
        (coral["description"].replace(CORAL_NEW_SENTENCE, CORAL_OLD_SENTENCE, 1), coral["id"]),
    )
    conn.execute(
        "UPDATE research_notes SET title = ?, content = ? WHERE problem_id = ? AND title = ?",
        (CORAL_OLD_NOTE_TITLE, CORAL_OLD_NOTE_CONTENT, coral["id"], CORAL_NEW_NOTE_TITLE),
    )

    electricity = conn.execute(
        "SELECT id, description FROM problems WHERE slug = ?", (ELECTRICITY_SLUG,)
    ).fetchone()
    conn.execute(
        "UPDATE problems SET description = ? WHERE id = ?",
        (
            electricity["description"].replace(ELECTRICITY_NEW_EXISTING, ELECTRICITY_OLD_EXISTING, 1),
            electricity["id"],
        ),
    )
    conn.execute(
        "UPDATE research_notes SET content = ? WHERE problem_id = ? AND title = ?",
        (ELECTRICITY_OLD_NOTE_CONTENT, electricity["id"], ELECTRICITY_NOTE_TITLE),
    )

    if clear_marker:
        conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_FINDINGS_KEY,))
    conn.commit()
    conn.close()


def test_fresh_seed_shows_dated_sourced_copy_on_five_pages(db_path):
    client = _seeded(db_path).test_client()
    assert query(db_path, "SELECT COUNT(*) AS c FROM problems")[0]["c"] == 95
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (COPY_FINDINGS_KEY,))[0][0] == "done"

    road = _page(client, ROAD_SLUG)
    assert "Road crashes killed 1.16 million people in 2025" in road
    assert "World Health Organization (WHO) reported in July 2026" in road
    assert "global road death rate fell 21% from 2011 to 2025" in road
    assert "Save LIVES package of proven road-safety measures" in road
    assert "1.19" not in road
    assert "~1.19M/yr" not in road
    assert WHO_ROAD_2026_URL in road
    assert ROAD_OLD_NOTE_TITLE not in road
    road_meta = road.split('name="description" content="', 1)[1].split('"', 1)[0]
    assert "road" in road_meta.lower()
    assert road_meta.startswith("Road crashes killed 1.16 million people in 2025")

    care = _page(client, CARE_SLUG)
    assert CARE_NEW_NOTE["title"] in care
    assert "28% more care workers" in care
    assert "39% more nurses" in care
    assert "part-time or temporary staff" in care
    assert "one study using 2017 data" in care
    assert CARE_ROBOT_DOI_URL in care
    for title in CARE_OLD_TITLES:
        assert title not in care
    assert STANFORD_CARE_URL not in care
    care_notes = _notes(db_path, CARE_SLUG)
    stanford_notes = [n for n in care_notes if n["source_url"] == STANFORD_CARE_URL]
    assert stanford_notes == []
    assert sum(1 for n in care_notes if n["source_url"] == CARE_ROBOT_DOI_URL) == 1

    cervical = _page(client, CERVICAL_SLUG)
    assert "England recorded zero cervical cancer deaths among women aged 20–24 from 2020 to 2024" in cervical
    assert "against 23.1 expected (The Lancet, 2026)" in cervical
    assert "observational study, so it shows a link, not proof of cause" in cervical
    assert "three in five women aged 30–49 have never been screened" in cervical
    assert LANCET_CERVICAL_DOI_URL in cervical
    overview = cervical.split('class="overview description"', 1)[1].split("</p>", 1)[0]
    assert overview.find("England recorded zero cervical cancer deaths") < overview.find("three in five women")
    meta = cervical.split('name="description" content="', 1)[1].split('"', 1)[0]
    assert "cervical cancer" in meta.lower()
    assert meta.startswith("England recorded zero cervical cancer deaths among women aged 20–24")
    assert meta.endswith(".")
    road_card = html_lib.unescape(client.get("/", query_string={"q": "road traffic deaths"}).get_data(as_text=True))
    cervical_card = html_lib.unescape(
        client.get("/", query_string={"q": "cervical cancer"}).get_data(as_text=True)
    )
    assert "Road crashes killed 1.16 million people in 2025" in road_card
    assert "England recorded zero cervical cancer deaths" in cervical_card
    og = cervical.split('property="og:description" content="', 1)[1].split('"', 1)[0]
    twitter = cervical.split('name="twitter:description" content="', 1)[1].split('"', 1)[0]
    assert "cervical cancer" in og.lower()
    assert "cervical cancer" in twitter.lower()

    coral = _page(client, CORAL_SLUG)
    assert "84% of the world's coral reef area" in coral or "84% of the world" in coral
    assert "bleaching-level heat stress" in coral
    assert "exposure to heat stress, not coral death" in coral
    assert "National Oceanic and Atmospheric Administration (NOAA)" in coral
    assert "across at least 83 countries" not in coral
    assert "Mass bleaching was documented in at least 83 countries and territories" in coral
    assert "impacted 84%" not in coral
    assert NOAA_CORAL_URL in coral
    coral_lead = coral.split('class="overview description"', 1)[1].split("</p>", 1)[0]
    assert "84%" in coral_lead
    assert "heat stress" in coral_lead
    assert "coral death" in coral_lead

    electricity = _page(client, ELECTRICITY_SLUG)
    assert "50 million people" in electricity
    assert "June 2026" in electricity
    assert "300 million" in electricity
    assert "through both on-grid and off-grid connections" in electricity
    assert "progress for this initiative" in electricity
    assert "not a measure of global electricity access" in electricity
    assert "better-than-market terms" in electricity
    assert "655 million people" in electricity

    for slug in TARGET_SLUGS:
        html = _page(client, slug)
        overview = html.split('class="overview description"', 1)[1].split("</p>", 1)[0]
        assert "open call" not in overview.lower()
        assert client.get(f"/og/problems/{slug}.png").status_code == 200
        updated = query(db_path, "SELECT updated_at FROM problems WHERE slug = ?", (slug,))[0]["updated_at"]
        newest = query(
            db_path,
            "SELECT MAX(n.updated_at) AS u FROM research_notes n JOIN problems p ON p.id = n.problem_id WHERE p.slug = ?",
            (slug,),
        )[0]["u"]
        assert (updated or "") >= (newest or "")


def test_copy_findings_upgrade_is_idempotent_and_leaves_other_pages(db_path):
    _seeded(db_path)
    control_before = _description(db_path, CONTROL_SLUG)
    other_before = [
        tuple(row)
        for row in query(
            db_path,
            "SELECT slug, description FROM problems WHERE slug NOT IN (?, ?, ?, ?, ?) ORDER BY slug",
            TARGET_SLUGS,
        )
    ]
    notes_before_other = query(
        db_path,
        "SELECT COUNT(*) AS c FROM research_notes n JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug NOT IN (?, ?, ?, ?, ?)",
        TARGET_SLUGS,
    )[0]["c"]

    _restore_pre_fix_copy(db_path)
    restored_road = _description(db_path, ROAD_SLUG)
    assert "1.19 million" in restored_road
    restored_care_titles = {n["title"] for n in _notes(db_path, CARE_SLUG)}
    assert set(CARE_OLD_TITLES) <= restored_care_titles

    app = _seeded(db_path)
    client = app.test_client()
    road = _page(client, ROAD_SLUG)
    assert "Road crashes killed 1.16 million people in 2025" in road
    assert "1.19" not in road
    care = _page(client, CARE_SLUG)
    assert CARE_NEW_NOTE["title"] in care
    for title in CARE_OLD_TITLES:
        assert title not in care
    assert "England recorded zero cervical cancer deaths" in _page(client, CERVICAL_SLUG)
    assert "exposure to heat stress, not coral death" in _page(client, CORAL_SLUG)
    assert "not a measure of global electricity access" in _page(client, ELECTRICITY_SLUG)

    assert _description(db_path, CONTROL_SLUG) == control_before
    other_after = [
        tuple(row)
        for row in query(
            db_path,
            "SELECT slug, description FROM problems WHERE slug NOT IN (?, ?, ?, ?, ?) ORDER BY slug",
            TARGET_SLUGS,
        )
    ]
    assert other_after == other_before
    notes_after_other = query(
        db_path,
        "SELECT COUNT(*) AS c FROM research_notes n JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug NOT IN (?, ?, ?, ?, ?)",
        TARGET_SLUGS,
    )[0]["c"]
    assert notes_after_other == notes_before_other
    assert query(db_path, "SELECT COUNT(*) AS c FROM problems")[0]["c"] == 95

    snapshot = [
        tuple(row)
        for row in query(
            db_path,
            "SELECT p.slug, p.description, n.title, n.content, n.source_url "
            "FROM problems p LEFT JOIN research_notes n ON n.problem_id = p.id "
            "WHERE p.slug IN (?, ?, ?, ?, ?) ORDER BY p.slug, n.id",
            TARGET_SLUGS,
        )
    ]
    with app.app_context():
        assert init_db() == "no changes"
    again = [
        tuple(row)
        for row in query(
            db_path,
            "SELECT p.slug, p.description, n.title, n.content, n.source_url "
            "FROM problems p LEFT JOIN research_notes n ON n.problem_id = p.id "
            "WHERE p.slug IN (?, ?, ?, ?, ?) ORDER BY p.slug, n.id",
            TARGET_SLUGS,
        )
    ]
    assert again == snapshot
    conn = connect(str(db_path))
    try:
        assert apply_copy_findings(conn) == []
        conn.commit()
    finally:
        conn.close()


def test_copy_findings_respects_curator_edits(db_path):
    _seeded(db_path)
    conn = sqlite3.connect(db_path)
    curator_road = "Curator kept this road-safety summary."
    curator_care_title = "Curator kept this care-robot note"
    conn.execute("UPDATE problems SET description = ? WHERE slug = ?", (curator_road, ROAD_SLUG))
    care_id = conn.execute("SELECT id FROM problems WHERE slug = ?", (CARE_SLUG,)).fetchone()[0]
    conn.execute("DELETE FROM research_notes WHERE problem_id = ?", (care_id,))
    conn.execute(
        "INSERT INTO research_notes (problem_id, title, note_type, content, source_url, author, created_at, updated_at) "
        "VALUES (?, ?, 'Paper', 'Curator summary.', 'https://example.com/curator-care', 'Curator', "
        "'2026-12-30T00:00:00Z', '2026-12-30T00:00:00Z')",
        (care_id, curator_care_title),
    )
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_FINDINGS_KEY,))
    conn.commit()
    conn.close()

    client = _seeded(db_path).test_client()
    assert curator_road in _page(client, ROAD_SLUG)
    care = _page(client, CARE_SLUG)
    assert curator_care_title in care
    assert CARE_NEW_NOTE["title"] not in care
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (COPY_FINDINGS_KEY,))[0][0] == "done"


def test_copy_findings_preserves_curator_edited_and_added_care_notes(db_path):
    _seeded(db_path)
    _restore_pre_fix_copy(db_path)
    conn = sqlite3.connect(db_path)
    care_id = conn.execute("SELECT id FROM problems WHERE slug = ?", (CARE_SLUG,)).fetchone()[0]
    edited_title = CARE_OLD_TITLES[0]
    conn.execute(
        "UPDATE research_notes SET content = ? WHERE problem_id = ? AND title = ?",
        ("Curator rewrote this care-robot note.", care_id, edited_title),
    )
    curator_title = "Curator added a separate Stanford care-robot note"
    conn.execute(
        "INSERT INTO research_notes (problem_id, title, note_type, content, source_url, author, created_at, updated_at) "
        "VALUES (?, ?, 'Existing Work', 'Curator kept this extra note.', ?, 'Curator', "
        "'2026-12-30T00:00:00Z', '2026-12-30T00:00:00Z')",
        (care_id, curator_title, STANFORD_CARE_URL),
    )
    conn.commit()
    conn.close()

    client = _seeded(db_path).test_client()
    care = _page(client, CARE_SLUG)
    notes = _notes(db_path, CARE_SLUG)
    titles = {n["title"] for n in notes}
    assert edited_title in titles
    assert curator_title in titles
    edited = next(n for n in notes if n["title"] == edited_title)
    assert edited["content"] == "Curator rewrote this care-robot note."
    added = next(n for n in notes if n["title"] == curator_title)
    assert added["content"] == "Curator kept this extra note."
    assert added["source_url"] == STANFORD_CARE_URL
    # The untouched original Stanford note is replaced; the edited one stays.
    assert CARE_OLD_TITLES[1] not in titles
    assert CARE_NEW_NOTE["title"] in titles
    assert "Curator rewrote this care-robot note." in care
    assert curator_title in care


def test_copy_findings_marker_short_circuits_startup(db_path):
    _seeded(db_path)
    _restore_pre_fix_copy(db_path, clear_marker=False)
    conn = sqlite3.connect(db_path)
    conn.execute(
        "INSERT INTO schema_meta(key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (COPY_FINDINGS_KEY, "done"),
    )
    conn.commit()
    conn.close()
    restored = _description(db_path, ROAD_SLUG)
    assert "1.19 million" in restored

    app = _seeded(db_path)
    assert "1.19 million" in _description(db_path, ROAD_SLUG)
    assert "Road crashes killed 1.16 million people in 2025" not in _description(db_path, ROAD_SLUG)
    with app.app_context():
        assert init_db() == "no changes"
    conn = connect(str(db_path))
    try:
        assert apply_copy_findings(conn) == []
        conn.commit()
    finally:
        conn.close()
    assert "1.19 million" in _description(db_path, ROAD_SLUG)


def test_copy_findings_skips_a_missing_problem_and_updates_the_others(db_path):
    _seeded(db_path)
    _restore_pre_fix_copy(db_path)
    conn = sqlite3.connect(db_path)
    conn.execute("DELETE FROM problems WHERE slug = ?", (CORAL_SLUG,))
    conn.commit()
    conn.close()

    _seeded(db_path)
    assert query(db_path, "SELECT COUNT(*) AS c FROM problems WHERE slug = ?", (CORAL_SLUG,))[0]["c"] == 0
    assert "Road crashes killed 1.16 million people in 2025" in _description(db_path, ROAD_SLUG)
    assert CARE_NEW_NOTE["title"] in {n["title"] for n in _notes(db_path, CARE_SLUG)}
    assert "England recorded zero cervical cancer deaths" in _description(db_path, CERVICAL_SLUG)
    assert "on-grid and off-grid connections" in _description(db_path, ELECTRICITY_SLUG)
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (COPY_FINDINGS_KEY,))[0][0] == "done"


def test_copy_findings_repoints_corrections_instead_of_orphaning_them(db_path):
    _seeded(db_path)
    _restore_pre_fix_copy(db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    road = conn.execute("SELECT id, title FROM problems WHERE slug = ?", (ROAD_SLUG,)).fetchone()
    care = conn.execute("SELECT id, title FROM problems WHERE slug = ?", (CARE_SLUG,)).fetchone()
    road_note = conn.execute(
        "SELECT id, title, note_type FROM research_notes WHERE problem_id = ? AND title = ?",
        (road["id"], ROAD_OLD_NOTE_TITLE),
    ).fetchone()
    care_note = conn.execute(
        "SELECT id, title, note_type FROM research_notes WHERE problem_id = ? AND title = ?",
        (care["id"], CARE_OLD_TITLES[1]),
    ).fetchone()
    conn.execute(
        "INSERT INTO note_correction_submissions "
        "(problem_id, note_id, problem_slug, problem_title, note_title, note_type, what_should_change, status, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, 'Please check the 1.19 million figure.', 'pending', '2026-12-30T00:00:00Z')",
        (road["id"], road_note["id"], ROAD_SLUG, road["title"], road_note["title"], road_note["note_type"]),
    )
    conn.execute(
        "INSERT INTO note_correction_submissions "
        "(problem_id, note_id, problem_slug, problem_title, note_title, note_type, what_should_change, status, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, 'Please keep this care-robot correction attached.', 'pending', '2026-12-30T00:00:00Z')",
        (care["id"], care_note["id"], CARE_SLUG, care["title"], care_note["title"], care_note["note_type"]),
    )
    conn.commit()
    conn.close()

    _seeded(db_path)
    rows = query(
        db_path,
        "SELECT note_id, status, what_should_change FROM note_correction_submissions ORDER BY id",
    )
    assert len(rows) == 2
    assert all(row["status"] == "pending" for row in rows)
    assert all(row["note_id"] is not None for row in rows)
    road_replacement = query(
        db_path,
        "SELECT n.id FROM research_notes n JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ? AND n.title = ?",
        (ROAD_SLUG, ROAD_2026_NOTE_TITLE),
    )[0]["id"]
    care_replacement = query(
        db_path,
        "SELECT n.id FROM research_notes n JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ? AND n.title = ?",
        (CARE_SLUG, CARE_NEW_NOTE["title"]),
    )[0]["id"]
    by_text = {row["what_should_change"]: row["note_id"] for row in rows}
    assert by_text["Please check the 1.19 million figure."] == road_replacement
    assert by_text["Please keep this care-robot correction attached."] == care_replacement
    orphans = query(
        db_path,
        "SELECT COUNT(*) AS c FROM note_correction_submissions WHERE status = 'pending' AND note_id IS NULL",
    )[0]["c"]
    assert orphans == 0


def test_copy_findings_upgrades_v1_cervical_opening_without_duplicating(db_path):
    _seeded(db_path)
    conn = sqlite3.connect(db_path)
    description = conn.execute(
        "SELECT description FROM problems WHERE slug = ?", (CERVICAL_SLUG,)
    ).fetchone()[0]
    conn.execute(
        "UPDATE problems SET description = ? WHERE slug = ?",
        (description.replace(CERVICAL_NEW_OPENING, CERVICAL_V1_OPENING, 1), CERVICAL_SLUG),
    )
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_FINDINGS_KEY,))
    conn.commit()
    conn.close()

    client = _seeded(db_path).test_client()
    page = _page(client, CERVICAL_SLUG)
    description = _description(db_path, CERVICAL_SLUG)
    assert description.startswith(CERVICAL_NEW_OPENING)
    assert CERVICAL_V1_OPENING not in description
    assert description.count("England recorded") == 1
    meta = page.split('name="description" content="', 1)[1].split('"', 1)[0]
    assert meta.startswith("England recorded zero cervical cancer deaths")
    assert "cervical cancer" in meta.lower()


def test_copy_findings_replaces_original_seeded_care_bodies(db_path):
    _seeded(db_path)
    _restore_pre_fix_copy(db_path, care_content="seeded")
    _seeded(db_path)
    titles = {n["title"] for n in _notes(db_path, CARE_SLUG)}
    assert CARE_NEW_NOTE["title"] in titles
    for title in CARE_OLD_TITLES:
        assert title not in titles


def _postgres_url() -> str | None:
    return (
        os.environ.get("HPL_TEST_POSTGRES_URL")
        or os.environ.get("TEST_DATABASE_URL")
        or os.environ.get("DATABASE_URL")
        or os.environ.get("POSTGRES_URL")
        or "postgresql://hpl:hpl@127.0.0.1:5432/hpl"
    )


def _postgres_available(url: str) -> bool:
    try:
        import psycopg

        with psycopg.connect(normalize_database_url(url), connect_timeout=3) as conn:
            conn.execute("SELECT 1")
        return True
    except Exception:
        return False


POSTGRES_URL = _postgres_url()
POSTGRES_AVAILABLE = _postgres_available(POSTGRES_URL) if POSTGRES_URL else False


def _reset_postgres(url: str) -> None:
    import psycopg

    with psycopg.connect(normalize_database_url(url), autocommit=True) as conn:
        conn.execute("DROP SCHEMA public CASCADE")
        conn.execute("CREATE SCHEMA public")


@pytest.mark.skipif(not POSTGRES_AVAILABLE, reason="PostgreSQL is not available")
def test_postgres_copy_findings_upgrade_is_idempotent():
    url = normalize_database_url(POSTGRES_URL)
    _reset_postgres(url)

    class PgTest(TestConfig):
        DATABASE = url
        SEED_SAMPLE_DATA = True
        SEED_DEMO_USERS = False

    create_app(PgTest, DATABASE=url)
    conn = connect(url)
    try:
        road = conn.execute("SELECT id, description FROM problems WHERE slug = ?", (ROAD_SLUG,)).fetchone()
        conn.execute(
            "UPDATE problems SET description = ? WHERE id = ?",
            (
                road["description"]
                .replace(ROAD_NEW_OPENING, ROAD_OLD_OPENING, 1)
                .replace(ROAD_NEW_EXISTING, ROAD_OLD_EXISTING, 1),
                road["id"],
            ),
        )
        conn.execute(
            "INSERT INTO research_notes (problem_id, title, note_type, content, source_url, author, created_at, updated_at) "
            "VALUES (?, ?, 'Research Note', ?, ?, 'World Health Organization (WHO)', '2026-12-27T00:00:00Z', '2026-12-27T00:00:00Z')",
            (
                road["id"],
                ROAD_OLD_NOTE_TITLE,
                ROAD_OLD_NOTE_CONTENT,
                "https://www.who.int/publications/i/item/9789240086517",
            ),
        )
        care = conn.execute("SELECT id FROM problems WHERE slug = ?", (CARE_SLUG,)).fetchone()
        conn.execute(
            "DELETE FROM research_notes WHERE problem_id = ? AND title = ?",
            (care["id"], CARE_NEW_NOTE["title"]),
        )
        for title in CARE_OLD_TITLES:
            conn.execute(
                "INSERT INTO research_notes (problem_id, title, note_type, content, source_url, author, created_at, updated_at) "
                "VALUES (?, ?, 'Existing Work', '', ?, 'Human Progress Lab', '2026-12-26T00:00:00Z', '2026-12-26T00:00:00Z')",
                (care["id"], title, STANFORD_CARE_URL),
            )
        conn.execute("DELETE FROM schema_meta WHERE key = ?", (COPY_FINDINGS_KEY,))
        conn.commit()
    finally:
        conn.close()

    create_app(PgTest, DATABASE=url)
    conn = connect(url)
    try:
        road_desc = conn.execute(
            "SELECT description FROM problems WHERE slug = ?", (ROAD_SLUG,)
        ).fetchone()[0]
        assert "Road crashes killed 1.16 million people in 2025" in road_desc
        assert "1.19" not in road_desc
        care_titles = [
            row[0]
            for row in conn.execute(
                "SELECT n.title FROM research_notes n JOIN problems p ON p.id = n.problem_id WHERE p.slug = ?",
                (CARE_SLUG,),
            )
        ]
        assert CARE_NEW_NOTE["title"] in care_titles
        for title in CARE_OLD_TITLES:
            assert title not in care_titles
        marker = conn.execute(
            "SELECT value FROM schema_meta WHERE key = ?", (COPY_FINDINGS_KEY,)
        ).fetchone()
        assert marker[0] == "done"
        problems = conn.execute("SELECT COUNT(*) FROM problems").fetchone()[0]
        assert problems == 95
    finally:
        conn.close()

    app = create_app(PgTest, DATABASE=url)
    with app.app_context():
        assert init_db() == "no changes"
