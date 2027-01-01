"""Eight malaria gene-drive notes: seed once, display in order, keep source text."""
from __future__ import annotations

import html
import re
import sqlite3

from app import create_app, render_note_content
from app.config import TestConfig
from app.db import init_db
from app.page_improvements import (
    MALARIA_GENE_DRIVE_DATE_KEY,
    MALARIA_GENE_DRIVE_KEY,
    MALARIA_GENE_DRIVE_NOTE_COUNT,
    MALARIA_GENE_DRIVE_NOTES,
    MALARIA_GENE_DRIVE_NOTES_PATH,
    apply_malaria_gene_drive_note_dates,
    load_malaria_gene_drive_notes,
)
from conftest import query

SLUG = "eliminating-malaria-with-next-generation-vaccines-and-vector-control"


def _seeded(db_path):
    return create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)


def _malaria_notes(db_path):
    return query(
        db_path,
        "SELECT n.id, n.title, n.note_type, n.content, n.source_url, n.author, "
        "n.created_at, n.updated_at "
        "FROM research_notes n JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ? ORDER BY n.created_at DESC, n.id DESC",
        (SLUG,),
    )


def test_gene_drive_notes_load_insert_fields_from_data_file():
    loaded = load_malaria_gene_drive_notes()
    assert loaded == MALARIA_GENE_DRIVE_NOTES
    assert MALARIA_GENE_DRIVE_NOTES_PATH.name == "malaria_gene_drive_notes.json"
    for note in loaded:
        assert set(note) == {"slug", "title", "note_type", "content", "source_url", "author", "date"}
        assert note["date"] == "2027-01-01"
        assert "evidence_label" not in note
    by_title = {note["title"]: note for note in loaded}
    assert [note["title"] for note in loaded] == [
        "Field status as of January 1, 2027: gene drive mosquitoes",
        "Nature 2025: Protective gene spread among lab mosquitoes",
        "PNAS 2026: Gene drives tested for two years in lab cages",
        "G3 2026: Combining genes that fight malaria",
        "Burkina Faso 2025: Release of modified mosquitoes without a gene drive",
        "Uganda 2024: Modified mosquitoes studied in a closed facility",
        "Ghana 2026: Discussions before any release decision",
        "Tanzania 2025: Transmission Zero tests in a contained lab",
    ]
    assert "Normally, each offspring has about a 50% chance of inheriting" in loaded[0]["content"]
    assert "A gene drive makes offspring inherit the change more often" in loaded[0]["content"]
    assert loaded[2]["content"].startswith("Shown in studies: Researchers followed three strains")
    assert "in lab cages. A strain is a line of mosquitoes bred to carry the same genetic change." in loaded[2]["content"]
    assert "Authorities asked the project to suspend its activities" in loaded[4]["content"]
    assert not loaded[5]["content"].startswith("Shown in studies:")
    assert "scientific assessments, biosafety considerations" in loaded[6]["content"]
    assert "Imperial College London with partners in Tanzania and Switzerland" in loaded[7]["content"]
    assert by_title["Nature 2025: Protective gene spread among lab mosquitoes"]["content"].startswith(
        "Shown in studies: Researchers studied Anopheles stephensi"
    )
    assert "They ran small tests in enclosed lab cages, not the wild." in by_title[
        "Nature 2025: Protective gene spread among lab mosquitoes"
    ]["content"]
    assert by_title["G3 2026: Combining genes that fight malaria"]["author"] == (
        "G3: Genes, Genomes, Genetics"
    )


