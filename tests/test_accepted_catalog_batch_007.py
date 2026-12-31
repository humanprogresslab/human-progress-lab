"""Owner-approved batch-007 catalog seed: pages, verbatim copy, note order, grants."""
from __future__ import annotations

import html as html_lib
import re
import sqlite3
from pathlib import Path

from app import create_app
from app.config import TestConfig
from app.db import init_db
from app.seed_accepted_catalog_batch_007 import (
    ACCEPTED_CATALOG_BATCH_007_COPY_KEY,
    ACCEPTED_CATALOG_BATCH_007_KEY,
    ACCEPTED_CATALOG_BATCH_007_R3_KEY,
    NEW_PROBLEMS,
    NEW_PROBLEM_SLUGS,
    R2_PREVIOUS,
    R3_PREVIOUS,
    catalog_description,
)
from conftest import query

BUNDLE_DESCRIPTIONS = {
    "screening-for-dementia-early-and-cheaply": (
        "In 2021, 57 million people were living with dementia worldwide, and over 60% of them lived in low- and middle-income countries. That same year, Alzheimer's Disease International estimated that 75% of people with dementia worldwide had not been diagnosed. Standard diagnosis can require expensive scans, while blood tests cleared in the US can help assess people who already have symptoms."
    ),
    "slowing-or-preventing-alzheimers-disease-and-widening-access-to-new-treatments": (
        "The World Health Organization says 57 million people had dementia worldwide in 2021; Alzheimer's disease, its most common form, may contribute to 60–70% of cases. In 18-month trials, the drugs lecanemab and donanemab slowed decline modestly in early Alzheimer's disease but can cause brain swelling or bleeding. The Lancet Commission says these drugs are expensive and need close monitoring, which many healthcare systems are not equipped to provide."
    ),
}
BUNDLE_NOTE_TITLES = {
    "screening-for-dementia-early-and-cheaply": [
        "Blood test found Alzheimer's-related changes more accurately than doctors in Sweden",
        "US regulator cleared two Alzheimer's blood tests for people 55 and older with symptoms",
        "Questionnaire and computer checks modestly raised dementia diagnoses in Indianapolis",
        "2020: US panel found insufficient evidence on screening older adults without symptoms",
        "Diagnosing dementia depends on costly scans, spinal fluid tests and scarce specialists.",
    ],
    "slowing-or-preventing-alzheimers-disease-and-widening-access-to-new-treatments": [
        "Lecanemab slowed early Alzheimer's decline modestly over 18 months in 1,795 people",
        "Donanemab slowed decline, with brain swelling or fluid in 24.0% of treated participants",
        "European Union first refused both drugs, then allowed them only for some patients",
        "Benefits of both drugs too small to justify their cost to England's health service",
        "Lancet Commission links 14 changeable risk factors to nearly half of dementia risk",
        "Computer analysis predicted Alzheimer's signs using previously collected brain scans",
        "New Alzheimer's drugs slow decline only slightly; cost, infusions and scans limit access.",
    ],
}
BUNDLE_OPEN_QUESTIONS = {
    "screening-for-dementia-early-and-cheaply": [
        "Do the benefits of checking older adults without symptoms for memory or thinking problems outweigh the harms?",
        "How does using blood tests for Alzheimer's disease affect the care patients receive?",
    ],
    "slowing-or-preventing-alzheimers-disease-and-widening-access-to-new-treatments": [
        "How well does lecanemab work, and how safe is it, when tested over longer periods in people with early Alzheimer's disease?",
        "What are the longer-term effects and safety of lecanemab and donanemab?",
    ],
}
OLD_OPEN_QUESTIONS = [
    "Why do most people with dementia still go undiagnosed, especially where scans and specialists are scarce?",
    "Which dementia screening or blood-test programs are missing from our map?",
    "What still limits who can receive lecanemab or donanemab after the modest trial benefits?",
    "Which Alzheimer's treatment, monitoring, or prevention programs are missing from our map?",
]
GRANT_NAME = "Implementing Multidomain Lifestyle Interventions for Brain Health Pilot Grant Program (MLI-BH)"
TAU_SENTENCE = (
    "Elecsys pTau217 is a blood test that measures a form of tau, a protein that forms tangles inside brain cells, linked to Alzheimer's disease."
)
OLD_TAU_SENTENCE = (
    "Elecsys pTau217 is a blood test that measures a form of the tau protein linked to Alzheimer's disease."
)


