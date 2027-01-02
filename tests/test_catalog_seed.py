"""Expanded 50-problem catalog seeding: fresh DBs, existing DBs, idempotency."""
import sqlite3
from html import escape

from app import create_app
from app.catalog_50 import CATALOG_PROBLEMS
from app.config import TestConfig
from app.db import NOTE_TYPES, PRIORITIES, STAGES, STATUSES, init_db
from app.content_review import MERGED_FRAGMENT_NOTES
from app.seed_catalog_updates import BIOSECURITY_EXPANSION_5
from app.seed_data import SAMPLE_PROBLEMS
from app.seed_researcher_notes import (
    RESEARCHER_EXISTING_WORK_NOTES,
    RESEARCHER_NOTES_SEED_KEY,
)
from conftest import query, strip_accepted_catalog_seed

CATALOG_NOTES = sum(len(p["research_notes"]) for p in CATALOG_PROBLEMS)
BIO_NOTES = sum(len(p["research_notes"]) for p in BIOSECURITY_EXPANSION_5)
SEEDED_NOTES = (
    14 + CATALOG_NOTES + BIO_NOTES - MERGED_FRAGMENT_NOTES
    + len(RESEARCHER_EXISTING_WORK_NOTES)
)
ORIGINAL_TITLES = {p["title"] for p in SAMPLE_PROBLEMS}


def _count(db_path, table):
    return query(db_path, f"SELECT COUNT(*) AS c FROM {table}")[0]["c"]


def _simulate_pre_expansion_db(db_path):
    """Turn a fully seeded DB back into the live state before this release:
    only the original 6 problems and their 14 notes, no catalog marker."""
    from plain_copy import rewind_plain_language

    rewind_plain_language(db_path)
    strip_accepted_catalog_seed(db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    keep = [r["id"] for r in conn.execute("SELECT id, title FROM problems") if r["title"] in ORIGINAL_TITLES]
    marks = ",".join("?" for _ in keep)
    conn.execute(f"DELETE FROM research_notes WHERE problem_id NOT IN ({marks})", keep)
    conn.execute(f"DELETE FROM problem_media WHERE problem_id NOT IN ({marks})", keep)
    conn.execute(f"DELETE FROM problems WHERE id NOT IN ({marks})", keep)
    for note in RESEARCHER_EXISTING_WORK_NOTES:
        conn.execute("DELETE FROM research_notes WHERE title = ?", (note["title"],))
    conn.execute(
        "DELETE FROM schema_meta WHERE key IN (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            "seed_catalog_50_v1",
            "backfill_missing_problem_media_v1",
            "fix_catalog_link_audit_v1",
            "seed_biosecurity_expansion_v1",
            "seed_accepted_catalog_drafts_v1",
            "seed_accepted_catalog_drafts_v2",
            "seed_accepted_catalog_batch_007",
            "seed_accepted_catalog_batch_007_r3",
            "seed_accepted_catalog_batch_007_copy_20261231",
            "seed_accepted_catalog_obesity_glp1_v1",
            "seed_accepted_catalog_obesity_glp1_v2",
            "seed_accepted_catalog_cancer_vaccines_v1",
            RESEARCHER_NOTES_SEED_KEY,
        ),
    )
    conn.commit()
    conn.close()
    assert _count(db_path, "problems") == 6
    assert _count(db_path, "research_notes") == 14


def test_catalog_source_is_valid():
    assert len(CATALOG_PROBLEMS) == 50
    slugs = [p["slug"] for p in CATALOG_PROBLEMS]
    assert len(set(slugs)) == len(slugs)
    import re
    for p in CATALOG_PROBLEMS:
        assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", p["slug"]), p["slug"]
        assert p["stage"] in STAGES, p["stage"]
        assert p["status"] in STATUSES, p["status"]
        assert p["priority"] in PRIORITIES, p["priority"]
        assert isinstance(p["progress"], int) and 0 <= p["progress"] <= 100
        assert p["domain"] == p["domain"].strip() and p["domain"][:1].isupper()
        assert p["title"] not in ORIGINAL_TITLES
        for n in p["research_notes"]:
            assert n["note_type"] in NOTE_TYPES
            assert n["title"].strip()


