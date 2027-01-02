"""Accepted research page improvements: fingerprints, citations, attribution."""
from __future__ import annotations

import html
import sqlite3

from app import create_app
from app.config import TestConfig
from app.db import connect, init_db
from app.page_improvements import (
    ITEM1_GLOSS,
    ITEM1_NOTE_CONTENT,
    ITEM1_NOTE_CONTENT_V1,
    ITEM1_PRELIMINARY,
    ITEM1_SOURCE,
    ITEM1_TEXT,
    ITEM2_DOI,
    ITEM2_TEXT,
    ITEM2_WHO,
    ITEM3_BOTTLENECK,
    ITEM3_BOTTLENECK_CONTENT,
    ITEM3_SOURCE,
    ITEM3_TEXT,
    ITEM4_FILE_PAGE,
    ITEM4_LICENSE_URL,
    ITEM4_NEW_URL,
    ITEM4_OLD_URL,
    ITEM5_NOTE_CONTENT,
    ITEM5_SOURCE,
    ITEM5_TEXT,
    ITEM6_BOTTLENECK,
    ITEM6_BOTTLENECK_CONTENT,
    ITEM6_BOTTLENECK_SOURCE,
    ITEM6_GLOSS,
    ITEM6_SOURCE,
    ITEM6_TEXT,
    ITEM6_US_NOTE_TITLE,
    MALARIA_GENE_DRIVE_NOTE_COUNT,
    NEW_NOTE_COUNT,
    OLD_DESCRIPTIONS,
    PAGE_IMPROVEMENTS_KEY,
    PAGE_IMPROVEMENTS_V2_KEY,
    PAGE_IMPROVEMENTS_V3_KEY,
    PAGE_IMPROVEMENTS_V4_KEY,
    SLUGS,
    new_description,
)
from conftest import query


def _seeded(db_path):
    return create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)


def _problem(db_path, slug):
    return query(
        db_path,
        "SELECT id, title, description, updated_at FROM problems WHERE slug = ?",
        (slug,),
    )[0]


