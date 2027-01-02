"""Catalog quality: 56/56 media backfill, link-audit fixes, and Biosecurity expansion."""
from __future__ import annotations

import sqlite3
from pathlib import Path

from app import create_app
from app.catalog_50 import CATALOG_PROBLEMS
from app.config import TestConfig
from app.db import HOUSING_ICON_NOTE_TITLE, HOUSING_ICON_NOTE_URL, HOUSING_SLUG, init_db
from app.media import validate_media_url, youtube_id
from app.seed_catalog_updates import (
    BIOSECURITY_EXPANSION_5,
    BIOSECURITY_SEED_KEY,
    ID30_METHANESAT_NOTE,
    ID30_OLD_TITLE,
    ID30_OLD_URL,
    ID30_SLUG,
    ID30_TEXAS_NOTE,
    LINK_AUDIT_KEY,
    LINK_AUDIT_URL_FIXES,
    LOCAL_IMAGES_TO_BUNDLE,
    MEDIA_BACKFILL_13,
    MEDIA_BACKFILL_KEY,
    WORLD_BANK_NEW_URL,
    WORLD_BANK_NOTE_TITLE,
    WORLD_BANK_OLD_URL,
    WORLD_BANK_SLUG,
    biosecurity_description,
)
from app.seed_data import SAMPLE_PROBLEMS
from conftest import query, strip_accepted_catalog_seed

STATIC_MEDIA_DIR = Path(__file__).resolve().parent.parent / "app" / "static" / "media"
BIOSECURITY_SLUGS = [p["slug"] for p in BIOSECURITY_EXPANSION_5]
BACKFILL_SLUGS = [p["slug"] for p in MEDIA_BACKFILL_13]


def _count(db_path, table):
    return query(db_path, f"SELECT COUNT(*) AS c FROM {table}")[0]["c"]


def _notes_for_slug(db_path, slug):
    return query(
        db_path,
        "SELECT n.title, n.source_url, n.content FROM research_notes n "
        "JOIN problems p ON p.id = n.problem_id WHERE p.slug = ? ORDER BY n.id",
        (slug,),
    )


def _media_for_slug(db_path, slug):
    return query(
        db_path,
        "SELECT pm.media_type, pm.url FROM problem_media pm "
        "JOIN problems p ON p.id = pm.problem_id WHERE p.slug = ? "
        "ORDER BY pm.display_order, pm.id",
        (slug,),
    )


def _magic_kind(data: bytes) -> str | None:
    if data.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    return None


def _restore_pre_audit_notes(conn):
    """Put research notes back into the live pre-audit state."""
    from app.content_review import note_title_aliases

    for fix in LINK_AUDIT_URL_FIXES:
        problem_id = conn.execute("SELECT id FROM problems WHERE slug = ?", (fix["slug"],)).fetchone()[0]
        for title in note_title_aliases(fix["slug"], fix["title"]):
            conn.execute(
                "UPDATE research_notes SET source_url = ? WHERE problem_id = ? AND title = ?",
                (fix["old_url"], problem_id, title),
            )
    wb_id = conn.execute("SELECT id FROM problems WHERE slug = ?", (WORLD_BANK_SLUG,)).fetchone()[0]
    conn.execute(
        "UPDATE research_notes SET source_url = ? WHERE problem_id = ? AND title = ?",
        (WORLD_BANK_OLD_URL, wb_id, WORLD_BANK_NOTE_TITLE),
    )
    methane_id = conn.execute("SELECT id FROM problems WHERE slug = ?", (ID30_SLUG,)).fetchone()[0]
    conn.execute(
        "DELETE FROM research_notes WHERE problem_id = ? AND title = ?",
        (methane_id, ID30_METHANESAT_NOTE["title"]),
    )
    conn.execute(
        "UPDATE research_notes SET title = ?, content = ?, source_url = ? "
        "WHERE problem_id = ? AND title = ?",
        (
            ID30_OLD_TITLE,
            "a May 2026 Tanager-1 detection led to repair of a leaking gas pipeline in Texas. "
            "MethaneSAT was lost in 2025.",
            ID30_OLD_URL,
            methane_id,
            ID30_TEXAS_NOTE["title"],
        ),
    )