def _count(db_path, table):
    return query(db_path, f"SELECT COUNT(*) AS c FROM {table}")[0]["c"]


def _strip_batch_007(db_path):
    conn = sqlite3.connect(db_path)
    marks = ",".join("?" for _ in NEW_PROBLEM_SLUGS)
    ids = [
        row[0]
        for row in conn.execute(
            f"SELECT id FROM problems WHERE slug IN ({marks})", NEW_PROBLEM_SLUGS
        )
    ]
    if ids:
        id_marks = ",".join("?" for _ in ids)
        conn.execute(f"DELETE FROM open_calls WHERE problem_id IN ({id_marks})", ids)
        conn.execute(f"DELETE FROM problem_media WHERE problem_id IN ({id_marks})", ids)
        conn.execute(f"DELETE FROM research_notes WHERE problem_id IN ({id_marks})", ids)
        conn.execute(f"DELETE FROM problems WHERE id IN ({id_marks})", ids)
    conn.execute(
        "DELETE FROM schema_meta WHERE key IN (?, ?, ?)",
        (
            ACCEPTED_CATALOG_BATCH_007_KEY,
            ACCEPTED_CATALOG_BATCH_007_R3_KEY,
            ACCEPTED_CATALOG_BATCH_007_COPY_KEY,
        ),
    )
    conn.commit()
    conn.close()


def _normalize_chrome(html: str) -> str:
    html = re.sub(r'name="csrf_token" value="[^"]+"', 'name="csrf_token" value="TOKEN"', html)
    html = re.sub(r"\?v=[0-9a-f]+", "?v=HASH", html)
    html = re.sub(r"\d+ problems?", "N problems", html)
    html = re.sub(r"\d+ open questions?", "N open questions", html)
    return html


def _note_titles_from_html(html: str) -> list[str]:
    section = html.split('id="existing-work"', 1)[1]
    return [html_lib.unescape(title) for title in re.findall(r"<article class=\"card note\"[^>]*>.*?<h3>(.*?)</h3>", section, re.S)]


def _open_question_titles(html: str) -> list[str]:
    section = html.split('id="open-calls"', 1)[1].split('id="existing-work"', 1)[0]
    return [
        html_lib.unescape(re.sub(r"<[^>]+>", "", title)).strip()
        for title in re.findall(r'<h3 class="q-title">(.*?)</h3>', section, re.S)
    ]


def test_batch_007_seed_source_keeps_bundle_wording():
    assert NEW_PROBLEM_SLUGS == (
        "screening-for-dementia-early-and-cheaply",
        "slowing-or-preventing-alzheimers-disease-and-widening-access-to-new-treatments",
    )
    for problem in NEW_PROBLEMS:
        assert problem["domain"] == "Health"
        assert problem["stage"] == "Piloting"
        assert catalog_description(problem) == problem["description"]
        assert problem["description"] == BUNDLE_DESCRIPTIONS[problem["slug"]]
        assert problem["description"].encode("utf-8") == BUNDLE_DESCRIPTIONS[problem["slug"]].encode("utf-8")
        assert "Existing work:" not in catalog_description(problem)
        assert [note["title"] for note in problem["research_notes"]] == BUNDLE_NOTE_TITLES[problem["slug"]]
        assert [item["question"] for item in problem["open_questions"]] == BUNDLE_OPEN_QUESTIONS[problem["slug"]]
        bottleneck = [n for n in problem["research_notes"] if n["note_type"] == "Bottleneck"]
        assert len(bottleneck) == 1
        assert len(bottleneck[0]["title"]) <= 90
        assert problem["media"] and problem["media"][0]["url"]
        assert problem["media"][0]["credit"]
        assert problem["media"][0]["source_url"].startswith("https://commons.wikimedia.org/")
        assert problem["media"][0]["license_url"].startswith("https://creativecommons.org/")

    ledger = Path(__file__).resolve().parents[1].joinpath("app/batch_007_open_questions.yml").read_text()
    for problem in NEW_PROBLEMS:
        for item in problem["open_questions"]:
            assert f'question: "{item["question"]}"' in ledger
            assert item["source_urls"][0] in ledger
    assert "tau, a protein that forms tangles inside brain cells" in ledger
    assert "https://www.nia.nih.gov/health/alzheimers-causes-and-risk-factors/what-happens-brain-alzheimers-disease" in ledger
    assert "Neurofibrillary tangles are abnormal accumulations of a protein called tau that collect inside neurons." in ledger