def test_fresh_seed_ships_text_notes_and_attributed_image(db_path):
    client = _seeded(db_path).test_client()
    assert (
        query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (PAGE_IMPROVEMENTS_KEY,))[0][0]
        == "done"
    )
    assert (
        query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (PAGE_IMPROVEMENTS_V2_KEY,))[0][0]
        == "done"
    )
    assert (
        query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (PAGE_IMPROVEMENTS_V3_KEY,))[0][0]
        == "done"
    )
    assert (
        query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (PAGE_IMPROVEMENTS_V4_KEY,))[0][0]
        == "done"
    )
    from app.mustfix_copy import MALARIA_NEW_DESCRIPTION, MALARIA_SLUG

    for slug in OLD_DESCRIPTIONS:
        row = _problem(db_path, slug)
        expected = MALARIA_NEW_DESCRIPTION if slug == MALARIA_SLUG else new_description(slug)
        assert row["description"] == expected
        if slug != MALARIA_SLUG:
            for paragraph in OLD_DESCRIPTIONS[slug].split("\n\n"):
                assert paragraph in row["description"]

    deforestation = html.unescape(client.get(
        "/problems/halting-deforestation-by-protecting-standing-forests"
    ).get_data(as_text=True))
    assert ITEM1_TEXT in deforestation
    assert ITEM1_PRELIMINARY in deforestation
    assert deforestation.index(ITEM1_TEXT) < deforestation.index(ITEM1_PRELIMINARY)
    assert ITEM1_GLOSS in deforestation
    assert "final figure is due in the first half of 2027" in deforestation
    assert "consolidated figure" not in deforestation
    assert "INPE is Brazil's National Institute for Space Research." in deforestation
    assert "Brazil's National Institute for Space Research (INPE)." not in deforestation
    assert "10.9 million hectares" in deforestation
    assert ITEM1_SOURCE in deforestation
    assert "two-bar" not in deforestation.lower()

    malaria = html.unescape(client.get(
        "/problems/eliminating-malaria-with-next-generation-vaccines-and-vector-control"
    ).get_data(as_text=True))
    from app.mustfix_copy import MALARIA_NEW_DESCRIPTION, MALARIA_STUDY_PARENTHETICAL

    malaria_row = _problem(
        db_path, "eliminating-malaria-with-next-generation-vaccines-and-vector-control"
    )
    assert malaria_row["description"] == MALARIA_NEW_DESCRIPTION
    assert MALARIA_STUDY_PARENTHETICAL in malaria_row["description"]
    assert ITEM2_TEXT in malaria
    assert "associated with" in malaria
    assert (
        "(The Lancet, 2026; an observational evaluation of a cluster-randomised "
        "implementation programme. The programme randomly chose groups of areas "
        "to introduce the vaccine in 2019, while other groups introduced it later; "
        "researchers then tracked deaths in both groups.)"
    ) in malaria
    assert "compared areas rather than running a controlled experiment" not in malaria
    assert "randomly assigned at program level" not in malaria
    assert ITEM2_DOI in malaria
    assert ITEM2_WHO in malaria
    paper = query(
        db_path,
        "SELECT note_type, source_url, content FROM research_notes n "
        "JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ? AND n.source_url = ?",
        (
            "eliminating-malaria-with-next-generation-vaccines-and-vector-control",
            ITEM2_DOI,
        ),
    )[0]
    assert paper["note_type"] == "Paper"
    assert ITEM2_TEXT in paper["content"]
    assert "compared areas rather than running a controlled experiment" not in paper["content"]
    assert "randomly assigned at program level" not in paper["content"]

    textile = html.unescape(client.get(
        "/problems/scaling-textile-to-textile-recycling-to-end-apparel-landfill-waste"
    ).get_data(as_text=True))
    assert ITEM3_TEXT in textile
    assert ITEM3_BOTTLENECK in textile
    assert ITEM3_BOTTLENECK_CONTENT in textile
    assert "binding purchase commitments" in textile
    assert ITEM3_SOURCE in textile
    from app.mustfix_copy import (
        TEXTILE_AUTHOR_URL,
        TEXTILE_NEW_CAPTION,
    )

    assert ITEM4_NEW_URL in textile
    assert ITEM4_OLD_URL not in textile
    fig = textile.find('class="media-caption"')
    caption_start = textile.find("Discarded clothing and other textiles (2014).", fig)
    caption_html = textile[caption_start:caption_start + 700]
    caption_visible = html.unescape(
        __import__("re").sub(r"<[^>]+>", "", caption_html.split("</figcaption>")[0])
    )
    assert TEXTILE_NEW_CAPTION in caption_visible
    assert TEXTILE_AUTHOR_URL == ITEM4_FILE_PAGE
    assert f'href="{TEXTILE_AUTHOR_URL}"' in caption_html
    assert ">Ellen Sillekens</a>" in caption_html
    assert "User:Ellen_Sillekens" not in caption_html
    assert f'href="{ITEM4_LICENSE_URL}"' in caption_html
    assert ">CC BY-SA 4.0</a>" in caption_html
    assert f'href="{ITEM4_FILE_PAGE}"' in caption_html
    assert ">Wikimedia Commons</a>" in caption_html
    assert "https://creativecommons.org/licenses/by-sa/4.0" not in caption_visible
    assert "https://commons.wikimedia.org/wiki/File:" not in caption_visible
    assert 'alt="Discarded clothing and other textiles (2014)."' in textile
    assert "scene7.com" not in textile
    assert "Modifications: none." not in textile

    drowning = html.unescape(client.get(
        "/problems/preventing-drowning-deaths-through-childcare-barriers-and-swimming-skills"
    ).get_data(as_text=True))
    assert ITEM5_TEXT in drowning
    assert ITEM5_NOTE_CONTENT in drowning
    assert "WHO is the World Health Organization." in drowning
    assert "WHO means the World Health Organization" not in drowning
    assert "World Health Organization (WHO)." not in drowning
    assert "specific to Bangladesh" in drowning
    assert "Many countries lack national programmes" in drowning
    assert "Teaching_children_to_float.jpg" in drowning
    assert ITEM5_SOURCE in drowning

    grid = html.unescape(client.get(
        "/problems/connecting-new-clean-power-and-storage-to-the-grid-faster"
    ).get_data(as_text=True))
    assert ITEM6_TEXT in grid
    assert ITEM6_GLOSS in grid
    assert "IEA is the International Energy Agency." in grid
    assert "GW means gigawatts." in grid
    assert "IEA means the International Energy Agency" not in grid
    assert ITEM6_BOTTLENECK in grid
    assert ITEM6_BOTTLENECK_CONTENT in grid
    assert "Berkeley Lab's Queued Up 2026 Edition documents" not in grid
    assert ITEM6_US_NOTE_TITLE in grid
    assert "2,060 gigawatts (GW)" in grid
    assert ITEM6_SOURCE in grid
    bottleneck = query(
        db_path,
        "SELECT n.title, n.content, n.source_url FROM research_notes n "
        "JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ? AND n.note_type = 'Bottleneck' AND n.title = ?",
        (
            "connecting-new-clean-power-and-storage-to-the-grid-faster",
            ITEM6_BOTTLENECK,
        ),
    )[0]
    assert bottleneck["content"] == ITEM6_BOTTLENECK_CONTENT
    assert bottleneck["source_url"] == ITEM6_BOTTLENECK_SOURCE
    assert "New data centres" not in grid
    assert "range chart" not in grid.lower()


