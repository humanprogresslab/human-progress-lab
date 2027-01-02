"""CPO must-fix copy: malaria lead, textile credit, AMR bottleneck."""
from __future__ import annotations

import html
import sqlite3

from app import create_app
from app.config import TestConfig
from app.db import init_db
from app.mustfix_copy import (
    AMR_NEW_CONTENT,
    AMR_NEW_TITLE,
    AMR_OLD_CONTENT,
    AMR_OLD_TITLE,
    AMR_SLUG,
    AMR_SOURCE,
    MALARIA_NEW_DESCRIPTION,
    MALARIA_OLD_DESCRIPTION,
    MALARIA_SLUG,
    MALARIA_STUDY_PARENTHETICAL,
    MUSTFIX_COPY_KEY,
    PAPER_NOTE_CONTENT,
    PAPER_STUDY_TEXT,
    TEXTILE_AUTHOR_URL,
    TEXTILE_FILE_PAGE,
    TEXTILE_IMAGE_URL,
    TEXTILE_LICENSE_URL,
    TEXTILE_NEW_CAPTION,
    TEXTILE_OLD_CAPTION,
    TEXTILE_SLUG,
)
from conftest import query


def _seeded(db_path):
    return create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)


def test_fresh_seed_ships_mustfix_copy(db_path):
    client = _seeded(db_path).test_client()
    assert (
        query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (MUSTFIX_COPY_KEY,))[0][0]
        == "done"
    )

    malaria = query(
        db_path, "SELECT description FROM problems WHERE slug = ?", (MALARIA_SLUG,)
    )[0]["description"]
    assert malaria == MALARIA_NEW_DESCRIPTION
    assert malaria == (
        "Malaria remains one of the deadliest preventable infectious diseases. "
        "It disproportionately kills young children in sub-Saharan Africa. "
        "Children under five, families in regions where malaria is regularly "
        "present, and strained health systems benefit when spread is stopped "
        "for the long term. World Health Organization (WHO)'s World Malaria "
        "Report 2026 estimated 287 million cases and 634,000 deaths globally "
        "in 2025. Of those deaths, 73% were children under five. Over 39 million "
        "doses of RTS,S and R21 vaccines have reached 25 African countries with "
        "Gavi, the Vaccine Alliance support. Progress means high multi-dose "
        "coverage of affordable malaria vaccines. It also means next-generation "
        "insecticide nets and antimalarials that overcome artemisinin "
        "resistance. Artemisinin resistance is resistance to a main malaria "
        "drug. Progress also means rigorously governed vector-control "
        "innovations such as gene drives. Gene drives are genetic changes that "
        "spread through a mosquito population. In Ghana, Kenya, and Malawi, "
        "introducing the RTS,S malaria vaccine in 2019 was associated with about "
        "one in eight deaths averted among young children eligible for three "
        "doses, excluding injury deaths, over a 46-month evaluation (The Lancet, "
        "2026; an observational evaluation of a programme in which areas were "
        "randomly assigned to introduce the vaccine in 2019 or to implement later)."
        "\n\n"
        "Existing work: WHO Global Malaria Programme; Gavi malaria vaccine "
        "rollout (RTS,S and R21/Matrix-M across 25 African countries); Target "
        "Malaria gene-drive mosquito research."
    )
    assert MALARIA_STUDY_PARENTHETICAL in malaria
    assert MALARIA_STUDY_PARENTHETICAL == (
        "(The Lancet, 2026; an observational evaluation of a programme in which "
        "areas were randomly assigned to introduce the vaccine in 2019 or to "
        "implement later)"
    )
    assert "meaning" not in malaria
    assert PAPER_STUDY_TEXT not in malaria
    paper = query(
        db_path,
        "SELECT content FROM research_notes n JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ? AND n.note_type = 'Paper'",
        (MALARIA_SLUG,),
    )[0]
    assert paper["content"] == PAPER_NOTE_CONTENT
    assert PAPER_STUDY_TEXT in paper["content"]

    page = html.unescape(
        client.get(f"/problems/{MALARIA_SLUG}").get_data(as_text=True)
    )
    assert MALARIA_STUDY_PARENTHETICAL in page
    assert PAPER_STUDY_TEXT in page

    caption = query(
        db_path,
        "SELECT caption FROM problem_media WHERE url = ?",
        (TEXTILE_IMAGE_URL,),
    )[0]["caption"]
    assert caption == TEXTILE_NEW_CAPTION
    textile = client.get(f"/problems/{TEXTILE_SLUG}").get_data(as_text=True)
    fig = textile.find('class="media-caption"')
    start = textile.find("Discarded clothing and other textiles (2014).", fig)
    caption_html = textile[start:textile.find("</figcaption>", start)]
    visible = html.unescape(__import__("re").sub(r"<[^>]+>", "", caption_html)).strip()
    assert visible == TEXTILE_NEW_CAPTION
    assert TEXTILE_AUTHOR_URL == TEXTILE_FILE_PAGE
    assert f'href="{TEXTILE_AUTHOR_URL}"' in caption_html
    assert "User:Ellen_Sillekens" not in caption_html
    assert f'href="{TEXTILE_LICENSE_URL}"' in caption_html
    assert f'href="{TEXTILE_FILE_PAGE}"' in caption_html
    assert "https://" not in visible

    note = query(
        db_path,
        "SELECT n.title, n.content FROM research_notes n "
        "JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ? AND n.source_url = ?",
        (AMR_SLUG, AMR_SOURCE),
    )[0]
    assert note["title"] == AMR_NEW_TITLE
    assert note["title"] == (
        "Low-resource clinics lack simple tests to distinguish infections and "
        "find drug resistance."
    )
    assert note["content"] == AMR_NEW_CONTENT
    assert note["content"] == (
        "World Health Organization (WHO)'s October 2, 2025 landscape analysis of "
        "lab tests for bacterial priority pathogens identifies persistent frontline "
        "gaps, especially in low- and middle-income countries. One gap is that "
        "mid-level hospital labs have no tests that look for many infections at "
        "once and can identify bloodstream infections directly from whole blood "
        "without growing bacteria in a lab dish. Another is insufficient access to "
        "tests that tell bacterial infections from viral ones, including tests for "
        "C-reactive protein (CRP) and procalcitonin. Procalcitonin is a blood "
        "marker that can help tell bacterial infection from other illness. A "
        "further gap is the limited availability of simple tests done at the "
        "clinic for primary and secondary care."
    )
    amr_page = html.unescape(
        client.get(f"/problems/{AMR_SLUG}").get_data(as_text=True)
    )
    assert AMR_NEW_TITLE in amr_page
    assert AMR_NEW_CONTENT in amr_page
    assert "meaning tests done at the clinic" not in amr_page


