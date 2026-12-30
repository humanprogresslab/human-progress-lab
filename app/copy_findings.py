"""Dated, sourced copy fixes for five existing problem pages.

Fresh databases seed the updated catalog text. Existing production databases
still hold the previous wording, so this module rewrites matching rows once.
``copy_shareable_findings_v1`` is checked first: if the marker exists, the
migration returns immediately and does not run again on startup.

Each of the five problems is handled on its own. A missing problem is skipped
and the others still update. The marker is written after that pass.

Care-robot notes are replaced or deleted only when the title and text exactly
equal the original seeded values. Content review cleared those duplicate
bodies to an empty string, so an exact original title with that cleared empty
body is treated as the same original note. Edited notes and curator-added
notes are left untouched.

When an exact original note is deleted, corrections that pointed at it are
repointed to the replacement note so ``note_id`` is not left NULL. If no
replacement note exists, the original note is kept.

Compatible with SQLite and PostgreSQL.
"""
from __future__ import annotations

COPY_FINDINGS_KEY = "copy_shareable_findings_v1"

ROAD_SLUG = (
    "cutting-road-traffic-deaths-in-low-and-middle-income-countries-with-ai-road-safety-audits"
)
CARE_SLUG = "supporting-overstretched-elder-care-workers-with-care-robots"
CERVICAL_SLUG = "eliminating-cervical-cancer-through-hpv-vaccination-and-screening"
CORAL_SLUG = "restoring-heat-resilient-coral-reefs-at-scale-to-protect-coastal-communities"
ELECTRICITY_SLUG = "bringing-affordable-electricity-to-people-without-power"

TARGET_SLUGS = (ROAD_SLUG, CARE_SLUG, CERVICAL_SLUG, CORAL_SLUG, ELECTRICITY_SLUG)

WHO_ROAD_2026_URL = (
    "https://www.who.int/news/item/20-07-2026-road-deaths-fall-by-21--globally-but-stronger-action-is-needed-to-save-lives"
)
CARE_ROBOT_DOI_URL = "https://doi.org/10.3934/har.2026001"
LANCET_CERVICAL_DOI_URL = "https://doi.org/10.1016/S0140-6736(26)00918-9"
WHO_CERVICAL_SCREENING_URL = (
    "https://www.who.int/news/item/17-11-2026-countries-expand-cervical-cancer-screening-and-treatment--bringing-elimination-closer"
)
NOAA_CORAL_URL = (
    "https://www.nesdis.noaa.gov/news/worlds-fourth-mass-coral-bleaching-event-likely-ended-2025"
)
MISSION_300_URL = (
    "https://www.worldbank.org/en/news/press-release/2026/06/16/under-mission-300-a-new-way-of-doing-business-connects-over-50-million-people-to-electricity-across-africa"
)
STANFORD_CARE_URL = (
    "https://news.stanford.edu/stories/2026/08/care-robots-japan-employment-labor-shortage-research"
)
LANCET_CERVICAL_EUROPEPMC_URL = "https://europepmc.org/article/MED/42309117"

ROAD_OLD_OPENING = (
    "Road traffic crashes kill roughly 1.19 million people every year and remain the "
    "leading cause of death for children and young adults aged 5–29"
)
ROAD_V1_OPENING = (
    "WHO reported 1.16 million deaths in 2025 (WHO, Jul 2026). The global road death "
    "rate fell 21% from 2011 to 2025. Road crashes remain the leading cause of death "
    "for children and young adults aged 5–29"
)
ROAD_NEW_OPENING = (
    "Road crashes killed 1.16 million people in 2025, the World Health Organization "
    "(WHO) reported in July 2026. The global road death rate fell 21% from 2011 to "
    "2025. Road crashes remain the leading cause of death for children and young "
    "adults aged 5–29"
)
ROAD_OLD_EXISTING = (
    "WHO Global Status Report on Road Safety (2023) & SaveLIVES technical package"
)
ROAD_V1_EXISTING = (
    "WHO road-safety reporting, including 1.16 million deaths in 2025 (WHO, Jul 2026) "
    "and a 21% fall in the global road death rate from 2011 to 2025, plus the "
    "SaveLIVES technical package"
)
ROAD_NEW_EXISTING = (
    "WHO road-safety reporting, including that road crashes killed 1.16 million "
    "people in 2025 (WHO, July 2026) and that the global road death rate fell 21% "
    "from 2011 to 2025, plus WHO's Save LIVES package of proven road-safety measures"
)
ROAD_OLD_NOTE_TITLE = (
    "WHO Global Status Report on Road Safety documents 1.19M annual deaths and slow progress"
)
ROAD_OLD_NOTE_CONTENT = (
    "WHO's Global Status Report on Road Safety 2023 found that annual global road "
    "fatalities declined 5% between 2010 and 2021 to 1.19 million deaths per year, "
    "leaving the world far behind the UN target to halve road deaths by 2030."
)
ROAD_2026_NOTE_TITLE = (
    "WHO reports a 21% decline in the global road traffic death rate between "
    "2011 and 2025"
)

