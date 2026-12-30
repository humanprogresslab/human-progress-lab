"""CPO must-fix copy for malaria, textile recycling, and AMR pages.

Runs after the plain-language copy batches and the research page
improvements so fingerprints match the live catalog text. A problem
description, bottleneck note, or media caption is updated only when the
stored text still equals the pre-fix wording. ``updated_at`` is left
unchanged. Curator-edited rows stay untouched. The marker
``cpo_mustfix_copy_v1`` records the first pass. ``cpo_mustfix_copy_v2``
upgrades rows that already received the first must-fix wording, then
later startups are a no-op.

Compatible with SQLite and PostgreSQL.
"""
from __future__ import annotations

from .page_improvements import (
    ITEM2_DOI,
    ITEM2_NOTE_CONTENT,
    ITEM2_NOTE_TITLE,
    ITEM2_TEXT,
    ITEM4_CAPTION,
    ITEM4_FILE_PAGE,
    ITEM4_LICENSE_URL,
    ITEM4_NEW_URL,
    new_description,
)

MUSTFIX_COPY_KEY = "cpo_mustfix_copy_v1"
MUSTFIX_COPY_V2_KEY = "cpo_mustfix_copy_v2"

MALARIA_SLUG = "eliminating-malaria-with-next-generation-vaccines-and-vector-control"
TEXTILE_SLUG = "scaling-textile-to-textile-recycling-to-end-apparel-landfill-waste"
AMR_SLUG = "antimicrobial-resistance"

MALARIA_OLD_DESCRIPTION = new_description(MALARIA_SLUG)
MALARIA_LEAD = (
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
)
MALARIA_EXISTING_WORK = (
    "Existing work: WHO Global Malaria Programme; Gavi malaria vaccine "
    "rollout (RTS,S and R21/Matrix-M across 25 African countries); Target "
    "Malaria gene-drive mosquito research."
)
MALARIA_NEW_DESCRIPTION = MALARIA_LEAD + "\n\n" + MALARIA_EXISTING_WORK
MALARIA_STUDY_PARENTHETICAL = (
    "(The Lancet, 2026; an observational evaluation of a programme in which "
    "areas were randomly assigned to introduce the vaccine in 2019 or to "
    "implement later)"
)
MALARIA_PREV_MUSTFIX_DESCRIPTION = (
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
    "2026; areas were randomly assigned to start the vaccine in 2019 or later)."
    "\n\n"
    "Existing work: WHO Global Malaria Programme; Gavi malaria vaccine "
    "rollout (RTS,S and R21/Matrix-M across 25 African countries); Target "
    "Malaria gene-drive mosquito research."
)

TEXTILE_OLD_CAPTION = ITEM4_CAPTION
TEXTILE_NEW_CAPTION = (
    "Discarded clothing and other textiles (2014). Illustrative image, not a "
    "recycling plant. Photo: Ellen Sillekens, CC BY-SA 4.0, via Wikimedia Commons"
)
TEXTILE_AUTHOR_URL = ITEM4_FILE_PAGE
TEXTILE_LICENSE_URL = ITEM4_LICENSE_URL
TEXTILE_FILE_PAGE = ITEM4_FILE_PAGE
TEXTILE_IMAGE_URL = ITEM4_NEW_URL