def test_batch_007_pages_descriptions_note_order_and_no_grants(db_path):
    client = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True).test_client()
    slugs = {row["slug"] for row in query(db_path, "SELECT slug FROM problems")}
    assert set(NEW_PROBLEM_SLUGS) <= slugs
    assert _count(db_path, "problems") == 97

    grants = query(db_path, "SELECT grant_name, problem_slug FROM grants")
    assert all(row["grant_name"] != GRANT_NAME for row in grants)
    assert all(row["problem_slug"] not in NEW_PROBLEM_SLUGS for row in grants)
    assert _count(db_path, "grants") == 8

    for problem in NEW_PROBLEMS:
        row = query(
            db_path,
            "SELECT title, description, domain, stage, progress FROM problems WHERE slug = ?",
            (problem["slug"],),
        )[0]
        assert row["title"] == problem["title"]
        assert row["description"] == BUNDLE_DESCRIPTIONS[problem["slug"]]
        assert row["description"].encode("utf-8") == BUNDLE_DESCRIPTIONS[problem["slug"]].encode("utf-8")
        assert row["description"] == problem["description"]
        assert "Existing work:" not in row["description"]
        assert problem["existing_work"] not in row["description"]
        assert row["domain"] == "Health"
        assert row["stage"] == "Piloting"

        html = client.get(f"/problems/{problem['slug']}").get_data(as_text=True)
        text = html_lib.unescape(html)
        overview = re.search(r'<p class="overview description">(.*?)</p>', html, re.S)
        assert overview, problem["slug"]
        rendered = html_lib.unescape(overview.group(1))
        assert rendered == BUNDLE_DESCRIPTIONS[problem["slug"]]
        assert rendered.encode("utf-8") == problem["description"].encode("utf-8")
        assert problem["existing_work"] not in rendered
        assert _note_titles_from_html(html) == BUNDLE_NOTE_TITLES[problem["slug"]]
        for note in problem["research_notes"]:
            assert note["title"] in text
            assert note["content"] in text
        if problem["slug"] == "screening-for-dementia-early-and-cheaply":
            assert TAU_SENTENCE in text
            assert OLD_TAU_SENTENCE not in text
            assert "Costly scans, fluid from the spine and specialists for dementia are scarce worldwide." not in text
        else:
            assert "New Alzheimer's drugs slow decline little; cost, drips into a vein and scans limit access." not in text
        assert GRANT_NAME not in text
        assert "watchlist" not in text.lower()

        questions = query(
            db_path,
            "SELECT oc.title, oc.brief_hint FROM open_calls oc "
            "JOIN problems p ON p.id = oc.problem_id WHERE p.slug = ? ORDER BY oc.id",
            (problem["slug"],),
        )
        assert [row["title"] for row in questions] == BUNDLE_OPEN_QUESTIONS[problem["slug"]]
        assert all(row["brief_hint"] == "" for row in questions)
        assert _open_question_titles(html) == BUNDLE_OPEN_QUESTIONS[problem["slug"]]
        for old in OLD_OPEN_QUESTIONS:
            assert old not in text
        for question in BUNDLE_OPEN_QUESTIONS[problem["slug"]]:
            assert question.encode("utf-8") in text.encode("utf-8")

        media = problem["media"][0]
        fig = html.find('class="media-caption"')
        start = html.find(media["caption"][:40], fig)
        caption_html = html[start:html.find("</figcaption>", start)]
        visible = html_lib.unescape(re.sub(r"<[^>]+>", "", caption_html)).strip()
        assert visible == media["caption"]
        assert media["caption"] in query(
            db_path,
            "SELECT caption FROM problem_media m JOIN problems p ON p.id = m.problem_id WHERE p.slug = ?",
            (problem["slug"],),
        )[0]["caption"]
        assert media["credit"] in visible
        assert f'href="{media["source_url"]}"' in caption_html
        assert f'href="{media["license_url"]}"' in caption_html
        assert f">{html_lib.escape(media['credit'])}</a>" in caption_html
        assert f">{media['license']}</a>" in caption_html
        assert ">Wikimedia Commons</a>" in caption_html

    assert query(
        db_path,
        "SELECT value FROM schema_meta WHERE key = ?",
        (ACCEPTED_CATALOG_BATCH_007_COPY_KEY,),
    )[0][0] == "done"