CARE_OLD_NOTES = (
    {
        "title": "Care robots in Japanese nursing homes",
        "content": "Care robots in Japanese nursing homes.",
    },
    {
        "title": (
            "Stanford-led study (2026) found robot adoption raised care worker "
            "employment by 28% and eased retention problems"
        ),
        "content": (
            "Stanford-led study (2026) found robot adoption raised care worker "
            "employment by 28% and eased retention problems."
        ),
    },
)
CARE_OLD_TITLES = tuple(note["title"] for note in CARE_OLD_NOTES)
CARE_V1_NOTE_CONTENT = (
    "This is one study using 2017 data. Eggleston, Iizuka, Lee, and Xi estimated "
    "that robot adoption in Japanese nursing homes was associated with 28% more "
    "care workers and 39% more nurses. Those staffing increases were entirely "
    "among non-regular employees."
)
CARE_NEW_NOTE = {
    "title": (
        "One 2026 study of Japanese nursing homes linked care robots to 28% more "
        "care workers and 39% more nurses"
    ),
    "note_type": "Paper",
    "content": (
        "This is one study using 2017 data. Eggleston, Iizuka, Lee, and Xi estimated "
        "that robot adoption in Japanese nursing homes was associated with 28% more "
        "care workers and 39% more nurses. Those staffing increases were entirely "
        "among part-time or temporary staff."
    ),
    "source_url": CARE_ROBOT_DOI_URL,
    "author": "Eggleston, Iizuka, Lee, and Xi (Health Affairs Review)",
}

CERVICAL_OLD_OPENING = (
    "There were around 604,000 new cases of cervical cancer and around 280,000 deaths "
    "from the disease in 2024."
)
CERVICAL_V1_OPENING = (
    "England recorded 0 deaths among women aged 20–24 from 2020 to 2024 "
    "(Lancet 2026, observational). That compares with 23.1 deaths expected from "
    "historical rates. WHO reported in November 2026 that three in five women aged "
    "30–49 have never been screened for cervical cancer. There were around 604,000 "
    "new cases of cervical cancer and around 280,000 deaths from the disease in 2024."
)
CERVICAL_NEW_OPENING = (
    "England recorded zero cervical cancer deaths among women aged 20–24 from 2020 "
    "to 2024, against 23.1 expected (The Lancet, 2026). WHO reported in November "
    "2026 that three in five women aged 30–49 have never been screened for cervical "
    "cancer. There were around 604,000 new cases of cervical cancer and around "
    "280,000 deaths from the disease in 2024."
)
CERVICAL_NOTE_TITLE = (
    "HPV vaccination in England was followed by a sharp fall in cervical cancer "
    "deaths among young women"
)
CERVICAL_OLD_NOTE_CONTENT = (
    "A 2026 Lancet analysis of population data from England found no cervical cancer "
    "deaths among women aged 20–24 between 2020 and 2024, compared with 23.1 "
    "expected deaths based on historical rates. Around 88–90% of this group had "
    "been vaccinated at ages 12–13. The authors describe the findings as "
    "observational."
)
CERVICAL_NEW_NOTE_CONTENT = (
    "A 2026 Lancet analysis of population data from England found no cervical cancer "
    "deaths among women aged 20–24 between 2020 and 2024, compared with 23.1 "
    "expected deaths based on historical rates. Around 88–90% of this group had "
    "been vaccinated at ages 12–13. The authors describe this as an observational "
    "study, so it shows a link, not proof of cause."
)