def test_gene_drive_notes_seed_once_in_display_order(db_path):
    app = _seeded(db_path)
    assert MALARIA_GENE_DRIVE_NOTE_COUNT == 8
    assert (
        query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (MALARIA_GENE_DRIVE_KEY,))[0][0]
        == "done"
    )

    columns = [row[1] for row in query(db_path, "PRAGMA table_info(research_notes)")]
    assert "evidence_label" not in columns

    rows = _malaria_notes(db_path)
    titles = [row["title"] for row in rows]
    expected_titles = [note["title"] for note in MALARIA_GENE_DRIVE_NOTES]
    assert titles[:8] == expected_titles
    assert titles[0] == MALARIA_GENE_DRIVE_NOTES[0]["title"]

    for note in MALARIA_GENE_DRIVE_NOTES:
        matches = [row for row in rows if row["source_url"] == note["source_url"]]
        assert len(matches) == 1
        stored = matches[0]
        assert stored["title"] == note["title"]
        assert stored["note_type"] == note["note_type"]
        assert stored["content"] == note["content"]
        assert stored["author"] == note["author"]

    with app.app_context():
        assert init_db() == "no changes"
    again = _malaria_notes(db_path)
    for note in MALARIA_GENE_DRIVE_NOTES:
        assert sum(1 for row in again if row["source_url"] == note["source_url"]) == 1
        assert sum(1 for row in again if row["title"] == note["title"]) == 1


def test_gene_drive_notes_render_in_order_without_evidence_label(db_path):
    client = _seeded(db_path).test_client()
    raw = client.get(f"/problems/{SLUG}").get_data(as_text=True)
    page = html.unescape(raw)
    visible = html.unescape(re.sub(r"<[^>]+>", "", raw))
    assert "evidence_label" not in page
    positions = []
    for note in MALARIA_GENE_DRIVE_NOTES:
        assert page.count(note["title"]) == 1
        assert note["content"] in visible
        assert note["source_url"] in page
        positions.append(page.index(note["title"]))
    assert positions == sorted(positions)
    assert positions[0] == min(page.index(note["title"]) for note in MALARIA_GENE_DRIVE_NOTES)
    field_status = MALARIA_GENE_DRIVE_NOTES[0]["title"]
    later_existing = "Lancet 2026 evaluation of the RTS,S malaria vaccine"
    assert page.index(field_status) < page.index(later_existing)


def test_gene_drive_notes_insert_on_database_that_already_applied_page_improvements(db_path):
    _seeded(db_path)
    conn = sqlite3.connect(db_path)
    try:
        problem_id = conn.execute("SELECT id FROM problems WHERE slug = ?", (SLUG,)).fetchone()[0]
        for note in MALARIA_GENE_DRIVE_NOTES:
            conn.execute(
                "DELETE FROM research_notes WHERE problem_id = ? AND source_url = ?",
                (problem_id, note["source_url"]),
            )
        conn.execute("DELETE FROM schema_meta WHERE key = ?", (MALARIA_GENE_DRIVE_KEY,))
        conn.commit()
        remaining = conn.execute(
            "SELECT value FROM schema_meta WHERE key = ?",
            ("page_improvements_research_v1",),
        ).fetchone()
        assert remaining is not None
    finally:
        conn.close()

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=False)
    with app.app_context():
        init_db()

    rows = _malaria_notes(db_path)
    assert [row["title"] for row in rows[:8]] == [note["title"] for note in MALARIA_GENE_DRIVE_NOTES]
    with app.app_context():
        init_db()
    again = _malaria_notes(db_path)
    for note in MALARIA_GENE_DRIVE_NOTES:
        assert sum(1 for row in again if row["title"] == note["title"]) == 1


