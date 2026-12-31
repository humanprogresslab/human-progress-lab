"""Site-wide visual polish: one Community posts heading and related P1 copy."""
from __future__ import annotations

import re

from app import create_app
from app.config import TestConfig
from conftest import query

HEADING_RE = re.compile(r"<h2[^>]*>\s*Community posts\s*</h2>")
DEMENTIA = "screening-for-dementia-early-and-cheaply"


def _seeded(db_path):
    return create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)


def test_problem_pages_have_exactly_one_community_posts_heading(db_path):
    client = _seeded(db_path).test_client()
    slugs = [row["slug"] for row in query(db_path, "SELECT slug FROM problems ORDER BY id")]
    assert slugs
    for slug in slugs:
        html = client.get(f"/problems/{slug}").get_data(as_text=True)
        assert len(HEADING_RE.findall(html)) == 1, slug
        assert "<h2>Add a post</h2>" in html, slug


def test_search_placeholders_are_short(db_path):
    client = _seeded(db_path).test_client()
    home = client.get("/").get_data(as_text=True)
    questions = client.get("/open-questions").get_data(as_text=True)
    assert 'placeholder="Search problems"' in home
    assert "Search problems, e.g." not in home
    assert 'placeholder="Search questions"' in questions
    assert "Search questions, e.g." not in questions


def test_dementia_sources_and_dataset_use_readable_labels(db_path):
    client = _seeded(db_path).test_client()
    html = client.get(f"/problems/{DEMENTIA}").get_data(as_text=True)
    assert "europepmc/webservices/rest/search" not in html.split("Source:", 1)[-1][:400] or (
        "Source: Europe PMC" in html or "europepmc.org/article/MED/" in html
    )
    assert "Source: https://" not in html
    assert "EEG recordings from people with dementia and healthy subjects (OpenNeuro)" in html
    assert "OpenNeuro ds004504:" not in html


def test_cite_block_uses_short_problem_link_label(db_path):
    client = _seeded(db_path).test_client()
    html = client.get("/problems/antimicrobial-resistance").get_data(as_text=True)
    block = html.split('id="cite"', 1)[1]
    assert "Link to this problem" in block
    assert "Canonical link" not in block
    assert "human-progress-lab.com/problems/antimicrobial-resistance" in block or (
        "/problems/antimicrobial-resistance" in block
    )


def test_stand_progress_label_is_not_repeated(db_path):
    client = _seeded(db_path).test_client()
    html = client.get(f"/problems/{DEMENTIA}").get_data(as_text=True)
    stand = html.split("Where things stand", 1)[1].split("Share or cite this problem", 1)[0]
    assert "Estimated progress toward solving this" in stand
    assert stand.count("Working solutions are being proven in field pilots") == 1