CORAL_OLD_SENTENCE = (
    "NOAA reported in June 2026 that the fourth global coral bleaching event "
    "(early 2023 to mid-2025) subjected 84% of the world's coral reef area across "
    "at least 83 countries and territories to bleaching-level heat stress."
)
CORAL_V1_SENTENCE = (
    "NOAA reported in June 2026 that the fourth global coral bleaching event "
    "(early 2023 to mid-2025) exposed 84% of the world's coral reef area across "
    "at least 83 countries and territories to bleaching-level heat stress. That "
    "84% figure measures exposure to heat stress, not coral death."
)
CORAL_NEW_SENTENCE = (
    "The US National Oceanic and Atmospheric Administration (NOAA) reported in "
    "June 2026 that the fourth global coral bleaching event (early 2023 to "
    "mid-2025) exposed 84% of the world's coral reef area to bleaching-level heat "
    "stress. Mass bleaching was documented in at least 83 countries and "
    "territories. That 84% figure measures exposure to heat stress, not coral death."
)
# Kept for tests that restore the live pre-fix clause.
CORAL_OLD_CLAUSE = (
    "subjected 84% of the world's coral reef area across at least 83 countries and "
    "territories to bleaching-level heat stress."
)
CORAL_NEW_CLAUSE = (
    "exposed 84% of the world's coral reef area to bleaching-level heat stress. "
    "Mass bleaching was documented in at least 83 countries and territories. That "
    "84% figure measures exposure to heat stress, not coral death."
)
CORAL_OLD_NOTE_TITLE = (
    "Fourth global coral bleaching event impacted 84% of the world's reef area"
)
CORAL_V1_NOTE_TITLE = (
    "Fourth global coral bleaching event exposed 84% of the world's reef area to "
    "bleaching-level heat stress"
)
CORAL_NEW_NOTE_TITLE = CORAL_V1_NOTE_TITLE
CORAL_OLD_NOTE_CONTENT = (
    "In a June 2, 2026 update, NOAA confirmed that the fourth global coral bleaching "
    "event likely ended in mid-2025 after subjecting 84% of global coral reef area "
    "across the Pacific, Atlantic, and Indian Oceans to bleaching-level heat stress, "
    "with mass bleaching documented in at least 83 countries and territories."
)
CORAL_V1_NOTE_CONTENT = (
    "In a June 2, 2026 update, NOAA confirmed that the fourth global coral bleaching "
    "event likely ended in mid-2025 after 84% of global coral reef area across the "
    "Pacific, Atlantic, and Indian Oceans faced bleaching-level heat stress, with "
    "mass bleaching documented in at least 83 countries and territories. The 84% "
    "figure measures exposure to heat stress, not coral death."
)
CORAL_NEW_NOTE_CONTENT = (
    "In a June 2, 2026 update, the US National Oceanic and Atmospheric Administration "
    "(NOAA) confirmed that the fourth global coral bleaching event likely ended in "
    "mid-2025 after 84% of global coral reef area across the Pacific, Atlantic, and "
    "Indian Oceans faced bleaching-level heat stress. Mass bleaching was documented "
    "in at least 83 countries and territories. The 84% figure measures exposure to "
    "heat stress, not coral death."
)

ELECTRICITY_OLD_EXISTING = (
    "The World Bank Group and African Development Bank Group lead Mission 300, which "
    "aims to connect 300 million people in Africa to electricity by 2030 through both "
    "on-grid and off-grid connections."
)
ELECTRICITY_V1_EXISTING = (
    "Mission 300, led by the World Bank Group and African Development Bank Group, "
    "connected more than 50 million people in Africa to electricity by June 2026. "
    "That figure is progress for this initiative toward its goal of connecting 300 "
    "million people by 2030, through both on-grid and off-grid connections. It is "
    "not a measure of global electricity access."
)
ELECTRICITY_NEW_EXISTING = (
    "Mission 300, led by the World Bank Group and African Development Bank Group, "
    "connected more than 50 million people in Africa to electricity by June 2026, "
    "through both on-grid and off-grid connections. That figure is progress for this "
    "initiative toward its goal of connecting 300 million people by 2030. It is not "
    "a measure of global electricity access."
)
ELECTRICITY_NOTE_TITLE = (
    "Mission 300 connects over 50 million people to electricity across 40 countries"
)
ELECTRICITY_OLD_NOTE_CONTENT = (
    "On June 16, 2026, the World Bank Group and the African Development Bank Group "
    "announced that Mission 300 had connected over 50 million people to electricity "
    "across 40 countries. The initiative combines government reforms with grants, "
    "guarantees, and concessional loans. In Ethiopia, 4.6 million people were "
    "connected, supported by reforms that made grid connections more affordable."
)
ELECTRICITY_V1_NOTE_CONTENT = (
    "On June 16, 2026, the World Bank Group and the African Development Bank Group "
    "announced that Mission 300 had connected over 50 million people to electricity "
    "across 40 countries in Africa. That figure is progress for this initiative "
    "toward its goal of connecting 300 million people by 2030. It is not a measure "
    "of global electricity access. The initiative combines government reforms with "
    "grants, guarantees, and concessional loans. In Ethiopia, 4.6 million people "
    "were connected, supported by reforms that made grid connections more affordable."
)
ELECTRICITY_NEW_NOTE_CONTENT = (
    "On June 16, 2026, the World Bank Group and the African Development Bank Group "
    "announced that Mission 300 had connected over 50 million people to electricity "
    "across 40 countries in Africa. That figure is progress for this initiative "
    "toward its goal of connecting 300 million people by 2030. It is not a measure "
    "of global electricity access. The initiative combines government reforms with "
    "grants, guarantees, and concessional loans, meaning loans offered on "
    "better-than-market terms. In Ethiopia, 4.6 million people were connected, "
    "supported by reforms that made grid connections more affordable."
)


