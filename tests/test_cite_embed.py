"""Cite & embed block on problem detail pages."""
import html
import re
import sqlite3

import pytest

from app import create_app
from app.config import TestConfig
from app.cite import build_cite_embed, citation_text, embed_snippet, fetch_top_bottleneck, format_day

BASE = "https://human-progress-lab.com"


# The default test app starts empty; seed the catalog so problems and notes exist.
@pytest.fixture
def app(db_path):
    return create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)


def _problem(db_path, slug):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        return conn.execute("SELECT * FROM problems WHERE slug = ?", (slug,)).fetchone()
    finally:
        conn.close()


def _exec(db_path, sql, params=()):
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.execute(sql, params)
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def _block(page):
    start = page.index('<section class="cite-embed"')
    return page[start:page.index("</section>", start)]


def _textarea(block, ident):
    m = re.search(r'<textarea id="%s"[^>]*>(.*?)</textarea>' % ident, block, re.S)
    assert m, ident
    return html.unescape(m.group(1))


def test_detail_page_shows_cite_block(client, db_path):
    client.application.config["SITE_URL"] = BASE
    client.application.config["PUBLIC_BASE_URL"] = BASE
    page = client.get("/problems/antimicrobial-resistance").get_data(as_text=True)
    block = _block(page)
    assert "Share or cite this problem" in block
    assert "Antimicrobial resistance" in block
    assert "Low-resource clinics lack simple tests to distinguish infections and find drug resistance." in block
    assert f"{BASE}/problems/antimicrobial-resistance" in block
    assert "Copy citation" in block and "Copy link" in block and "Copy embed code" in block
    assert 'aria-live="polite"' in block
    assert 'src="/static/cite.js"' in page
    citation = _textarea(block, "cite-citation")
    assert citation.startswith("Human Progress Lab. \u201cAntimicrobial resistance.\u201d Human Progress Lab problem catalog. Stage: Research.")
    assert citation.endswith(f"{BASE}/problems/antimicrobial-resistance")
    assert _textarea(block, "cite-link") == f"{BASE}/problems/antimicrobial-resistance"
    embed = _textarea(block, "cite-embed")
    assert embed.startswith("<div style=")
    assert "Top bottleneck:</span> Low-resource clinics lack simple tests to distinguish infections and find drug resistance." in embed
    assert f'href="{BASE}/problems/antimicrobial-resistance"' in embed
    assert "<script" not in embed and "<iframe" not in embed


def test_canonical_link_uses_slug_when_opened_by_id(client, db_path):
    client.application.config["SITE_URL"] = BASE
    client.application.config["PUBLIC_BASE_URL"] = BASE
    problem = _problem(db_path, "antimicrobial-resistance")
    page = client.get(f"/problems/{problem['id']}").get_data(as_text=True)
    assert _textarea(_block(page), "cite-link") == f"{BASE}/problems/antimicrobial-resistance"


def test_every_problem_page_has_the_block(client, db_path):
    conn = sqlite3.connect(db_path)
    slugs = [r[0] for r in conn.execute("SELECT slug FROM problems")]
    conn.close()
    assert len(slugs) >= 50
    for slug in slugs:
        page = client.get(f"/problems/{slug}").get_data(as_text=True)
        assert 'id="cite"' in page, slug


def test_missing_bottleneck_is_graceful(client, db_path):
    _exec(
        db_path,
        "INSERT INTO problems (slug, title, description, domain, status, priority, stage, progress, created_at, updated_at) "
        "VALUES ('no-bottleneck-yet', 'A problem without a bottleneck', '', 'Health', 'Open', 'Medium', 'Exploring', 5, "
        "'2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')",
    )
    page = client.get("/problems/no-bottleneck-yet").get_data(as_text=True)
    block = _block(page)
    assert "Not yet identified" in block
    assert "Top bottleneck:</span> Not yet identified" in _textarea(block, "cite-embed")


def test_missing_stage_is_graceful(client, db_path):
    _exec(db_path, "UPDATE problems SET stage = '' WHERE slug = 'antimicrobial-resistance'")
    block = _block(client.get("/problems/antimicrobial-resistance").get_data(as_text=True))
    assert "Stage not recorded" in block
    citation = _textarea(block, "cite-citation")
    assert "Stage:" not in citation
    assert "Stage:</span> Stage not recorded" in _textarea(block, "cite-embed")


def test_top_bottleneck_is_most_recently_updated(app, db_path):
    problem = _problem(db_path, "antimicrobial-resistance")
    newer = _exec(
        db_path,
        "INSERT INTO research_notes (problem_id, title, note_type, created_at, updated_at) "
        "VALUES (?, 'Newer curated bottleneck', 'Bottleneck', '2030-01-01T00:00:00Z', '2030-01-01T00:00:00Z')",
        (problem["id"],),
    )
    with app.app_context():
        from app.db import get_db
        top = fetch_top_bottleneck(get_db(), problem["id"])
    assert top["id"] == newer
    assert top["title"] == "Newer curated bottleneck"


def test_other_note_types_and_blocker_threads_are_not_bottlenecks(app, db_path):
    problem_id = _exec(
        db_path,
        "INSERT INTO problems (slug, title, description, domain, status, priority, stage, progress, created_at, updated_at) "
        "VALUES ('notes-without-bottleneck', 'A problem with only ordinary notes', '', 'Health', 'Open', 'Medium', 'Exploring', 5, "
        "'2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')",
    )
    _exec(
        db_path,
        "INSERT INTO research_notes (problem_id, title, note_type, created_at, updated_at) "
        "VALUES (?, 'Ordinary research note', 'Research Note', '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')",
        (problem_id,),
    )
    with app.app_context():
        from app.db import get_db
        assert fetch_top_bottleneck(get_db(), problem_id) is None


def test_embed_and_citation_escape_untrusted_text():
    nasty = '<img src=x onerror="alert(1)"> & "quoted"'
    snippet = embed_snippet(nasty, "https://example.org/problems/x", "Research", nasty, "Dec 1, 2026")
    assert "<img" not in snippet
    assert "&lt;img src=x onerror=&#34;alert(1)&#34;&gt;" in snippet
    rendered = embed_snippet("<b>Title</b>", "https://example.org/p", "", "", "")
    assert "Stage:</span> Stage not recorded" in rendered
    assert "Top bottleneck:</span> Not yet identified" in rendered


def test_citation_omits_missing_stage_and_date():
    assert citation_text("Title", "https://x.test/p", "", "") == (
        "Human Progress Lab. \u201cTitle.\u201d Human Progress Lab problem catalog. https://x.test/p"
    )
    assert format_day("2026-12-06T10:00:00Z") == "Dec 6, 2026"
    assert format_day("") == ""
    assert format_day("not a date") == ""


def test_security_headers_unchanged_on_detail_page(client):
    r = client.get("/problems/antimicrobial-resistance")
    assert r.headers["X-Frame-Options"] == "DENY"
    csp = r.headers["Content-Security-Policy"]
    assert "frame-ancestors 'none'" in csp
    assert "script-src 'self'" in csp
    assert "unsafe-inline" not in csp.split("script-src")[1].split(";")[0]


def test_build_cite_embed_uses_given_canonical():
    problem = {"id": 7, "slug": "a-slug", "title": "A  title", "stage": "Piloting",
               "updated_at": "2026-12-06T00:00:00Z"}
    cite = build_cite_embed(problem, None, "https://example.org/problems/a-slug")
    assert cite["url"] == "https://example.org/problems/a-slug"
    assert cite["title"] == "A title"
    assert cite["stage_label"] == "Field pilot"
    assert cite["bottleneck_missing"] is True