def test_batch_007_seed_is_idempotent(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    problems = _count(db_path, "problems")
    notes = _count(db_path, "research_notes")
    media = _count(db_path, "problem_media")
    grants = _count(db_path, "grants")
    with app.app_context():
        for _ in range(3):
            assert init_db() == "no changes"
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    assert _count(db_path, "problems") == problems == 97
    assert _count(db_path, "research_notes") == notes
    assert _count(db_path, "problem_media") == media
    assert _count(db_path, "grants") == grants == 8


def test_batch_007_r2_database_upgrades_to_r3(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    previous = {item["slug"]: item for item in R2_PREVIOUS}
    conn = sqlite3.connect(db_path)
    for slug, old in previous.items():
        problem_id = conn.execute("SELECT id FROM problems WHERE slug = ?", (slug,)).fetchone()[0]
        conn.execute(
            "UPDATE problems SET description = ? WHERE id = ?",
            (old["description"], problem_id),
        )
        current_notes = conn.execute(
            "SELECT id FROM research_notes WHERE problem_id = ? ORDER BY created_at DESC, id DESC",
            (problem_id,),
        ).fetchall()
        for note_id, old_note in zip([row[0] for row in current_notes], old["research_notes"]):
            conn.execute(
                "UPDATE research_notes SET title = ?, content = ?, source_url = ?, author = ? WHERE id = ?",
                (old_note["title"], old_note["content"], old_note["source_url"], old_note["author"], note_id),
            )
        for media in old["media"]:
            conn.execute(
                "UPDATE problem_media SET caption = ? WHERE problem_id = ? AND url = ?",
                (media["caption"], problem_id, media["url"]),
            )
        call_ids = [
            row[0]
            for row in conn.execute(
                "SELECT id FROM open_calls WHERE problem_id = ? ORDER BY id",
                (problem_id,),
            )
        ]
        for call_id, title in zip(call_ids, old["open_questions"]):
            conn.execute(
                "UPDATE open_calls SET title = ?, brief_hint = ? WHERE id = ?",
                (title, "old hint", call_id),
            )
    conn.execute(
        "DELETE FROM schema_meta WHERE key IN (?, ?)",
        (ACCEPTED_CATALOG_BATCH_007_R3_KEY, ACCEPTED_CATALOG_BATCH_007_COPY_KEY),
    )
    conn.commit()
    conn.close()

    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    for problem in NEW_PROBLEMS:
        row = query(db_path, "SELECT description FROM problems WHERE slug = ?", (problem["slug"],))[0]
        assert row["description"] == BUNDLE_DESCRIPTIONS[problem["slug"]]
        titles = [
            item["title"]
            for item in query(
                db_path,
                "SELECT n.title FROM research_notes n JOIN problems p ON p.id = n.problem_id "
                "WHERE p.slug = ? ORDER BY n.created_at DESC, n.id DESC",
                (problem["slug"],),
            )
        ]
        assert titles == BUNDLE_NOTE_TITLES[problem["slug"]]
        caption = query(
            db_path,
            "SELECT m.caption FROM problem_media m JOIN problems p ON p.id = m.problem_id WHERE p.slug = ?",
            (problem["slug"],),
        )[0]["caption"]
        assert caption == problem["media"][0]["caption"]
        questions = query(
            db_path,
            "SELECT oc.title, oc.brief_hint FROM open_calls oc "
            "JOIN problems p ON p.id = oc.problem_id WHERE p.slug = ? ORDER BY oc.id",
            (problem["slug"],),
        )
        assert [item["title"] for item in questions] == BUNDLE_OPEN_QUESTIONS[problem["slug"]]
        assert all(item["brief_hint"] == "" for item in questions)

    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    assert _count(db_path, "problems") == 97


def test_batch_007_r3_database_upgrades_copy_edits(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    previous = {item["slug"]: item for item in R3_PREVIOUS}
    conn = sqlite3.connect(db_path)
    for slug, old in previous.items():
        problem_id = conn.execute("SELECT id FROM problems WHERE slug = ?", (slug,)).fetchone()[0]
        current_notes = conn.execute(
            "SELECT id FROM research_notes WHERE problem_id = ? ORDER BY created_at DESC, id DESC",
            (problem_id,),
        ).fetchall()
        for note_id, old_note in zip([row[0] for row in current_notes], old["research_notes"]):
            conn.execute(
                "UPDATE research_notes SET title = ?, content = ?, source_url = ?, author = ? WHERE id = ?",
                (old_note["title"], old_note["content"], old_note["source_url"], old_note["author"], note_id),
            )
    conn.execute(
        "DELETE FROM schema_meta WHERE key = ?",
        (ACCEPTED_CATALOG_BATCH_007_COPY_KEY,),
    )
    conn.commit()
    conn.close()

    client = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True).test_client()
    for problem in NEW_PROBLEMS:
        titles = [
            item["title"]
            for item in query(
                db_path,
                "SELECT n.title FROM research_notes n JOIN problems p ON p.id = n.problem_id "
                "WHERE p.slug = ? ORDER BY n.created_at DESC, n.id DESC",
                (problem["slug"],),
            )
        ]
        assert titles == BUNDLE_NOTE_TITLES[problem["slug"]]
        html = client.get(f"/problems/{problem['slug']}").get_data(as_text=True)
        text = html_lib.unescape(html)
        for title in BUNDLE_NOTE_TITLES[problem["slug"]]:
            assert title in text
    dementia = html_lib.unescape(
        client.get("/problems/screening-for-dementia-early-and-cheaply").get_data(as_text=True)
    )
    assert TAU_SENTENCE in dementia
    assert OLD_TAU_SENTENCE not in dementia

    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    assert _count(db_path, "problems") == 97


def test_batch_007_leaves_other_problem_pages_unchanged(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    _strip_batch_007(db_path)
    conn = sqlite3.connect(db_path)
    conn.execute(
        "INSERT OR REPLACE INTO schema_meta (key, value) VALUES (?, ?)",
        (ACCEPTED_CATALOG_BATCH_007_KEY, "done"),
    )
    conn.execute(
        "INSERT OR REPLACE INTO schema_meta (key, value) VALUES (?, ?)",
        (ACCEPTED_CATALOG_BATCH_007_R3_KEY, "done"),
    )
    conn.execute(
        "INSERT OR REPLACE INTO schema_meta (key, value) VALUES (?, ?)",
        (ACCEPTED_CATALOG_BATCH_007_COPY_KEY, "done"),
    )
    conn.commit()
    conn.close()

    before_client = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True).test_client()
    other_slugs = [
        row["slug"]
        for row in query(db_path, "SELECT slug FROM problems ORDER BY id")
        if row["slug"] not in NEW_PROBLEM_SLUGS
    ]
    assert len(other_slugs) == 95
    before_html = {
        slug: _normalize_chrome(before_client.get(f"/problems/{slug}").get_data(as_text=True))
        for slug in other_slugs
    }
    before_copy = [
        tuple(row)
        for row in query(
            db_path,
            "SELECT slug, title, description, domain, status, priority, stage, progress, updated_at FROM problems ORDER BY id",
        )
    ]
    static_paths = ("/about", "/privacy")
    before_static = {
        path: _normalize_chrome(before_client.get(path).get_data(as_text=True))
        for path in static_paths
    }

    conn = sqlite3.connect(db_path)
    conn.execute(
        "DELETE FROM schema_meta WHERE key IN (?, ?, ?)",
        (
            ACCEPTED_CATALOG_BATCH_007_KEY,
            ACCEPTED_CATALOG_BATCH_007_R3_KEY,
            ACCEPTED_CATALOG_BATCH_007_COPY_KEY,
        ),
    )
    conn.commit()
    conn.close()
    after_client = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True).test_client()
    after_html = {
        slug: _normalize_chrome(after_client.get(f"/problems/{slug}").get_data(as_text=True))
        for slug in other_slugs
    }
    after_copy = [
        tuple(row)
        for row in query(
            db_path,
            "SELECT slug, title, description, domain, status, priority, stage, progress, updated_at FROM problems "
            "WHERE slug NOT IN (?, ?) ORDER BY id",
            NEW_PROBLEM_SLUGS,
        )
    ]
    assert after_copy == before_copy
    changed = [slug for slug in other_slugs if after_html[slug] != before_html[slug]]
    assert changed == []
    for path in static_paths:
        after_html_page = _normalize_chrome(after_client.get(path).get_data(as_text=True))
        assert after_html_page == before_static[path], path