def _tables(conn) -> set[str]:
    from .db import _tables as db_tables

    return db_tables(conn)


def _meta(conn, key):
    from .db import _meta as db_meta

    return db_meta(conn, key)


def _set_meta(conn, key, value):
    from .db import _set_meta as db_set_meta

    db_set_meta(conn, key, value)


def _utcnow() -> str:
    from .db import utcnow

    return utcnow()


def _problem_row(conn, slug: str):
    return conn.execute(
        "SELECT id, description, updated_at FROM problems WHERE slug = ?",
        (slug,),
    ).fetchone()


def _touch_problem(conn, problem_id, now: str) -> None:
    conn.execute(
        "UPDATE problems SET updated_at = ? WHERE id = ?",
        (now, problem_id),
    )


def _replace_in_description(conn, slug: str, old: str, new: str, now: str) -> int:
    row = _problem_row(conn, slug)
    if row is None:
        return 0
    description = row["description"] or ""
    if old not in description or new in description:
        return 0
    # A later opening can still contain the original trailing sentence.
    # Replace that original sentence only when it is still the page lead.
    if old == CERVICAL_OLD_OPENING and not description.startswith(CERVICAL_OLD_OPENING):
        return 0
    conn.execute(
        "UPDATE problems SET description = ?, updated_at = ? WHERE id = ?",
        (description.replace(old, new, 1), now, row["id"]),
    )
    return 1


def _replace_any_in_description(conn, slug: str, olds: tuple[str, ...], new: str, now: str) -> int:
    updated = 0
    for old in olds:
        updated += _replace_in_description(conn, slug, old, new, now)
        if updated:
            break
    return updated


def _note_by_title(conn, problem_id, title: str):
    return conn.execute(
        "SELECT id, title, content, source_url, author, note_type FROM research_notes "
        "WHERE problem_id = ? AND title = ?",
        (problem_id, title),
    ).fetchone()


def _update_note(conn, note_id, *, title, content, source_url, author, note_type, now) -> None:
    conn.execute(
        "UPDATE research_notes SET title = ?, content = ?, source_url = ?, author = ?, "
        "note_type = ?, updated_at = ? WHERE id = ?",
        (title, content, source_url, author, note_type, now, note_id),
    )


def _repoint_corrections(conn, old_note_id, new_note_id, new_title: str) -> None:
    """Keep corrections attached when an exact original note is deleted."""
    if "note_correction_submissions" not in _tables(conn):
        return
    conn.execute(
        "UPDATE note_correction_submissions SET note_id = ?, note_title = ? WHERE note_id = ?",
        (new_note_id, new_title, old_note_id),
    )


def _delete_note(conn, note_id, *, replacement_id=None, replacement_title: str | None = None) -> bool:
    """Delete a note after repointing its corrections. Return False if unsafe."""
    if replacement_id is None:
        pending = None
        if "note_correction_submissions" in _tables(conn):
            pending = conn.execute(
                "SELECT id FROM note_correction_submissions WHERE note_id = ?",
                (note_id,),
            ).fetchone()
        if pending is not None:
            return False
    else:
        _repoint_corrections(conn, note_id, replacement_id, replacement_title or "")
    conn.execute("DELETE FROM research_notes WHERE id = ?", (note_id,))
    return True