def test_note_and_media_counts_change_only_by_new_notes(db_path):
    _seeded(db_path)
    notes = query(db_path, "SELECT COUNT(*) AS c FROM research_notes")[0]["c"]
    media = query(db_path, "SELECT COUNT(*) AS c FROM problem_media")[0]["c"]
    problems = query(db_path, "SELECT COUNT(*) AS c FROM problems")[0]["c"]
    assert problems == 98
    assert media == 143
    assert notes == 360 + NEW_NOTE_COUNT + MALARIA_GENE_DRIVE_NOTE_COUNT


def test_upgrade_preserves_timestamps_and_leaves_other_pages(db_path):
    _seeded(db_path)
    from app.page_improvements import rewind_page_improvements

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    rewind_page_improvements(conn)
    conn.commit()
    conn.close()

    before_other = [
        tuple(row)
        for row in query(
            db_path,
            "SELECT slug, title, description, updated_at FROM problems "
            "WHERE slug NOT IN (?, ?, ?, ?, ?) ORDER BY slug",
            SLUGS,
        )
    ]
    before_times = {
        row["slug"]: row["updated_at"]
        for row in query(
            db_path,
            "SELECT slug, updated_at FROM problems WHERE slug IN (?, ?, ?, ?, ?)",
            SLUGS,
        )
    }
    before_notes = query(db_path, "SELECT COUNT(*) AS c FROM research_notes")[0]["c"]
    before_media = query(db_path, "SELECT COUNT(*) AS c FROM problem_media")[0]["c"]

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=False)
    with app.app_context():
        init_db()

    after_other = [
        tuple(row)
        for row in query(
            db_path,
            "SELECT slug, title, description, updated_at FROM problems "
            "WHERE slug NOT IN (?, ?, ?, ?, ?) ORDER BY slug",
            SLUGS,
        )
    ]
    assert after_other == before_other
    for slug, stamp in before_times.items():
        assert _problem(db_path, slug)["updated_at"] == stamp
    assert (
        query(db_path, "SELECT COUNT(*) AS c FROM research_notes")[0]["c"]
        == before_notes + NEW_NOTE_COUNT + MALARIA_GENE_DRIVE_NOTE_COUNT
    )
    assert query(db_path, "SELECT COUNT(*) AS c FROM problem_media")[0]["c"] == before_media
    assert _problem(db_path, "halting-deforestation-by-protecting-standing-forests")["description"] == new_description(
        "halting-deforestation-by-protecting-standing-forests"
    )


def test_curator_edits_are_not_clobbered(db_path):
    _seeded(db_path)
    from app.page_improvements import rewind_page_improvements

    slug = "halting-deforestation-by-protecting-standing-forests"
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    rewind_page_improvements(conn)
    conn.execute(
        "UPDATE problems SET description = ? WHERE slug = ?",
        ("Curator rewrote the deforestation overview.", slug),
    )
    conn.execute(
        "UPDATE research_notes SET title = ? WHERE title = ?",
        (
            "Curator bottleneck headline",
            "Chemical textile recyclers remain stuck between pilot and commercial scale due to scarce brand purchase commitments, blended cotton-polyester waste, and immature sorting.",
        ),
    )
    conn.execute(
        "UPDATE problem_media SET caption = ? WHERE url = ?",
        ("Curator caption", ITEM4_OLD_URL),
    )
    conn.commit()
    conn.close()

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=False)
    with app.app_context():
        init_db()

    assert _problem(db_path, slug)["description"] == "Curator rewrote the deforestation overview."
    titles = {
        row["title"]
        for row in query(
            db_path,
            "SELECT n.title FROM research_notes n JOIN problems p ON p.id = n.problem_id "
            "WHERE p.slug = ?",
            ("scaling-textile-to-textile-recycling-to-end-apparel-landfill-waste",),
        )
    }
    assert "Curator bottleneck headline" in titles
    assert ITEM3_BOTTLENECK not in titles
    caption = query(
        db_path,
        "SELECT caption, url FROM problem_media WHERE url = ?",
        (ITEM4_OLD_URL,),
    )[0]
    assert caption["caption"] == "Curator caption"