def test_mustfix_upgrade_rewrites_exact_originals_and_skips_curator_edits(db_path):
    _seeded(db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    from app.mustfix_copy import rewind_mustfix_copy

    rewind_mustfix_copy(conn)
    malaria_before = conn.execute(
        "SELECT updated_at FROM problems WHERE slug = ?", (MALARIA_SLUG,)
    ).fetchone()["updated_at"]
    conn.execute(
        "UPDATE problems SET description = ? WHERE slug = ?",
        ("Curator rewrote the malaria overview.", TEXTILE_SLUG),
    )
    conn.commit()
    conn.close()

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=False)
    with app.app_context():
        init_db()

    malaria = query(
        db_path,
        "SELECT description, updated_at FROM problems WHERE slug = ?",
        (MALARIA_SLUG,),
    )[0]
    assert malaria["description"] == MALARIA_NEW_DESCRIPTION
    assert malaria["updated_at"] == malaria_before
    textile = query(
        db_path, "SELECT description FROM problems WHERE slug = ?", (TEXTILE_SLUG,)
    )[0]["description"]
    assert textile == "Curator rewrote the malaria overview."
    caption = query(
        db_path, "SELECT caption FROM problem_media WHERE url = ?", (TEXTILE_IMAGE_URL,)
    )[0]["caption"]
    assert caption == TEXTILE_NEW_CAPTION
    note = query(
        db_path,
        "SELECT n.title, n.content FROM research_notes n "
        "JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ? AND n.source_url = ?",
        (AMR_SLUG, AMR_SOURCE),
    )[0]
    assert note["title"] == AMR_NEW_TITLE
    assert note["content"] == AMR_NEW_CONTENT