def _simulate_live_56_problem_v6_db(db_path):
    """Turn a fully seeded DB into the live 56-problem v6 catalog before this release."""
    strip_accepted_catalog_seed(db_path)
    conn = sqlite3.connect(db_path)
    marks = ",".join("?" for _ in BIOSECURITY_SLUGS)
    bio_ids = [
        row[0]
        for row in conn.execute(f"SELECT id FROM problems WHERE slug IN ({marks})", BIOSECURITY_SLUGS)
    ]
    if bio_ids:
        id_marks = ",".join("?" for _ in bio_ids)
        conn.execute(f"DELETE FROM problem_media WHERE problem_id IN ({id_marks})", bio_ids)
        conn.execute(f"DELETE FROM research_notes WHERE problem_id IN ({id_marks})", bio_ids)
        conn.execute(f"DELETE FROM problems WHERE id IN ({id_marks})", bio_ids)
    for slug in BACKFILL_SLUGS:
        pid = conn.execute("SELECT id FROM problems WHERE slug = ?", (slug,)).fetchone()[0]
        conn.execute("DELETE FROM problem_media WHERE problem_id = ?", (pid,))
    _restore_pre_audit_notes(conn)
    conn.execute(
        "DELETE FROM schema_meta WHERE key IN (?, ?, ?)",
        (MEDIA_BACKFILL_KEY, LINK_AUDIT_KEY, BIOSECURITY_SEED_KEY),
    )
    conn.commit()
    conn.close()
    assert _count(db_path, "problems") == 56
    missing_media = query(
        db_path,
        "SELECT p.slug FROM problems p WHERE NOT EXISTS "
        "(SELECT 1 FROM problem_media pm WHERE pm.problem_id = p.id)",
    )
    assert {row["slug"] for row in missing_media} == set(BACKFILL_SLUGS)


def test_bundled_local_images_exist_and_are_valid():
    assert len(LOCAL_IMAGES_TO_BUNDLE) == 18
    total = 0
    for local in LOCAL_IMAGES_TO_BUNDLE:
        safe, err = validate_media_url(local)
        assert err is None and safe == local
        path = STATIC_MEDIA_DIR / local.rsplit("/", 1)[-1]
        data = path.read_bytes()
        kind = _magic_kind(data)
        assert kind in {"jpeg", "png"}
        assert path.suffix.lower() == (".jpg" if kind == "jpeg" else ".png")
        assert len(data) > 0
        total += len(data)
    assert total < 5_500_000