def _care_original_content_matches(title: str, content: str) -> bool:
    """True when title and text are the original seed, or the cleared duplicate body."""
    body = content or ""
    for original in CARE_OLD_NOTES:
        if title != original["title"]:
            continue
        # Seeded body duplicated the title; content review later stored "".
        if body in ("", original["content"]):
            return True
    return False


def _care_old_notes(conn, problem_id):
    """Return care-robot notes whose title and text are the original seeded values.

    A note matches only when its title equals one of the two original titles and
    its text equals that note's original seeded body. Content review cleared
    those duplicate bodies to "", so an exact original title with empty text is
    treated as the same original note. Any edited text, or a curator-added note
    with a different title, is left out.
    """
    rows = conn.execute(
        "SELECT id, title, content, source_url FROM research_notes WHERE problem_id = ? "
        "ORDER BY id",
        (problem_id,),
    ).fetchall()
    matched = []
    for row in rows:
        if _care_original_content_matches(row["title"] or "", row["content"] or ""):
            matched.append(row)
    return matched


def _fix_road(conn, now: str) -> int:
    updated = 0
    updated += _replace_any_in_description(
        conn, ROAD_SLUG, (ROAD_V1_OPENING, ROAD_OLD_OPENING), ROAD_NEW_OPENING, now
    )
    updated += _replace_any_in_description(
        conn, ROAD_SLUG, (ROAD_V1_EXISTING, ROAD_OLD_EXISTING), ROAD_NEW_EXISTING, now
    )
    row = _problem_row(conn, ROAD_SLUG)
    if row is None:
        return updated
    note = _note_by_title(conn, row["id"], ROAD_OLD_NOTE_TITLE)
    if note is None or (note["content"] or "") != ROAD_OLD_NOTE_CONTENT:
        return updated
    replacement = _note_by_title(conn, row["id"], ROAD_2026_NOTE_TITLE)
    replacement_id = replacement["id"] if replacement is not None else None
    if _delete_note(
        conn,
        note["id"],
        replacement_id=replacement_id,
        replacement_title=ROAD_2026_NOTE_TITLE if replacement is not None else None,
    ):
        _touch_problem(conn, row["id"], now)
        updated += 1
    return updated


def _fix_care(conn, now: str) -> int:
    row = _problem_row(conn, CARE_SLUG)
    if row is None:
        return 0
    problem_id = row["id"]
    existing_new = _note_by_title(conn, problem_id, CARE_NEW_NOTE["title"])
    old_notes = _care_old_notes(conn, problem_id)
    updated = 0
    if existing_new is None and old_notes:
        keeper = old_notes[0]
        _update_note(
            conn,
            keeper["id"],
            title=CARE_NEW_NOTE["title"],
            content=CARE_NEW_NOTE["content"],
            source_url=CARE_NEW_NOTE["source_url"],
            author=CARE_NEW_NOTE["author"],
            note_type=CARE_NEW_NOTE["note_type"],
            now=now,
        )
        updated += 1
        for extra in old_notes[1:]:
            if _delete_note(
                conn,
                extra["id"],
                replacement_id=keeper["id"],
                replacement_title=CARE_NEW_NOTE["title"],
            ):
                updated += 1
        _touch_problem(conn, problem_id, now)
    elif existing_new is not None and old_notes:
        for extra in old_notes:
            if _delete_note(
                conn,
                extra["id"],
                replacement_id=existing_new["id"],
                replacement_title=CARE_NEW_NOTE["title"],
            ):
                updated += 1
        if updated:
            _touch_problem(conn, problem_id, now)
    if existing_new is not None and (existing_new["content"] or "") == CARE_V1_NOTE_CONTENT:
        conn.execute(
            "UPDATE research_notes SET content = ?, updated_at = ? WHERE id = ?",
            (CARE_NEW_NOTE["content"], now, existing_new["id"]),
        )
        _touch_problem(conn, problem_id, now)
        updated += 1
    return updated


