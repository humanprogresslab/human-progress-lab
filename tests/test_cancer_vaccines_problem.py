"""Personalized cancer vaccines catalog page: seed, copy, AI section, and empty grants."""
from __future__ import annotations

import hashlib
import html as html_lib
from pathlib import Path

from app import create_app
from app.config import TestConfig
from app.seed_accepted_catalog_cancer_vaccines import (
    IMAGE_ALT,
    IMAGE_CAPTION,
    IMAGE_CREDIT,
    IMAGE_URL,
    NEW_PROBLEMS,
    NEW_PROBLEM_SLUGS,
)
from conftest import query

ROOT = Path(__file__).resolve().parent.parent
SLUG = "making-personalized-mrna-cancer-vaccines-available-to-more-patients-worldwide"
TITLE = "Making personalized mRNA cancer vaccines available to more patients worldwide"
AI_HELP = ROOT / "data" / "ai_help" / f"{SLUG}.json"
AI_HELP_SHA256 = "a4d05de955bd54a6406c643446beccc5cd3e7290e964184343c3a1fc9fe56028"


def _seeded(db_path):
    return create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)


def test_cancer_vaccines_page_returns_200_and_shows_title(db_path):
    client = _seeded(db_path).test_client()
    response = client.get(f"/problems/{SLUG}")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert TITLE in html_lib.unescape(html)


def test_cancer_vaccines_ai_help_file_is_byte_exact():
    digest = hashlib.sha256(AI_HELP.read_bytes()).hexdigest()
    assert digest == AI_HELP_SHA256


def test_cancer_vaccines_page_sections_notes_questions_and_ai_help(db_path):
    client = _seeded(db_path).test_client()
    problem = NEW_PROBLEMS[0]
    html = client.get(f"/problems/{SLUG}").get_data(as_text=True)
    text = html_lib.unescape(html)

    assert problem["description"] in text
    assert problem["existing_work"] in text
    assert ">Existing work</h2>" in html
    assert "Top bottlenecks" in html
    for note in problem["research_notes"]:
        if note["note_type"] == "Bottleneck":
            assert note["title"] in text
    assert "Open questions on this problem" in html
    questions = [item["question"] for item in problem["open_questions"]]
    assert len(questions) == 2
    for question in questions:
        assert question in text
    assert "Existing work &amp; research notes" in html
    for note in problem["research_notes"]:
        assert note["title"] in text
        assert note["content"] in text
        if note.get("source_url"):
            assert note["source_url"] in html
    assert 'id="ai-help"' in html
    assert "Where AI can help" in html
    assert "Where AI won't help" in html
    assert "pVACtools" in text
    assert "NeoPredPipe" in text
    assert "BSD 3-Clause Clear License" in text
    assert "GNU Lesser General Public License v3.0 (LGPL-3.0)" in text
    assert "Free, openly licensed code for finding, ranking and viewing candidate neoantigens" in text
    assert "Free, openly licensed pipeline that predicts candidate neoantigens" in text
    assert "Better prediction of neoantigens does not by itself shorten production" in text
    builders = html.split('id="ai-builders"', 1)[1].split('id="ai-limits"', 1)[0]
    assert "Skill needed" not in builders
    grants = query(
        db_path,
        "SELECT grant_name FROM grants WHERE problem_slug = ?",
        (SLUG,),
    )
    assert grants == []
    assert "Grants" not in html
    assert ">Funding</h2>" not in html
    assert "Who's investing" not in html
    assert "Who’s investing" not in html

    assert IMAGE_URL in html
    assert IMAGE_CAPTION in text
    assert IMAGE_CREDIT in text
    assert f'alt="{IMAGE_ALT}"' in html
    assert "Updated Jan 2, 2027" in text
    assert "Dec 31, 2026" not in text
    problem_row = query(
        db_path,
        "SELECT created_at, updated_at FROM problems WHERE slug = ?",
        (SLUG,),
    )[0]
    assert str(problem_row["created_at"]).startswith("2027-01-02")
    assert str(problem_row["updated_at"]).startswith("2027-01-02")
    note_dates = query(
        db_path,
        "SELECT created_at, updated_at FROM research_notes WHERE problem_id = "
        "(SELECT id FROM problems WHERE slug = ?)",
        (SLUG,),
    )
    assert note_dates
    assert all(str(row["created_at"]).startswith("2027-01-02") for row in note_dates)
    assert all(str(row["updated_at"]).startswith("2027-01-02") for row in note_dates)

    catalog = client.get("/?q=personalized+mRNA+cancer+vaccines").get_data(as_text=True)
    catalog_text = html_lib.unescape(catalog)
    assert TITLE in catalog_text
    assert IMAGE_URL in catalog
    index = client.get("/ai-opportunities").get_data(as_text=True)
    assert f"/problems/{SLUG}" in index
    assert SLUG in NEW_PROBLEM_SLUGS