def test_fresh_db_has_97_problems_with_media_and_local_images(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    client = app.test_client()

    assert _count(db_path, "problems") == 98
    # Existing catalog rows may have only an image or only a video; the 13
    # backfilled problems and 5 Biosecurity problems must have both.
    # The obesity / GLP-1 page was seeded with an empty media list.
    covered = {row["slug"] for row in query(
        db_path,
        "SELECT DISTINCT p.slug FROM problems p "
        "JOIN problem_media pm ON pm.problem_id = p.id",
    )}
    assert len(covered) == 97
    uncovered = {row["slug"] for row in query(db_path, "SELECT slug FROM problems")} - covered
    assert uncovered == {"treating-obesity-and-widening-access-to-glp-1-medicines"}
    for slug in BACKFILL_SLUGS + BIOSECURITY_SLUGS:
        types = {row["media_type"] for row in _media_for_slug(db_path, slug)}
        assert types == {"image", "video"}, slug
        urls = {row["url"] for row in _media_for_slug(db_path, slug)}
        assert any(url.startswith("/static/media/") for url in urls), slug

    for local in LOCAL_IMAGES_TO_BUNDLE:
        response = client.get(local)
        assert response.status_code == 200, local
        assert response.mimetype in {"image/jpeg", "image/png"}

    assert query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (MEDIA_BACKFILL_KEY,))[0][0] == "done"
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (LINK_AUDIT_KEY,))[0][0] == "done"
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (BIOSECURITY_SEED_KEY,))[0][0] == "done"
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = 'schema_version'")[0][0] == "15"

    for problem in BIOSECURITY_EXPANSION_5:
        row = query(db_path, "SELECT description, domain FROM problems WHERE slug = ?", (problem["slug"],))[0]
        assert row["domain"] == "Biosecurity"
        assert "Existing work:" in row["description"]
        detail = client.get(f"/problems/{problem['slug']}")
        assert detail.status_code == 200
        html = detail.get_data(as_text=True)
        from plain_copy import shown_problem_title

        assert shown_problem_title(problem["title"]) in html
        framing = html.split('class="framing-title">', 1)[1].split("</section>", 1)[0]
        assert "Existing work:" not in framing
        assert ">Existing work</h2>" in html
        from app.content_review import polish_text

        for note in problem["research_notes"]:
            from plain_copy import shown_note_title

            shown = shown_note_title(problem["slug"], polish_text(note["title"]))
            shown_seed = shown_note_title(problem["slug"], note["title"])
            assert (
                note["title"] in html
                or polish_text(note["title"]) in html
                or shown in html
                or shown_seed in html
            )
        image = next(m["url"] for m in problem["media"] if m["media_type"] == "image")
        video = next(m["url"] for m in problem["media"] if m["media_type"] == "video")
        assert image in html
        assert f"https://www.youtube-nocookie.com/embed/{youtube_id(video)}" in html

    home = client.get("/?domain=Biosecurity")
    assert home.status_code == 200
    html = home.get_data(as_text=True)
    for problem in BIOSECURITY_EXPANSION_5:
        from plain_copy import shown_problem_title

        assert shown_problem_title(problem["title"]) in html
    assert "Pandemic early detection and rapid response" in html
    from plain_copy import shown_problem_title

    assert shown_problem_title(
        "Securing biological AI design tools against pathogen misuse with biosecurity evaluations and safeguards"
    ) in html
    assert html.count('class="problem-card-title"') == 7
    assert 'value="Biosecurity"' in client.get("/").get_data(as_text=True)