def _fix_cervical(conn, now: str) -> int:
    updated = 0
    updated += _replace_any_in_description(
        conn,
        CERVICAL_SLUG,
        (CERVICAL_V1_OPENING, CERVICAL_OLD_OPENING),
        CERVICAL_NEW_OPENING,
        now,
    )
    row = _problem_row(conn, CERVICAL_SLUG)
    if row is None:
        return updated
    note = _note_by_title(conn, row["id"], CERVICAL_NOTE_TITLE)
    if note is None:
        return updated
    content = note["content"] or ""
    source = note["source_url"] or ""
    if content != CERVICAL_OLD_NOTE_CONTENT:
        return updated
    new_source = LANCET_CERVICAL_DOI_URL if source == LANCET_CERVICAL_EUROPEPMC_URL else source
    if source == LANCET_CERVICAL_DOI_URL or source == LANCET_CERVICAL_EUROPEPMC_URL or not source:
        conn.execute(
            "UPDATE research_notes SET content = ?, source_url = ?, updated_at = ? WHERE id = ?",
            (CERVICAL_NEW_NOTE_CONTENT, new_source or LANCET_CERVICAL_DOI_URL, now, note["id"]),
        )
        _touch_problem(conn, row["id"], now)
        updated += 1
    return updated


def _fix_coral(conn, now: str) -> int:
    updated = 0
    updated += _replace_any_in_description(
        conn,
        CORAL_SLUG,
        (CORAL_V1_SENTENCE, CORAL_OLD_SENTENCE),
        CORAL_NEW_SENTENCE,
        now,
    )
    row = _problem_row(conn, CORAL_SLUG)
    if row is None:
        return updated
    note = _note_by_title(conn, row["id"], CORAL_OLD_NOTE_TITLE)
    if note is not None and (note["content"] or "") == CORAL_OLD_NOTE_CONTENT:
        _update_note(
            conn,
            note["id"],
            title=CORAL_NEW_NOTE_TITLE,
            content=CORAL_NEW_NOTE_CONTENT,
            source_url=note["source_url"] or NOAA_CORAL_URL,
            author=note["author"],
            note_type=note["note_type"],
            now=now,
        )
        _touch_problem(conn, row["id"], now)
        updated += 1
        return updated
    note = _note_by_title(conn, row["id"], CORAL_V1_NOTE_TITLE)
    if note is not None and (note["content"] or "") == CORAL_V1_NOTE_CONTENT:
        conn.execute(
            "UPDATE research_notes SET content = ?, updated_at = ? WHERE id = ?",
            (CORAL_NEW_NOTE_CONTENT, now, note["id"]),
        )
        _touch_problem(conn, row["id"], now)
        updated += 1
    return updated


def _fix_electricity(conn, now: str) -> int:
    updated = 0
    updated += _replace_any_in_description(
        conn,
        ELECTRICITY_SLUG,
        (ELECTRICITY_V1_EXISTING, ELECTRICITY_OLD_EXISTING),
        ELECTRICITY_NEW_EXISTING,
        now,
    )
    row = _problem_row(conn, ELECTRICITY_SLUG)
    if row is None:
        return updated
    note = _note_by_title(conn, row["id"], ELECTRICITY_NOTE_TITLE)
    if note is None:
        return updated
    content = note["content"] or ""
    if content in (ELECTRICITY_OLD_NOTE_CONTENT, ELECTRICITY_V1_NOTE_CONTENT):
        conn.execute(
            "UPDATE research_notes SET content = ?, updated_at = ? WHERE id = ?",
            (ELECTRICITY_NEW_NOTE_CONTENT, now, note["id"]),
        )
        _touch_problem(conn, row["id"], now)
        updated += 1
    return updated


def apply_copy_findings(conn) -> list[str]:
    """Rewrite five problem pages in place, once.

    Returns immediately when ``copy_shareable_findings_v1`` is already set.
    A missing target problem is skipped; the others still update. The marker
    is written after that pass so later startups do not re-run the migration.
    """
    tables = _tables(conn)
    if "problems" not in tables or "research_notes" not in tables:
        return []
    if "schema_meta" in tables and _meta(conn, COPY_FINDINGS_KEY) is not None:
        return []

    now = _utcnow()
    updated = 0
    updated += _fix_road(conn, now)
    updated += _fix_care(conn, now)
    updated += _fix_cervical(conn, now)
    updated += _fix_coral(conn, now)
    updated += _fix_electricity(conn, now)
    if "schema_meta" in tables:
        _set_meta(conn, COPY_FINDINGS_KEY, "done")
    if not updated:
        return []
    return [f"updated sourced copy on {updated} catalog rows"]