def test_fresh_db_seeds_full_catalog(db_path):
    client = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True).test_client()
    rows = query(db_path, "SELECT slug, title, domain, status, priority, stage, progress FROM problems")
    from app.seed_accepted_catalog import NEW_PROBLEMS
    from app.seed_accepted_catalog_v2 import NEW_PROBLEMS as NEW_PROBLEMS_V2
    from app.seed_accepted_catalog_batch_007 import NEW_PROBLEMS as NEW_PROBLEMS_B7
    from app.seed_accepted_catalog_obesity_glp1 import NEW_PROBLEMS as NEW_PROBLEMS_OG
    from app.seed_accepted_catalog_cancer_vaccines import NEW_PROBLEMS as NEW_PROBLEMS_CV
    assert len(rows) == (
        6 + len(CATALOG_PROBLEMS) + len(BIOSECURITY_EXPANSION_5)
        + len(NEW_PROBLEMS) + len(NEW_PROBLEMS_V2) + len(NEW_PROBLEMS_B7)
        + len(NEW_PROBLEMS_OG) + len(NEW_PROBLEMS_CV)
    )
    assert ORIGINAL_TITLES <= {r["title"] for r in rows}
    assert {p["slug"] for p in CATALOG_PROBLEMS} <= {r["slug"] for r in rows}
    assert len({r["slug"] for r in rows}) == len(rows)
    for r in rows:
        assert r["stage"] in STAGES
        assert r["status"] in STATUSES
        assert r["priority"] in PRIORITIES
        assert 0 <= r["progress"] <= 100
    by_slug = {r["slug"]: r for r in rows}
    for p in CATALOG_PROBLEMS:
        r = by_slug[p["slug"]]
        assert (r["stage"], r["progress"], r["domain"]) == (p["stage"], p["progress"], p["domain"])
    from app.seed_accepted_catalog import (
        EXISTING_BOTTLENECK_NOTES,
        EXISTING_PROBLEM_UPDATES,
        NEW_PROBLEMS,
    )
    from app.seed_accepted_catalog_v2 import (
        EXISTING_BOTTLENECK_NOTES as V2_BOTTLENECK_NOTES,
        EXISTING_PROBLEM_UPDATES as V2_PROBLEM_UPDATES,
        NEW_PROBLEMS as NEW_PROBLEMS_V2,
    )
    from app.seed_accepted_catalog_batch_007 import NEW_PROBLEMS as NEW_PROBLEMS_B7
    from app.seed_accepted_catalog_obesity_glp1 import NEW_PROBLEMS as NEW_PROBLEMS_OG
    from app.seed_accepted_catalog_cancer_vaccines import NEW_PROBLEMS as NEW_PROBLEMS_CV
    extra_notes = (
        sum(len(p["research_notes"]) for p in NEW_PROBLEMS)
        + len(EXISTING_BOTTLENECK_NOTES)
        + len(EXISTING_PROBLEM_UPDATES)
        + sum(len(p["research_notes"]) for p in NEW_PROBLEMS_V2)
        + len(V2_BOTTLENECK_NOTES)
        + len(V2_PROBLEM_UPDATES)
        + sum(len(p["research_notes"]) for p in NEW_PROBLEMS_B7)
        + sum(len(p["research_notes"]) for p in NEW_PROBLEMS_OG)
        + sum(len(p["research_notes"]) for p in NEW_PROBLEMS_CV)
    )
    from app.page_improvements import MALARIA_GENE_DRIVE_NOTE_COUNT, NEW_NOTE_COUNT

    assert (
        _count(db_path, "research_notes")
        == SEEDED_NOTES + extra_notes + NEW_NOTE_COUNT + MALARIA_GENE_DRIVE_NOTE_COUNT
    )
    # every problem has at least one research note
    orphans = query(db_path, "SELECT p.id FROM problems p WHERE NOT EXISTS "
                             "(SELECT 1 FROM research_notes n WHERE n.problem_id = p.id)")
    assert orphans == []
    home = client.get("/")
    assert home.status_code == 200
    assert b"Antimicrobial resistance" in home.data
    cancer = client.get("/?q=Finding+many+cancers+early")
    assert b"Finding many cancers early with a single blood test" in cancer.data
    for domain in sorted({p["domain"] for p in CATALOG_PROBLEMS} | {"Biosecurity"}):
        assert f">{escape(domain)}<".encode() in home.data
    detail = client.get("/problems/finding-many-cancers-early-with-a-single-blood-test")
    assert detail.status_code == 200