def test_mustfix_leaves_curator_edited_rows(db_path):
    _seeded(db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    from app.mustfix_copy import rewind_mustfix_copy

    rewind_mustfix_copy(conn)
    conn.execute(
        "UPDATE problems SET description = ? WHERE slug = ?",
        ("Curator kept this malaria lead.", MALARIA_SLUG),
    )
    conn.execute(
        "UPDATE problem_media SET caption = ? WHERE url = ?",
        ("Curator caption", TEXTILE_IMAGE_URL),
    )
    conn.execute(
        "UPDATE research_notes SET title = ?, content = ? WHERE title = ? AND content = ?",
        ("Curator bottleneck", "Curator body.", AMR_OLD_TITLE, AMR_OLD_CONTENT),
    )
    conn.commit()
    conn.close()

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=False)
    with app.app_context():
        init_db()

    assert (
        query(db_path, "SELECT description FROM problems WHERE slug = ?", (MALARIA_SLUG,))[0][
            "description"
        ]
        == "Curator kept this malaria lead."
    )
    assert (
        query(db_path, "SELECT caption FROM problem_media WHERE url = ?", (TEXTILE_IMAGE_URL,))[0][
            "caption"
        ]
        == "Curator caption"
    )
    titles = {
        row["title"]
        for row in query(
            db_path,
            "SELECT n.title FROM research_notes n JOIN problems p ON p.id = n.problem_id "
            "WHERE p.slug = ?",
            (AMR_SLUG,),
        )
    }
    assert "Curator bottleneck" in titles
    assert AMR_NEW_TITLE not in titles
    assert MALARIA_OLD_DESCRIPTION
    assert TEXTILE_OLD_CAPTION


def test_mustfix_upgrades_previous_mustfix_wording(db_path):
    _seeded(db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    from app.mustfix_copy import (
        AMR_PREV_MUSTFIX_CONTENT,
        AMR_PREV_MUSTFIX_TITLE,
        MALARIA_PREV_MUSTFIX_DESCRIPTION,
        MUSTFIX_COPY_V2_KEY,
        rewind_mustfix_copy,
    )

    rewind_mustfix_copy(conn)
    conn.execute(
        "UPDATE problems SET description = ? WHERE slug = ?",
        (MALARIA_PREV_MUSTFIX_DESCRIPTION, MALARIA_SLUG),
    )
    conn.execute(
        "UPDATE research_notes SET title = ?, content = ? WHERE title = ? AND content = ?",
        (
            AMR_PREV_MUSTFIX_TITLE,
            AMR_PREV_MUSTFIX_CONTENT,
            AMR_OLD_TITLE,
            AMR_OLD_CONTENT,
        ),
    )
    conn.execute(
        "INSERT OR REPLACE INTO schema_meta (key, value) VALUES (?, ?)",
        (MUSTFIX_COPY_KEY, "done"),
    )
    conn.commit()
    conn.close()

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=False)
    with app.app_context():
        init_db()

    malaria = query(
        db_path, "SELECT description FROM problems WHERE slug = ?", (MALARIA_SLUG,)
    )[0]["description"]
    assert malaria == MALARIA_NEW_DESCRIPTION
    note = query(
        db_path,
        "SELECT n.title, n.content FROM research_notes n "
        "JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ? AND n.source_url = ?",
        (AMR_SLUG, AMR_SOURCE),
    )[0]
    assert note["title"] == AMR_NEW_TITLE
    assert note["content"] == AMR_NEW_CONTENT
    assert (
        query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (MUSTFIX_COPY_V2_KEY,))[0][0]
        == "done"
    )


def test_photo_alt_only_special_cases_textile_caption():
    """Other captions keep main's alt text; only named credit captions are trimmed."""
    from app.mustfix_copy import TEXTILE_NEW_CAPTION
    from app.problems import _photo_alt_filter
    from app.seed_accepted_catalog_obesity_glp1 import IMAGE_ALT, IMAGE_CAPTION
    from app.seed_accepted_catalog_cancer_vaccines import (
        IMAGE_ALT as CANCER_VACCINES_IMAGE_ALT,
        IMAGE_CAPTION as CANCER_VACCINES_IMAGE_CAPTION,
    )

    assert _photo_alt_filter(TEXTILE_NEW_CAPTION) == (
        "Discarded clothing and other textiles (2014)."
    )
    assert _photo_alt_filter(IMAGE_CAPTION) == IMAGE_ALT
    assert _photo_alt_filter(CANCER_VACCINES_IMAGE_CAPTION) == CANCER_VACCINES_IMAGE_ALT
    other = "A solar farm at dusk. Panels in rows. Photo: Jane Roe, CC BY-SA 4.0, via Wikimedia Commons"
    assert _photo_alt_filter(other) == other