def test_shown_in_studies_prefix_is_bold_after_escaping(db_path):
    rendered = str(render_note_content("Shown in studies: <script>alert(1)</script> & later"))
    assert rendered == (
        "<strong>Shown in studies:</strong> &lt;script&gt;alert(1)&lt;/script&gt; &amp; later"
    )
    assert str(render_note_content("No gene drive mosquito has been released")) == (
        "No gene drive mosquito has been released"
    )
    assert "<strong>" not in str(render_note_content("Later Shown in studies: stays plain"))
    assert str(render_note_content("Shown in studies:")) == "<strong>Shown in studies:</strong>"

    app = _seeded(db_path)
    conn = sqlite3.connect(db_path)
    try:
        problem_id = conn.execute("SELECT id FROM problems WHERE slug = ?", (SLUG,)).fetchone()[0]
        conn.execute(
            "INSERT INTO research_notes "
            "(problem_id, title, note_type, content, source_url, author, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                problem_id,
                "Escaping check for a studies lead-in",
                "Research Note",
                "Shown in studies: <img src=x onerror=alert(1)>",
                "https://example.com/shown-in-studies-escape",
                "QA",
                "2099-01-01T00:00:00Z",
                "2099-01-01T00:00:00Z",
            ),
        )
        conn.commit()
    finally:
        conn.close()

    raw = app.test_client().get(f"/problems/{SLUG}").get_data(as_text=True)
    assert "<strong>Shown in studies:</strong>" in raw
    assert "<img src=x onerror=alert(1)>" not in raw
    assert "&lt;img src=x onerror=alert(1)&gt;" in raw
    nature = next(note for note in MALARIA_GENE_DRIVE_NOTES if note["title"].startswith("Nature 2025:"))
    field_status = MALARIA_GENE_DRIVE_NOTES[0]
    assert f"<strong>Shown in studies:</strong>{html.escape(nature['content'][len('Shown in studies:'):])}" in raw
    assert f"<p class=\"note-content\">{html.escape(field_status['content'])}</p>" in raw
    stored = query(
        db_path,
        "SELECT content FROM research_notes WHERE source_url = ?",
        ("https://example.com/shown-in-studies-escape",),
    )[0]["content"]
    assert stored == "Shown in studies: <img src=x onerror=alert(1)>"
    assert stored.startswith("Shown in studies:")


def _gene_drive_rows(db_path):
    titles = {note["title"] for note in MALARIA_GENE_DRIVE_NOTES}
    return [row for row in _malaria_notes(db_path) if row["title"] in titles]


