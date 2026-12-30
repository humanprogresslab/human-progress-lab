"""Dated, sourced copy fixes for five existing problem pages.

Fresh databases seed the updated catalog text. Existing production databases
still hold the previous wording, so this module rewrites matching rows on
startup. Updates match the current stored text so curator edits are left
alone. Compatible with SQLite and PostgreSQL. Safe to run more than once.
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
ROAD_NEW_OPENING = (
    "WHO reported 1.16 million deaths in 2025 (WHO, Jul 2026). The global road death "
    "rate fell 21% from 2011 to 2025. Road crashes remain the leading cause of death "
    "for children and young adults aged 5–29"
)
ROAD_OLD_EXISTING = (
    "WHO Global Status Report on Road Safety (2023) & SaveLIVES technical package"
)
ROAD_NEW_EXISTING = (
    "WHO road-safety reporting, including 1.16 million deaths in 2025 (WHO, Jul 2026) "
    "and a 21% fall in the global road death rate from 2011 to 2025, plus the "
    "SaveLIVES technical package"
)
ROAD_OLD_NOTE_TITLE = (
    "WHO Global Status Report on Road Safety documents 1.19M annual deaths and slow progress"
)
ROAD_OLD_NOTE_CONTENT = (
    "WHO's Global Status Report on Road Safety 2023 found that annual global road "
    "fatalities declined 5% between 2010 and 2021 to 1.19 million deaths per year, "
    "leaving the world far behind the UN target to halve road deaths by 2030."
)

CARE_OLD_TITLES = (
    "Care robots in Japanese nursing homes",
    "Stanford-led study (2026) found robot adoption raised care worker employment "
    "by 28% and eased retention problems",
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
        "among non-regular employees."
    ),
    "source_url": CARE_ROBOT_DOI_URL,
    "author": "Eggleston, Iizuka, Lee, and Xi (Health Affairs Review)",
}

CERVICAL_OLD_OPENING = (
    "There were around 604,000 new cases of cervical cancer and around 280,000 deaths "
    "from the disease in 2024."
)
CERVICAL_NEW_OPENING = (
    "England recorded 0 deaths among women aged 20–24 from 2020 to 2024 "
    "(Lancet 2026, observational). That compares with 23.1 deaths expected from "
    "historical rates. WHO reported in November 2026 that three in five women aged "
    "30–49 have never been screened for cervical cancer. There were around 604,000 "
    "new cases of cervical cancer and around 280,000 deaths from the disease in 2024."
)
CERVICAL_NOTE_TITLE = (
    "HPV vaccination in England was followed by a sharp fall in cervical cancer "
    "deaths among young women"
)

CORAL_OLD_CLAUSE = (
    "subjected 84% of the world's coral reef area across at least 83 countries and "
    "territories to bleaching-level heat stress."
)
CORAL_NEW_CLAUSE = (
    "exposed 84% of the world's coral reef area across at least 83 countries and "
    "territories to bleaching-level heat stress. That 84% figure measures exposure "
    "to heat stress, not coral death."
)
CORAL_OLD_NOTE_TITLE = (
    "Fourth global coral bleaching event impacted 84% of the world's reef area"
)
CORAL_NEW_NOTE_TITLE = (
    "Fourth global coral bleaching event exposed 84% of the world's reef area to "
    "bleaching-level heat stress"
)
CORAL_OLD_NOTE_CONTENT = (
    "In a June 2, 2026 update, NOAA confirmed that the fourth global coral bleaching "
    "event likely ended in mid-2025 after subjecting 84% of global coral reef area "
    "across the Pacific, Atlantic, and Indian Oceans to bleaching-level heat stress, "
    "with mass bleaching documented in at least 83 countries and territories."
)
CORAL_NEW_NOTE_CONTENT = (
    "In a June 2, 2026 update, NOAA confirmed that the fourth global coral bleaching "
    "event likely ended in mid-2025 after 84% of global coral reef area across the "
    "Pacific, Atlantic, and Indian Oceans faced bleaching-level heat stress, with "
    "mass bleaching documented in at least 83 countries and territories. The 84% "
    "figure measures exposure to heat stress, not coral death."
)

ELECTRICITY_OLD_EXISTING = (
    "The World Bank Group and African Development Bank Group lead Mission 300, which "
    "aims to connect 300 million people in Africa to electricity by 2030 through both "
    "on-grid and off-grid connections."
)
ELECTRICITY_NEW_EXISTING = (
    "Mission 300, led by the World Bank Group and African Development Bank Group, "
    "connected more than 50 million people in Africa to electricity by June 2026. "
    "That figure is progress for this initiative toward its goal of connecting 300 "
    "million people by 2030, through both on-grid and off-grid connections. It is "
    "not a measure of global electricity access."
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
ELECTRICITY_NEW_NOTE_CONTENT = (
    "On June 16, 2026, the World Bank Group and the African Development Bank Group "
    "announced that Mission 300 had connected over 50 million people to electricity "
    "across 40 countries in Africa. That figure is progress for this initiative "
    "toward its goal of connecting 300 million people by 2030. It is not a measure "
    "of global electricity access. The initiative combines government reforms with "
    "grants, guarantees, and concessional loans. In Ethiopia, 4.6 million people "
    "were connected, supported by reforms that made grid connections more affordable."
)


def _tables(conn) -> set[str]:
    from .db import _tables as db_tables

    return db_tables(conn)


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
    conn.execute(
        "UPDATE problems SET description = ?, updated_at = ? WHERE id = ?",
        (description.replace(old, new, 1), now, row["id"]),
    )
    return 1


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


def _delete_note(conn, note_id) -> None:
    conn.execute("DELETE FROM research_notes WHERE id = ?", (note_id,))


def _fix_road(conn, now: str) -> int:
    updated = 0
    updated += _replace_in_description(conn, ROAD_SLUG, ROAD_OLD_OPENING, ROAD_NEW_OPENING, now)
    updated += _replace_in_description(conn, ROAD_SLUG, ROAD_OLD_EXISTING, ROAD_NEW_EXISTING, now)
    row = _problem_row(conn, ROAD_SLUG)
    if row is None:
        return updated
    note = _note_by_title(conn, row["id"], ROAD_OLD_NOTE_TITLE)
    if note is not None and (note["content"] or "") in ("", ROAD_OLD_NOTE_CONTENT):
        _delete_note(conn, note["id"])
        _touch_problem(conn, row["id"], now)
        updated += 1
    return updated


def _care_old_notes(conn, problem_id):
    rows = conn.execute(
        "SELECT id, title, content, source_url FROM research_notes WHERE problem_id = ? "
        "ORDER BY id",
        (problem_id,),
    ).fetchall()
    matched = []
    for row in rows:
        title = row["title"] or ""
        source = row["source_url"] or ""
        if title in CARE_OLD_TITLES or (
            source == STANFORD_CARE_URL and title != CARE_NEW_NOTE["title"]
        ):
            matched.append(row)
    return matched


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
            _delete_note(conn, extra["id"])
            updated += 1
        _touch_problem(conn, problem_id, now)
    elif old_notes:
        for extra in old_notes:
            _delete_note(conn, extra["id"])
            updated += 1
        _touch_problem(conn, problem_id, now)
    return updated


def _fix_cervical(conn, now: str) -> int:
    updated = 0
    updated += _replace_in_description(
        conn, CERVICAL_SLUG, CERVICAL_OLD_OPENING, CERVICAL_NEW_OPENING, now
    )
    row = _problem_row(conn, CERVICAL_SLUG)
    if row is None:
        return updated
    note = _note_by_title(conn, row["id"], CERVICAL_NOTE_TITLE)
    if note is not None and (note["source_url"] or "") == LANCET_CERVICAL_EUROPEPMC_URL:
        conn.execute(
            "UPDATE research_notes SET source_url = ?, updated_at = ? WHERE id = ?",
            (LANCET_CERVICAL_DOI_URL, now, note["id"]),
        )
        _touch_problem(conn, row["id"], now)
        updated += 1
    return updated


def _fix_coral(conn, now: str) -> int:
    updated = 0
    updated += _replace_in_description(conn, CORAL_SLUG, CORAL_OLD_CLAUSE, CORAL_NEW_CLAUSE, now)
    row = _problem_row(conn, CORAL_SLUG)
    if row is None:
        return updated
    note = _note_by_title(conn, row["id"], CORAL_OLD_NOTE_TITLE)
    if note is None:
        note = _note_by_title(conn, row["id"], CORAL_NEW_NOTE_TITLE)
        if note is not None and (note["content"] or "") == CORAL_OLD_NOTE_CONTENT:
            conn.execute(
                "UPDATE research_notes SET content = ?, updated_at = ? WHERE id = ?",
                (CORAL_NEW_NOTE_CONTENT, now, note["id"]),
            )
            _touch_problem(conn, row["id"], now)
            updated += 1
        return updated
    content = note["content"] or ""
    if content in ("", CORAL_OLD_NOTE_CONTENT) or "impacted 84%" in (note["title"] or ""):
        _update_note(
            conn,
            note["id"],
            title=CORAL_NEW_NOTE_TITLE,
            content=CORAL_NEW_NOTE_CONTENT if content in ("", CORAL_OLD_NOTE_CONTENT) else content,
            source_url=note["source_url"] or NOAA_CORAL_URL,
            author=note["author"],
            note_type=note["note_type"],
            now=now,
        )
        _touch_problem(conn, row["id"], now)
        updated += 1
    return updated


def _fix_electricity(conn, now: str) -> int:
    updated = 0
    updated += _replace_in_description(
        conn, ELECTRICITY_SLUG, ELECTRICITY_OLD_EXISTING, ELECTRICITY_NEW_EXISTING, now
    )
    row = _problem_row(conn, ELECTRICITY_SLUG)
    if row is None:
        return updated
    note = _note_by_title(conn, row["id"], ELECTRICITY_NOTE_TITLE)
    if note is not None and (note["content"] or "") == ELECTRICITY_OLD_NOTE_CONTENT:
        conn.execute(
            "UPDATE research_notes SET content = ?, updated_at = ? WHERE id = ?",
            (ELECTRICITY_NEW_NOTE_CONTENT, now, note["id"]),
        )
        _touch_problem(conn, row["id"], now)
        updated += 1
    return updated


def apply_copy_findings(conn) -> list[str]:
    """Rewrite five problem pages in place. Safe to run on every startup."""
    tables = _tables(conn)
    if "problems" not in tables or "research_notes" not in tables:
        return []

    found = {
        row[0]
        for row in conn.execute(
            "SELECT slug FROM problems WHERE slug IN (?, ?, ?, ?, ?)",
            TARGET_SLUGS,
        ).fetchall()
        if row[0]
    }
    if found != set(TARGET_SLUGS):
        return []

    now = _utcnow()
    updated = 0
    updated += _fix_road(conn, now)
    updated += _fix_care(conn, now)
    updated += _fix_cervical(conn, now)
    updated += _fix_coral(conn, now)
    updated += _fix_electricity(conn, now)
    _set_meta(conn, COPY_FINDINGS_KEY, "done")
    if not updated:
        return []
    return [f"updated sourced copy on {updated} catalog rows"]