def test_v1_database_receives_the_review_wording(db_path):
    _seeded(db_path)
    from app.page_improvements import (
        ITEM1_NOTE_CONTENT_V1,
        ITEM1_NOTE_TITLE_V1,
        ITEM3_BOTTLENECK_V1,
        v1_description,
    )

    slug = "halting-deforestation-by-protecting-standing-forests"
    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE problems SET description = ? WHERE slug = ?",
        (v1_description(slug), slug),
    )
    conn.execute(
        "UPDATE research_notes SET title = ?, content = ? WHERE source_url = ?",
        (ITEM1_NOTE_TITLE_V1, ITEM1_NOTE_CONTENT_V1, ITEM1_SOURCE),
    )
    conn.execute(
        "UPDATE research_notes SET title = ? WHERE title = ?",
        (ITEM3_BOTTLENECK_V1, ITEM3_BOTTLENECK),
    )
    conn.execute(
        "DELETE FROM schema_meta WHERE key = ?",
        (PAGE_IMPROVEMENTS_V2_KEY,),
    )
    conn.execute(
        "DELETE FROM schema_meta WHERE key = ?",
        (PAGE_IMPROVEMENTS_V3_KEY,),
    )
    conn.execute(
        "DELETE FROM schema_meta WHERE key = ?",
        (PAGE_IMPROVEMENTS_V4_KEY,),
    )
    before = query(
        db_path,
        "SELECT updated_at FROM problems WHERE slug = ?",
        (slug,),
    )[0]["updated_at"]
    conn.commit()
    conn.close()

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=False)
    with app.app_context():
        init_db()

    assert _problem(db_path, slug)["description"] == new_description(slug)
    assert _problem(db_path, slug)["updated_at"] == before
    note = query(
        db_path,
        "SELECT title, content FROM research_notes WHERE source_url = ?",
        (ITEM1_SOURCE,),
    )[0]
    assert note["title"] == ITEM1_TEXT + " " + ITEM1_PRELIMINARY
    assert note["content"] == ITEM1_NOTE_CONTENT
    titles = {
        row["title"]
        for row in query(
            db_path,
            "SELECT n.title FROM research_notes n JOIN problems p ON p.id = n.problem_id "
            "WHERE p.slug = ?",
            ("scaling-textile-to-textile-recycling-to-end-apparel-landfill-waste",),
        )
    }
    assert ITEM3_BOTTLENECK in titles
    assert ITEM3_BOTTLENECK_V1 not in titles