def test_gene_drive_note_dates_survive_a_dec_30_problem_stamp(db_path):
    app = _seeded(db_path)
    old_stamp = "2026-12-30T15:04:05Z"
    conn = sqlite3.connect(db_path)
    try:
        problem_id = conn.execute("SELECT id FROM problems WHERE slug = ?", (SLUG,)).fetchone()[0]
        conn.execute("UPDATE problems SET updated_at = ? WHERE id = ?", (old_stamp, problem_id))
        for note in MALARIA_GENE_DRIVE_NOTES:
            conn.execute(
                "UPDATE research_notes SET created_at = ?, updated_at = ? "
                "WHERE problem_id = ? AND title = ? AND source_url = ?",
                (old_stamp, old_stamp, problem_id, note["title"], note["source_url"]),
            )
        conn.execute(
            "UPDATE research_notes SET created_at = ?, updated_at = ? "
            "WHERE problem_id = ? AND title NOT IN ({})".format(
                ",".join("?" for _ in MALARIA_GENE_DRIVE_NOTES)
            ),
            (old_stamp, old_stamp, problem_id, *[note["title"] for note in MALARIA_GENE_DRIVE_NOTES]),
        )
        conn.execute("DELETE FROM schema_meta WHERE key = ?", (MALARIA_GENE_DRIVE_DATE_KEY,))
        conn.commit()
        other_before = [
            tuple(row)
            for row in conn.execute(
                "SELECT id, title, created_at, updated_at FROM research_notes "
                "WHERE problem_id = ? AND title NOT IN ({}) ORDER BY id".format(
                    ",".join("?" for _ in MALARIA_GENE_DRIVE_NOTES)
                ),
                (problem_id, *[note["title"] for note in MALARIA_GENE_DRIVE_NOTES]),
            )
        ]
    finally:
        conn.close()

    before_order = [row["title"] for row in _gene_drive_rows(db_path)]
    assert before_order == [note["title"] for note in MALARIA_GENE_DRIVE_NOTES]
    assert all(row["created_at"].startswith("2026-12-30") for row in _gene_drive_rows(db_path))

    with app.app_context():
        init_db()

    rows = _gene_drive_rows(db_path)
    assert [row["title"] for row in rows] == [note["title"] for note in MALARIA_GENE_DRIVE_NOTES]
    assert rows[0]["title"] == MALARIA_GENE_DRIVE_NOTES[0]["title"]
    for row in rows:
        assert row["created_at"].startswith("2027-01-01")
        assert row["updated_at"] == row["created_at"]
    assert (
        query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (MALARIA_GENE_DRIVE_DATE_KEY,))[0][0]
        == "done"
    )

    page = app.test_client().get(f"/problems/{SLUG}").get_data(as_text=True)
    for note in MALARIA_GENE_DRIVE_NOTES:
        start = page.index(note["title"])
        chunk = page[start : start + 400]
        assert "Jan 1, 2027" in page[max(0, start - 250) : start]
        assert "Dec 30, 2026" not in page[max(0, start - 250) : start]
        assert note["title"] in chunk

    other_after = [
        tuple(row)
        for row in query(
            db_path,
            "SELECT n.id, n.title, n.created_at, n.updated_at FROM research_notes n "
            "JOIN problems p ON p.id = n.problem_id "
            "WHERE p.slug = ? AND n.title NOT IN ({}) ORDER BY n.id".format(
                ",".join("?" for _ in MALARIA_GENE_DRIVE_NOTES)
            ),
            (SLUG, *[note["title"] for note in MALARIA_GENE_DRIVE_NOTES]),
        )
    ]
    assert other_after == other_before

    snapshot = [
        (row["id"], row["title"], row["created_at"], row["updated_at"])
        for row in _gene_drive_rows(db_path)
    ]
    with app.app_context():
        init_db()
    again = [
        (row["id"], row["title"], row["created_at"], row["updated_at"])
        for row in _gene_drive_rows(db_path)
    ]
    assert again == snapshot
    assert [row["title"] for row in _gene_drive_rows(db_path)] == before_order

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        assert apply_malaria_gene_drive_note_dates(conn) == []
        conn.execute("DELETE FROM schema_meta WHERE key = ?", (MALARIA_GENE_DRIVE_DATE_KEY,))
        assert apply_malaria_gene_drive_note_dates(conn) == []
        conn.commit()
    finally:
        conn.close()
    assert [
        (row["id"], row["title"], row["created_at"], row["updated_at"])
        for row in _gene_drive_rows(db_path)
    ] == snapshot


def test_gene_drive_seed_uses_note_dates_when_problem_is_dec_30(db_path):
    _seeded(db_path)
    old_stamp = "2026-12-30T15:04:05Z"
    conn = sqlite3.connect(db_path)
    try:
        problem_id = conn.execute("SELECT id FROM problems WHERE slug = ?", (SLUG,)).fetchone()[0]
        conn.execute("UPDATE problems SET updated_at = ? WHERE id = ?", (old_stamp, problem_id))
        for note in MALARIA_GENE_DRIVE_NOTES:
            conn.execute(
                "DELETE FROM research_notes WHERE problem_id = ? AND source_url = ?",
                (problem_id, note["source_url"]),
            )
        conn.execute("DELETE FROM schema_meta WHERE key = ?", (MALARIA_GENE_DRIVE_KEY,))
        conn.execute("DELETE FROM schema_meta WHERE key = ?", (MALARIA_GENE_DRIVE_DATE_KEY,))
        conn.commit()
    finally:
        conn.close()

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=False)
    with app.app_context():
        init_db()

    rows = _gene_drive_rows(db_path)
    assert [row["title"] for row in rows] == [note["title"] for note in MALARIA_GENE_DRIVE_NOTES]
    for row in rows:
        assert row["created_at"].startswith("2027-01-01")
        assert row["updated_at"] == row["created_at"]
    page = app.test_client().get(f"/problems/{SLUG}").get_data(as_text=True)
    field_status = MALARIA_GENE_DRIVE_NOTES[0]["title"]
    start = page.index(field_status)
    assert "Jan 1, 2027" in page[max(0, start - 250) : start]
    assert "Dec 30, 2026" not in page[max(0, start - 250) : start]