def test_upgrade_from_live_56_problem_v6_db_is_idempotent(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    housing_before = {
        row["title"]: row["source_url"] for row in _notes_for_slug(db_path, HOUSING_SLUG)
    }
    _simulate_live_56_problem_v6_db(db_path)

    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    assert _count(db_path, "problems") == 98
    covered = query(
        db_path,
        "SELECT COUNT(DISTINCT problem_id) AS c FROM problem_media",
    )[0]["c"]
    assert covered == 97

    from app.content_review import note_title_aliases

    for fix in LINK_AUDIT_URL_FIXES:
        notes = {row["title"]: row["source_url"] for row in _notes_for_slug(db_path, fix["slug"])}
        from plain_copy import shown_note_title

        aliases = list(note_title_aliases(fix["slug"], fix["title"]))
        aliases += [shown_note_title(fix["slug"], title) for title in list(aliases)]
        matched = [notes[title] for title in aliases if title in notes]
        assert matched, (fix["slug"], fix["title"])
        assert all(url == fix["new_url"] for url in matched), (fix["slug"], fix["title"], matched)
    from plain_copy import shown_note_title

    wb = {row["title"]: row["source_url"] for row in _notes_for_slug(db_path, WORLD_BANK_SLUG)}
    wb_title = WORLD_BANK_NOTE_TITLE if WORLD_BANK_NOTE_TITLE in wb else shown_note_title(WORLD_BANK_SLUG, WORLD_BANK_NOTE_TITLE)
    assert wb[wb_title] == WORLD_BANK_NEW_URL
    methane = {row["title"]: row["source_url"] for row in _notes_for_slug(db_path, ID30_SLUG)}
    assert ID30_OLD_TITLE not in methane
    texas_title = shown_note_title(ID30_SLUG, ID30_TEXAS_NOTE["title"])
    methane_title = shown_note_title(ID30_SLUG, ID30_METHANESAT_NOTE["title"])
    assert methane[texas_title if texas_title in methane else ID30_TEXAS_NOTE["title"]] == ID30_TEXAS_NOTE["source_url"]
    assert methane[methane_title if methane_title in methane else ID30_METHANESAT_NOTE["title"]] == ID30_METHANESAT_NOTE["source_url"]
    housing_after = {
        row["title"]: row["source_url"] for row in _notes_for_slug(db_path, HOUSING_SLUG)
    }
    assert housing_after == housing_before
    assert housing_after[HOUSING_ICON_NOTE_TITLE] == HOUSING_ICON_NOTE_URL

    media_count = _count(db_path, "problem_media")
    note_count = _count(db_path, "research_notes")
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    with app.app_context():
        assert init_db() == "no changes"
    assert _count(db_path, "problems") == 98
    assert _count(db_path, "problem_media") == media_count
    assert _count(db_path, "research_notes") == note_count
    dupes = query(
        db_path,
        "SELECT problem_id, url FROM problem_media GROUP BY problem_id, url HAVING COUNT(*) > 1",
    )
    assert dupes == []
    note_dupes = query(
        db_path,
        "SELECT problem_id, title FROM research_notes GROUP BY problem_id, title HAVING COUNT(*) > 1",
    )
    assert note_dupes == []


def test_upgrade_respects_curator_media_and_note_edits(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    _simulate_live_56_problem_v6_db(db_path)

    conn = sqlite3.connect(db_path)
    amr_id = conn.execute(
        "SELECT id FROM problems WHERE slug = ?", ("antimicrobial-resistance",)
    ).fetchone()[0]
    conn.execute(
        "INSERT INTO problem_media (problem_id, media_type, url, caption, display_order, created_at) "
        "VALUES (?, 'image', ?, 'curator image', 0, '2026-01-01T00:00:00Z')",
        (amr_id, "/static/media/antibiotic-susceptibility-test.jpg"),
    )
    gnome_id = conn.execute(
        "SELECT id FROM problems WHERE slug = ?",
        ("discovering-useful-new-materials-faster-with-ai-and-autonomous-labs",),
    ).fetchone()[0]
    conn.execute(
        "UPDATE research_notes SET source_url = ? WHERE problem_id = ? AND title = ?",
        ("https://example.com/curator-gnome", gnome_id, "Google DeepMind GNoME"),
    )
    methane_id = conn.execute("SELECT id FROM problems WHERE slug = ?", (ID30_SLUG,)).fetchone()[0]
    conn.execute(
        "UPDATE research_notes SET source_url = ?, content = ? WHERE problem_id = ? AND title = ?",
        (
            "https://example.com/curator-methane",
            "Curator kept the combined methane note.",
            methane_id,
            ID30_OLD_TITLE,
        ),
    )
    conn.commit()
    conn.close()

    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)

    amr_media = _media_for_slug(db_path, "antimicrobial-resistance")
    urls = [row["url"] for row in amr_media]
    assert urls.count("/static/media/antibiotic-susceptibility-test.jpg") == 1
    gnome = {row["title"]: row["source_url"] for row in _notes_for_slug(
        db_path, "discovering-useful-new-materials-faster-with-ai-and-autonomous-labs"
    )}
    assert gnome["Google DeepMind GNoME"] == "https://example.com/curator-gnome"
    methane_rows = _notes_for_slug(db_path, ID30_SLUG)
    methane_titles = {row["title"] for row in methane_rows}
    assert ID30_OLD_TITLE in methane_titles
    assert ID30_TEXAS_NOTE["title"] not in methane_titles
    combined = next(row for row in methane_rows if row["title"] == ID30_OLD_TITLE)
    assert combined["content"] == "Curator kept the combined methane note."
    assert combined["source_url"] == "https://example.com/curator-methane"


def test_biosecurity_seed_source_is_valid():
    assert len(BIOSECURITY_EXPANSION_5) == 5
    assert len({p["slug"] for p in BIOSECURITY_EXPANSION_5}) == 5
    catalog_slugs = {p["slug"] for p in CATALOG_PROBLEMS}
    sample_titles = {p["title"] for p in SAMPLE_PROBLEMS}
    for problem in BIOSECURITY_EXPANSION_5:
        assert problem["slug"] not in catalog_slugs
        assert problem["title"] not in sample_titles
        assert problem["domain"] == "Biosecurity"
        assert len(problem["research_notes"]) == 3
        assert len(problem["media"]) == 2
        description = biosecurity_description(problem)
        assert problem["description"] in description
        assert problem["existing_work"] in description
        for media in problem["media"]:
            safe, err = validate_media_url(media["url"])
            assert err is None and safe == media["url"]
            if media["media_type"] == "video":
                assert youtube_id(media["url"])