def test_v2_database_receives_the_qa_wording(db_path):
    _seeded(db_path)
    from app.page_improvements import (
        ITEM1_NOTE_TITLE_V2,
        ITEM2_NOTE_CONTENT_V2,
        ITEM2_NOTE_TITLE,
        ITEM5_NOTE_CONTENT_V2,
        ITEM5_NOTE_TITLE,
        ITEM6_BOTTLENECK_CONTENT_V2,
        ITEM6_BOTTLENECK_SOURCE_V2,
        ITEM6_BOTTLENECK_V2,
        ITEM6_GLOSS_V2,
        v2_description,
    )

    conn = sqlite3.connect(db_path)
    for slug in (
        "halting-deforestation-by-protecting-standing-forests",
        "eliminating-malaria-with-next-generation-vaccines-and-vector-control",
        "connecting-new-clean-power-and-storage-to-the-grid-faster",
    ):
        conn.execute(
            "UPDATE problems SET description = ? WHERE slug = ?",
            (v2_description(slug), slug),
        )
    conn.execute(
        "UPDATE research_notes SET title = ?, content = ? WHERE source_url = ?",
        (ITEM1_NOTE_TITLE_V2, ITEM1_NOTE_CONTENT_V1, ITEM1_SOURCE),
    )
    conn.execute(
        "UPDATE research_notes SET content = ? WHERE title = ?",
        (ITEM2_NOTE_CONTENT_V2, ITEM2_NOTE_TITLE),
    )
    conn.execute(
        "UPDATE research_notes SET content = ? WHERE title = ?",
        (ITEM5_NOTE_CONTENT_V2, ITEM5_NOTE_TITLE),
    )
    conn.execute(
        "UPDATE research_notes SET content = ? WHERE title = ?",
        (ITEM6_GLOSS_V2, ITEM6_TEXT),
    )
    conn.execute(
        "UPDATE research_notes SET title = ?, content = ?, source_url = ? WHERE title = ?",
        (
            ITEM6_BOTTLENECK_V2,
            ITEM6_BOTTLENECK_CONTENT_V2,
            ITEM6_BOTTLENECK_SOURCE_V2,
            ITEM6_BOTTLENECK,
        ),
    )
    conn.execute(
        "DELETE FROM schema_meta WHERE key = ?",
        (PAGE_IMPROVEMENTS_V3_KEY,),
    )
    conn.execute(
        "DELETE FROM schema_meta WHERE key = ?",
        (PAGE_IMPROVEMENTS_V4_KEY,),
    )
    from app.mustfix_copy import MUSTFIX_COPY_KEY, MUSTFIX_COPY_V2_KEY

    conn.execute("DELETE FROM schema_meta WHERE key = ?", (MUSTFIX_COPY_KEY,))
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (MUSTFIX_COPY_V2_KEY,))
    before = query(
        db_path,
        "SELECT updated_at FROM problems WHERE slug = ?",
        ("halting-deforestation-by-protecting-standing-forests",),
    )[0]["updated_at"]
    conn.commit()
    conn.close()

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=False)
    with app.app_context():
        init_db()

    assert _problem(db_path, "halting-deforestation-by-protecting-standing-forests")[
        "description"
    ] == new_description("halting-deforestation-by-protecting-standing-forests")
    assert _problem(db_path, "halting-deforestation-by-protecting-standing-forests")[
        "updated_at"
    ] == before
    from app.mustfix_copy import MALARIA_NEW_DESCRIPTION

    assert _problem(db_path, "eliminating-malaria-with-next-generation-vaccines-and-vector-control")[
        "description"
    ] == MALARIA_NEW_DESCRIPTION
    note = query(
        db_path,
        "SELECT title, content FROM research_notes WHERE source_url = ?",
        (ITEM1_SOURCE,),
    )[0]
    assert note["title"] == ITEM1_TEXT + " " + ITEM1_PRELIMINARY
    assert note["content"] == ITEM1_NOTE_CONTENT
    bottleneck = query(
        db_path,
        "SELECT title, content, source_url FROM research_notes WHERE title = ?",
        (ITEM6_BOTTLENECK,),
    )[0]
    assert bottleneck["content"] == ITEM6_BOTTLENECK_CONTENT
    assert bottleneck["source_url"] == ITEM6_BOTTLENECK_SOURCE
    us_note = query(
        db_path,
        "SELECT title FROM research_notes WHERE title = ?",
        (ITEM6_US_NOTE_TITLE,),
    )
    assert us_note