def test_existing_db_with_original_six_gains_catalog(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    _simulate_pre_expansion_db(db_path)
    before = [tuple(r) for r in query(db_path, "SELECT id, slug, title, stage, progress FROM problems ORDER BY id")]
    before_notes = [tuple(r) for r in query(db_path, "SELECT * FROM research_notes ORDER BY id")]

    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)

    after = [tuple(r) for r in query(db_path, "SELECT id, slug, title, stage, progress FROM problems ORDER BY id")]
    assert after[:6] == before
    assert len(after) == 99
    titles = [r[2] for r in after]
    assert len(titles) == len(set(titles))
    notes = [tuple(r) for r in query(db_path, "SELECT * FROM research_notes ORDER BY id")]
    from plain_copy import shown_note_author, shown_note_content, shown_note_title

    slug_by_id = {
        row["id"]: row["slug"]
        for row in query(db_path, "SELECT id, slug FROM problems")
    }
    rewritten_before = []
    for row in before_notes:
        slug = slug_by_id[row[1]]
        rewritten_before.append(
            (
                row[0],
                row[1],
                shown_note_title(slug, row[2]),
                row[3],
                shown_note_content(slug, row[2], row[4]),
                row[5],
                shown_note_author(slug, row[2], row[6]),
                *row[7:],
            )
        )
    assert [row[:8] for row in notes[:14]] == [row[:8] for row in rewritten_before]
    for before, after in zip(rewritten_before, notes[:14]):
        assert after[8] >= before[8]
    from app.seed_accepted_catalog import (
        EXISTING_BOTTLENECK_NOTES,
        EXISTING_PROBLEM_UPDATES,
        NEW_PROBLEMS,
    )
    from app.seed_accepted_catalog_v2 import (
        EXISTING_BOTTLENECK_NOTES as V2_BOTTLENECK_NOTES,
        EXISTING_PROBLEM_UPDATES as V2_PROBLEM_UPDATES,
        NEW_PROBLEMS as NEW_PROBLEMS_V2,
    )
    from app.seed_accepted_catalog_batch_007 import NEW_PROBLEMS as NEW_PROBLEMS_B7
    from app.seed_accepted_catalog_obesity_glp1 import NEW_PROBLEMS as NEW_PROBLEMS_OG
    from app.seed_accepted_catalog_cancer_vaccines import NEW_PROBLEMS as NEW_PROBLEMS_CV
    extra_notes = (
        sum(len(p["research_notes"]) for p in NEW_PROBLEMS)
        + len(EXISTING_BOTTLENECK_NOTES)
        + len(EXISTING_PROBLEM_UPDATES)
        + sum(len(p["research_notes"]) for p in NEW_PROBLEMS_V2)
        + len(V2_BOTTLENECK_NOTES)
        + len(V2_PROBLEM_UPDATES)
        + sum(len(p["research_notes"]) for p in NEW_PROBLEMS_B7)
        + sum(len(p["research_notes"]) for p in NEW_PROBLEMS_OG)
        + sum(len(p["research_notes"]) for p in NEW_PROBLEMS_CV)
    )
    from app.page_improvements import MALARIA_GENE_DRIVE_NOTE_COUNT, NEW_NOTE_COUNT

    assert (
        len(notes)
        == SEEDED_NOTES + extra_notes + NEW_NOTE_COUNT + MALARIA_GENE_DRIVE_NOTE_COUNT
    )


def test_reseeding_is_a_noop(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    problems = _count(db_path, "problems")
    notes = _count(db_path, "research_notes")
    with app.app_context():
        for _ in range(3):
            assert init_db() == "no changes"
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    assert _count(db_path, "problems") == problems == 99
    from app.seed_accepted_catalog import (
        EXISTING_BOTTLENECK_NOTES,
        EXISTING_PROBLEM_UPDATES,
        NEW_PROBLEMS,
    )
    from app.seed_accepted_catalog_v2 import (
        EXISTING_BOTTLENECK_NOTES as V2_BOTTLENECK_NOTES,
        EXISTING_PROBLEM_UPDATES as V2_PROBLEM_UPDATES,
        NEW_PROBLEMS as NEW_PROBLEMS_V2,
    )
    from app.seed_accepted_catalog_batch_007 import NEW_PROBLEMS as NEW_PROBLEMS_B7
    from app.seed_accepted_catalog_obesity_glp1 import NEW_PROBLEMS as NEW_PROBLEMS_OG
    from app.seed_accepted_catalog_cancer_vaccines import NEW_PROBLEMS as NEW_PROBLEMS_CV
    extra_notes = (
        sum(len(p["research_notes"]) for p in NEW_PROBLEMS)
        + len(EXISTING_BOTTLENECK_NOTES)
        + len(EXISTING_PROBLEM_UPDATES)
        + sum(len(p["research_notes"]) for p in NEW_PROBLEMS_V2)
        + len(V2_BOTTLENECK_NOTES)
        + len(V2_PROBLEM_UPDATES)
        + sum(len(p["research_notes"]) for p in NEW_PROBLEMS_B7)
        + sum(len(p["research_notes"]) for p in NEW_PROBLEMS_OG)
        + sum(len(p["research_notes"]) for p in NEW_PROBLEMS_CV)
    )
    from app.page_improvements import MALARIA_GENE_DRIVE_NOTE_COUNT, NEW_NOTE_COUNT

    assert (
        _count(db_path, "research_notes")
        == notes
        == SEEDED_NOTES + extra_notes + NEW_NOTE_COUNT + MALARIA_GENE_DRIVE_NOTE_COUNT
    )
    dupes = query(db_path, "SELECT slug FROM problems GROUP BY slug HAVING COUNT(*) > 1")
    assert dupes == []


def test_deleted_catalog_problem_is_not_reseeded(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    conn = sqlite3.connect(db_path)
    conn.execute("DELETE FROM problems WHERE slug = ?", (CATALOG_PROBLEMS[0]["slug"],))
    conn.commit()
    conn.close()
    with app.app_context():
        assert init_db() == "no changes"
    assert _count(db_path, "problems") == 98


def test_catalog_not_seeded_when_sample_seeding_disabled(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=False)
    assert _count(db_path, "problems") == 0
