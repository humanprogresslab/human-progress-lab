"""Site-wide visual polish: one Community posts heading and related P1 copy."""
from __future__ import annotations

import re
from urllib.parse import unquote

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
        if "No community posts yet." in html:
            assert "<h2>Add a post</h2>" not in html, slug
        else:
            assert "<h2>Add a post</h2>" in html, slug


def test_signed_out_empty_problem_pages_have_one_login_ask(db_path):
    client = _seeded(db_path).test_client()
    empty_slugs = [
        row["slug"]
        for row in query(
            db_path,
            "SELECT p.slug FROM problems p "
            "WHERE NOT EXISTS (SELECT 1 FROM threads t WHERE t.problem_id = p.id AND t.deleted_at IS NULL) "
            "ORDER BY p.id",
        )
    ]
    assert empty_slugs
    empty_copy = (
        "No community posts yet. The notes above were added by Human Progress Lab editors. "
        "Be the first researcher, builder, or funder to add yours."
    )
    for slug in empty_slugs:
        html = client.get(f"/problems/{slug}").get_data(as_text=True)
        discussions = html.split('id="discussions"', 1)[1]
        assert f'<p class="empty-posts-copy">{empty_copy}</p>' in discussions, slug
        assert f"<h3>{empty_copy}</h3>" not in discussions, slug
        assert discussions.count("Log in to post or comment.") == 1, slug
        assert discussions.count('class="signin-prompt"') == 1, slug
        assert "Add a post (log in needed)" not in html, slug
        assert "<h2>Add a post</h2>" not in html, slug
        assert "Log in or create an account to add a community post." not in html, slug
        login_hrefs = re.findall(r'href="(/login\?next=[^"]+)"', discussions)
        signup_hrefs = re.findall(r'href="(/signup\?next=[^"]+)"', discussions)
        assert len(login_hrefs) == 1, slug
        assert len(signup_hrefs) == 1, slug
        assert unquote(login_hrefs[0].replace("&amp;", "&")).endswith(f"next=/problems/{slug}")
        assert unquote(signup_hrefs[0].replace("&amp;", "&")).endswith(f"next=/problems/{slug}")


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


def test_problem_source_labels_are_not_human_progress_lab_unless_own_site(db_path):
    from urllib.parse import urlparse

    client = _seeded(db_path).test_client()
    slugs = [row["slug"] for row in query(db_path, "SELECT slug FROM problems ORDER BY id")]
    assert slugs
    source_re = re.compile(
        r'<p class="small src"><a href="([^"]+)"[^>]*>Source: ([^<]+?) ↗</a>'
    )
    own_hosts = {"human-progress-lab.com", "www.human-progress-lab.com"}
    checked = 0
    for slug in slugs:
        html = client.get(f"/problems/{slug}").get_data(as_text=True)
        for href, label in source_re.findall(html):
            checked += 1
            host = (urlparse(href).hostname or "").lower()
            if label.strip() == "Human Progress Lab":
                assert host in own_hosts or host.endswith(".human-progress-lab.com"), (
                    f"{slug}: {label!r} -> {href}"
                )
    assert checked
    amr = client.get("/problems/antimicrobial-resistance").get_data(as_text=True)
    amr_sources = source_re.findall(amr)
    who = [(href, label) for href, label in amr_sources if "who.int" in href]
    assert who, amr_sources
    for href, label in who:
        assert label.strip() != "Human Progress Lab", href
        assert label.strip() in {"World Health Organization", "who.int"}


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