AMR_OLD_TITLE = (
    "Low-resource clinics lack simple tests done at the clinic, tests that "
    "tell bacterial infections from viral ones, and blood-infection tests "
    "that skip growing bacteria in a lab dish for priority drug-resistant "
    "pathogens."
)
AMR_OLD_CONTENT = (
    "World Health Organization (WHO)'s October 2, 2025 landscape analysis of "
    "lab tests for bacterial priority pathogens identifies persistent frontline "
    "gaps—especially in low- and middle-income countries—including no tests "
    "that look for many infections at once for mid-level hospital labs to "
    "identify bloodstream infections directly from whole blood without culture, "
    "insufficient access to tests that tell bacterial infections from viral "
    "ones (such as C-reactive protein (CRP) and procalcitonin, a blood marker "
    "that can help tell bacterial infection from other illness), and limited "
    "simple point-of-care tools, meaning tests done at the clinic, for primary "
    "and secondary care."
)
AMR_NEW_TITLE = (
    "Low-resource clinics lack simple tests to distinguish infections and "
    "find drug resistance."
)
AMR_NEW_CONTENT = (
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
AMR_PREV_MUSTFIX_TITLE = (
    "Low-resource clinics lack simple tests done at the clinic: tests that "
    "tell bacterial from viral infections, and blood tests that find "
    "drug-resistant bacteria without growing them in a lab dish."
)
AMR_PREV_MUSTFIX_CONTENT = (
    "World Health Organization (WHO)'s October 2, 2025 landscape analysis of "
    "lab tests for bacterial priority pathogens identifies persistent frontline "
    "gaps, especially in low- and middle-income countries. Those gaps include "
    "no tests that look for many infections at once for mid-level hospital labs "
    "to identify bloodstream infections directly from whole blood without "
    "culture, insufficient access to tests that tell bacterial infections from "
    "viral ones (such as C-reactive protein (CRP) and procalcitonin, a blood "
    "marker that can help tell bacterial infection from other illness), and "
    "limited simple tests done at the clinic for primary and secondary care."
)
AMR_SOURCE = (
    "https://www.who.int/news/item/02-10-2025-who-releases-new-reports-on-new-"
    "tests-and-treatments-in-development-for-bacterial-infections"
)
AMR_AUTHOR = "Human Progress Lab"


def _tables(conn) -> set[str]:
    from .db import _tables as db_tables

    return db_tables(conn)


def _meta(conn, key):
    from .db import _meta as db_meta

    return db_meta(conn, key)


def _set_meta(conn, key, value):
    from .db import _set_meta as db_set_meta

    db_set_meta(conn, key, value)


def _problem_id(conn, slug):
    row = conn.execute("SELECT id FROM problems WHERE slug = ?", (slug,)).fetchone()
    if row is None:
        return None
    return row["id"]


def apply_mustfix_copy(conn) -> list[str]:
    """Apply the CPO must-fix copy once, without clobbering curator edits."""
    tables = _tables(conn)
    if "problems" not in tables or "research_notes" not in tables:
        return []
    if "schema_meta" in tables and _meta(conn, MUSTFIX_COPY_V2_KEY) is not None:
        return []
    updated = 0
    cur = conn.execute(
        "UPDATE problems SET description = ? WHERE slug = ? AND description = ?",
        (MALARIA_NEW_DESCRIPTION, MALARIA_SLUG, MALARIA_OLD_DESCRIPTION),
    )
    updated += int(cur.rowcount or 0)
    cur = conn.execute(
        "UPDATE problems SET description = ? WHERE slug = ? AND description = ?",
        (MALARIA_NEW_DESCRIPTION, MALARIA_SLUG, MALARIA_PREV_MUSTFIX_DESCRIPTION),
    )
    updated += int(cur.rowcount or 0)

    textile_id = _problem_id(conn, TEXTILE_SLUG)
    if textile_id is not None and "problem_media" in tables:
        cur = conn.execute(
            "UPDATE problem_media SET caption = ? "
            "WHERE problem_id = ? AND url = ? AND caption = ?",
            (TEXTILE_NEW_CAPTION, textile_id, TEXTILE_IMAGE_URL, TEXTILE_OLD_CAPTION),
        )
        updated += int(cur.rowcount or 0)

    amr_id = _problem_id(conn, AMR_SLUG)
    if amr_id is not None:
        cur = conn.execute(
            "UPDATE research_notes SET title = ?, content = ? "
            "WHERE problem_id = ? AND note_type = 'Bottleneck' AND title = ? "
            "AND content = ? AND source_url = ? AND author = ?",
            (
                AMR_NEW_TITLE,
                AMR_NEW_CONTENT,
                amr_id,
                AMR_OLD_TITLE,
                AMR_OLD_CONTENT,
                AMR_SOURCE,
                AMR_AUTHOR,
            ),
        )
        updated += int(cur.rowcount or 0)
        cur = conn.execute(
            "UPDATE research_notes SET title = ?, content = ? "
            "WHERE problem_id = ? AND note_type = 'Bottleneck' AND title = ? "
            "AND content = ? AND source_url = ? AND author = ?",
            (
                AMR_NEW_TITLE,
                AMR_NEW_CONTENT,
                amr_id,
                AMR_PREV_MUSTFIX_TITLE,
                AMR_PREV_MUSTFIX_CONTENT,
                AMR_SOURCE,
                AMR_AUTHOR,
            ),
        )
        updated += int(cur.rowcount or 0)

    if "schema_meta" in tables:
        _set_meta(conn, MUSTFIX_COPY_KEY, "done")
        _set_meta(conn, MUSTFIX_COPY_V2_KEY, "done")
    if updated:
        return [f"applied CPO must-fix copy on {updated} rows"]
    return []


def rewind_mustfix_copy(conn) -> None:
    """Restore fingerprint-matching must-fix rows to the pre-fix catalog.

    Used by tests that rebuild an older database. Curator-edited rows stay.
    """
    tables = _tables(conn)
    if "problems" not in tables:
        return
    conn.execute(
        "UPDATE problems SET description = ? WHERE slug = ? AND description = ?",
        (MALARIA_OLD_DESCRIPTION, MALARIA_SLUG, MALARIA_NEW_DESCRIPTION),
    )
    conn.execute(
        "UPDATE problems SET description = ? WHERE slug = ? AND description = ?",
        (MALARIA_OLD_DESCRIPTION, MALARIA_SLUG, MALARIA_PREV_MUSTFIX_DESCRIPTION),
    )
    textile_id = _problem_id(conn, TEXTILE_SLUG)
    if textile_id is not None and "problem_media" in tables:
        conn.execute(
            "UPDATE problem_media SET caption = ? "
            "WHERE problem_id = ? AND url = ? AND caption = ?",
            (TEXTILE_OLD_CAPTION, textile_id, TEXTILE_IMAGE_URL, TEXTILE_NEW_CAPTION),
        )
    amr_id = _problem_id(conn, AMR_SLUG)
    if amr_id is not None and "research_notes" in tables:
        conn.execute(
            "UPDATE research_notes SET title = ?, content = ? "
            "WHERE problem_id = ? AND note_type = 'Bottleneck' AND title = ? "
            "AND content = ? AND source_url = ? AND author = ?",
            (
                AMR_OLD_TITLE,
                AMR_OLD_CONTENT,
                amr_id,
                AMR_NEW_TITLE,
                AMR_NEW_CONTENT,
                AMR_SOURCE,
                AMR_AUTHOR,
            ),
        )
        conn.execute(
            "UPDATE research_notes SET title = ?, content = ? "
            "WHERE problem_id = ? AND note_type = 'Bottleneck' AND title = ? "
            "AND content = ? AND source_url = ? AND author = ?",
            (
                AMR_OLD_TITLE,
                AMR_OLD_CONTENT,
                amr_id,
                AMR_PREV_MUSTFIX_TITLE,
                AMR_PREV_MUSTFIX_CONTENT,
                AMR_SOURCE,
                AMR_AUTHOR,
            ),
        )
    if "schema_meta" in tables:
        conn.execute("DELETE FROM schema_meta WHERE key = ?", (MUSTFIX_COPY_KEY,))
        conn.execute("DELETE FROM schema_meta WHERE key = ?", (MUSTFIX_COPY_V2_KEY,))


# Imported by tests that still assert the Paper note kept the full study wording.
PAPER_NOTE_TITLE = ITEM2_NOTE_TITLE
PAPER_NOTE_CONTENT = ITEM2_NOTE_CONTENT
PAPER_NOTE_DOI = ITEM2_DOI
PAPER_STUDY_TEXT = ITEM2_TEXT