def test_v3_database_receives_the_sentence_wording(db_path):
    _seeded(db_path)
    from app.page_improvements import (
        ITEM1_NOTE_CONTENT_V3,
        ITEM2_NOTE_CONTENT_V3,
        ITEM2_NOTE_TITLE,
        ITEM5_NOTE_CONTENT_V3,
        ITEM5_NOTE_TITLE,
        ITEM6_GLOSS_V3,
        v3_description,
    )

    conn = sqlite3.connect(db_path)
    for slug in (
        "halting-deforestation-by-protecting-standing-forests",
        "eliminating-malaria-with-next-generation-vaccines-and-vector-control",
        "connecting-new-clean-power-and-storage-to-the-grid-faster",
    ):
        conn.execute(
            "UPDATE problems SET description = ? WHERE slug = ?",
            (v3_description(slug), slug),
        )
    conn.execute(
        "UPDATE research_notes SET content = ? WHERE source_url = ?",
        (ITEM1_NOTE_CONTENT_V3, ITEM1_SOURCE),
    )
    conn.execute(
        "UPDATE research_notes SET content = ? WHERE title = ?",
        (ITEM2_NOTE_CONTENT_V3, ITEM2_NOTE_TITLE),
    )
    conn.execute(
        "UPDATE research_notes SET content = ? WHERE title = ?",
        (ITEM5_NOTE_CONTENT_V3, ITEM5_NOTE_TITLE),
    )
    conn.execute(
        "UPDATE research_notes SET content = ? WHERE title = ?",
        (ITEM6_GLOSS_V3, ITEM6_TEXT),
    )
    conn.execute(
        "DELETE FROM schema_meta WHERE key = ?",
        (PAGE_IMPROVEMENTS_V4_KEY,),
    )
    from app.mustfix_copy import MUSTFIX_COPY_KEY, MUSTFIX_COPY_V2_KEY

    conn.execute("DELETE FROM schema_meta WHERE key = ?", (MUSTFIX_COPY_KEY,))
    conn.execute("DELETE FROM schema_meta WHERE key = ?", (MUSTFIX_COPY_V2_KEY,))
    before = query(
        db_path,
        "SELECT updated_at FROM problems WHERE slug = ?",
        ("eliminating-malaria-with-next-generation-vaccines-and-vector-control",),
    )[0]["updated_at"]
    conn.commit()
    conn.close()

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=False)
    with app.app_context():
        init_db()

    from app.mustfix_copy import MALARIA_NEW_DESCRIPTION, MALARIA_STUDY_PARENTHETICAL

    malaria = _problem(
        db_path, "eliminating-malaria-with-next-generation-vaccines-and-vector-control"
    )
    assert malaria["description"] == MALARIA_NEW_DESCRIPTION
    assert malaria["updated_at"] == before
    assert MALARIA_STUDY_PARENTHETICAL in malaria["description"]
    assert "cluster-randomised implementation programme" not in malaria["description"]
    assert "compared areas rather than running a controlled experiment" not in malaria["description"]
    assert "randomly assigned at program level" not in malaria["description"]
    paper = query(
        db_path,
        "SELECT content FROM research_notes WHERE title = ?",
        (ITEM2_NOTE_TITLE,),
    )[0]
    assert ITEM2_TEXT in paper["content"]
    assert _problem(db_path, "halting-deforestation-by-protecting-standing-forests")[
        "description"
    ] == new_description("halting-deforestation-by-protecting-standing-forests")
    note = query(
        db_path,
        "SELECT content FROM research_notes WHERE source_url = ?",
        (ITEM1_SOURCE,),
    )[0]
    assert note["content"] == ITEM1_NOTE_CONTENT


def test_second_startup_is_a_noop(db_path):
    app = _seeded(db_path)
    notes = query(db_path, "SELECT COUNT(*) AS c FROM research_notes")[0]["c"]
    with app.app_context():
        assert init_db() == "no changes"
    assert query(db_path, "SELECT COUNT(*) AS c FROM research_notes")[0]["c"] == notes
    assert (
        query(db_path, "SELECT value FROM schema_meta WHERE key = ?", (PAGE_IMPROVEMENTS_KEY,))[0][0]
        == "done"
    )


def test_existing_note_timestamps_stay_put(db_path):
    _seeded(db_path)
    from app.page_improvements import rewind_page_improvements

    conn = connect(str(db_path))
    try:
        rewind_page_improvements(conn)
        conn.execute(
            "UPDATE research_notes SET updated_at = ? WHERE note_type = 'Bottleneck' AND problem_id = ("
            "SELECT id FROM problems WHERE slug = ?)",
            ("2026-01-02T00:00:00Z", "connecting-new-clean-power-and-storage-to-the-grid-faster"),
        )
        conn.commit()
    finally:
        conn.close()

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=False)
    with app.app_context():
        init_db()
    row = query(
        db_path,
        "SELECT title, updated_at FROM research_notes WHERE note_type = 'Bottleneck' AND problem_id = ("
        "SELECT id FROM problems WHERE slug = ?)",
        ("connecting-new-clean-power-and-storage-to-the-grid-faster",),
    )[0]
    assert row["title"] == ITEM6_BOTTLENECK
    assert row["updated_at"] == "2026-01-02T00:00:00Z"
