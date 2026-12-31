"""User-facing Open questions rename, canonical URL, and /open-calls redirect."""
from __future__ import annotations

import re
from html import unescape
from urllib.parse import parse_qs, urlparse

from app import create_app
from app.config import TestConfig
from conftest import query

MASTHEAD = "AI on humanity's hardest problems. Real progress, tracked in the open."
HOME_WHY = (
    "Real bottlenecks where public data is scattered or missing. Your sourced answer "
    "(150–400 words) helps researchers, builders, and funders see what to work on next — "
    "and stays credited to you."
)
INDEX_INTRO = (
    "Solving hard problems starts with knowing what is actually blocking them. Each question "
    "below is a real gap in our catalog — missing evidence, an unmapped bottleneck, or existing "
    "work we haven’t documented yet. Anyone with domain knowledge can write a short sourced "
    "answer (150–400 words). Reviewed answers become part of the public problem record, credited "
    "to you, so builders, researchers, and funders don’t waste time rediscovering the same gaps."
)
DETAIL_WHY = (
    "Help map what’s blocking progress here. A short sourced answer (150–400 words) is reviewed, "
    "added to this problem’s public record, and credited to you."
)
OPEN_CALL_RE = re.compile(r"open calls?", re.I)
TAG_RE = re.compile(r"<[^>]+>")
SCRIPT_RE = re.compile(r"<script\b[^>]*>.*?</script>", re.I | re.S)
STYLE_RE = re.compile(r"<style\b[^>]*>.*?</style>", re.I | re.S)


def _seeded(db_path, **overrides):
    return create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True, **overrides)


def _visible_text(html: str) -> str:
    cleaned = SCRIPT_RE.sub(" ", html)
    cleaned = STYLE_RE.sub(" ", cleaned)
    return unescape(TAG_RE.sub(" ", cleaned))


def _assert_no_open_call_copy(html: str, path: str) -> None:
    visible = _visible_text(html)
    match = OPEN_CALL_RE.search(visible)
    assert match is None, f"{path} still shows {match.group(0)!r}"
    assert 'href="/open-calls"' not in html, path
    assert "Write this note" not in visible, path
    assert "Write note" not in visible, path


def test_open_question_rows_use_the_shared_pattern(db_path):
    client = _seeded(db_path).test_client()
    html = client.get("/open-questions").get_data(as_text=True)
    assert 'class="q-list"' in html
    assert 'class="q-domain"' in html
    assert "A good answer:" in html
    assert "Answer this" in html
    assert "Answer question →" not in html
    assert 'class="q-problem"><span class="q-on">On ' in html
    detail = client.get("/problems/antimicrobial-resistance").get_data(as_text=True)
    assert 'class="q-list q-list-problem"' in detail
    assert 'class="q-domain"' not in detail.split('id="open-calls"', 1)[1].split('id="existing-work"', 1)[0]
    assert "A good answer:" in detail
    assert "Answer this question" not in detail
    assert 'aria-label="Answer this:' in detail


def test_canonical_open_questions_page_meta_and_copy(db_path):
    client = _seeded(db_path, SITE_URL="https://human-progress-lab.com").test_client()
    response = client.get("/open-questions")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "<title>Open questions · Human Progress Lab</title>" in html
    assert 'rel="canonical" href="https://human-progress-lab.com/open-questions"' in html
    assert 'property="og:url" content="https://human-progress-lab.com/open-questions"' in html
    description = (
        "Answer specific unanswered questions on real human problems in our catalog. "
        "A short sourced answer helps researchers, builders, and funders see what to work on next."
    )
    assert f'name="description" content="{description}"' in html
    assert f'property="og:description" content="{description}"' in html
    assert f'name="twitter:description" content="{description}"' in html
    assert 'property="og:title" content="Open questions · Human Progress Lab"' in html
    assert "<h1>Open questions</h1>" in html
    assert INDEX_INTRO in html
    assert "Answer this" in html
    assert "Starter questions across domains" in html
    _assert_no_open_call_copy(html, "/open-questions")


def test_open_calls_redirects_permanently_and_keeps_query(db_path):
    client = _seeded(db_path).test_client()
    bare = client.get("/open-calls", follow_redirects=False)
    assert bare.status_code == 301
    parsed = urlparse(bare.headers["Location"])
    assert parsed.path == "/open-questions"
    assert parsed.query == ""

    filtered = client.get("/open-calls?domain=climate&page=2", follow_redirects=False)
    assert filtered.status_code == 301
    parsed = urlparse(filtered.headers["Location"])
    assert parsed.path == "/open-questions"
    assert parse_qs(parsed.query) == {"domain": ["climate"], "page": ["2"]}
    assert parsed.query == "domain=climate&page=2"


def test_sitemap_lists_open_questions_not_open_calls(db_path):
    client = _seeded(db_path, SITE_URL="https://human-progress-lab.com").test_client()
    xml = client.get("/sitemap.xml").get_data(as_text=True)
    assert "https://human-progress-lab.com/open-questions" in xml
    assert "/open-calls" not in xml


def test_signup_from_open_question_keeps_safe_next(db_path):
    client = _seeded(db_path).test_client()
    call = query(
        db_path,
        "SELECT oc.id FROM open_calls oc JOIN problems p ON p.id = oc.problem_id "
        "WHERE p.slug = 'antimicrobial-resistance' ORDER BY oc.id LIMIT 1",
    )[0]
    target = f"/problems/antimicrobial-resistance?call_id={call['id']}#new-thread"
    html = client.get("/signup", query_string={"next": target}).get_data(as_text=True)
    assert "You chose this open question" not in html
    assert "Create a free account to post your answer on Antimicrobial resistance" in html
    assert f'name="next" value="{target}"' in html
    assert "See open questions where a short sourced answer is still needed" in html
    _assert_no_open_call_copy(html, "/signup?next=...")

    alias = f"/problems/antimicrobial-resistance?question_id={call['id']}#new-thread"
    alias_html = client.get("/signup", query_string={"next": alias}).get_data(as_text=True)
    assert "You chose this open question" not in alias_html
    assert "Create a free account to post your answer on Antimicrobial resistance" in alias_html
    assert f'name="next" value="{alias}"' in alias_html


def test_question_id_alias_prefills_composer(db_path):
    app = _seeded(db_path)
    client = app.test_client()
    client.post("/signup", data={
        "email": "alias@example.org",
        "display_name": "Alias Writer",
        "role_type": "researcher",
        "password": "password123",
    })
    call = query(
        db_path,
        "SELECT oc.id, oc.title FROM open_calls oc JOIN problems p ON p.id = oc.problem_id "
        "WHERE p.slug = 'antimicrobial-resistance' ORDER BY oc.id LIMIT 1",
    )[0]
    html = client.get(
        f"/problems/antimicrobial-resistance?question_id={call['id']}"
    ).get_data(as_text=True)
    assert "Answering open question" in html
    assert f'name="open_call_id" value="{call["id"]}"' in html
    assert call["title"] in html


def test_zero_open_call_copy_across_core_and_problem_pages(db_path):
    client = _seeded(db_path).test_client()
    pages = ["/", "/open-questions", "/about", "/partner", "/suggest", "/signup", "/login"]
    for path in pages:
        html = client.get(path).get_data(as_text=True)
        _assert_no_open_call_copy(html, path)

    home = client.get("/").get_data(as_text=True)
    assert MASTHEAD in home
    assert "Progress Brief" in home
    assert "Featured problem" in home
    assert "How to use the lab" in home
    assert "Join the lab" in home
    assert HOME_WHY in home
    assert "Answer question →" in home
    open_count = query(db_path, "SELECT COUNT(*) AS c FROM open_calls WHERE status <> 'answered'")[0]["c"]
    problem_count = query(db_path, "SELECT COUNT(*) AS c FROM problems")[0]["c"]
    assert (
        f"Public problem catalog · {problem_count} problems · {open_count} open questions"
        in home
    )
    assert f"All {open_count} open questions →" in home
    assert "Browse all open questions →" in home
    assert 'href="/open-questions"' in home

    about = client.get("/about").get_data(as_text=True)
    assert "Browse open questions" in about

    slugs = [row["slug"] for row in query(db_path, "SELECT slug FROM problems ORDER BY id")]
    assert len(slugs) == 97
    for slug in slugs:
        html = client.get(f"/problems/{slug}").get_data(as_text=True)
        _assert_no_open_call_copy(html, f"/problems/{slug}")
        assert "Open questions on this problem" in html
        assert DETAIL_WHY in html
        if "Answer this" not in html:
            assert "No open questions for this problem yet." in html or "Read the answer" in html


def test_pr22_and_pr23_copy_remain_intact(db_path):
    client = _seeded(db_path).test_client()
    home = client.get("/").get_data(as_text=True)
    assert MASTHEAD in home
    assert "Featured problem · " in home
    assert "How to use the lab" in home
    assert "Progress Brief" in home
    signup = client.get("/signup").get_data(as_text=True)
    assert "Answer an open question with a sourced note, credited to you." in signup
    assert "See open questions where a short sourced answer is still needed" in signup
    detail = client.get("/problems/antimicrobial-resistance").get_data(as_text=True)
    assert "Join</a> to add your work, share a blocker, or write a sourced note." in detail
    headings = 0
    for row in query(db_path, "SELECT slug, description FROM problems"):
        html = client.get(f"/problems/{row['slug']}").get_data(as_text=True)
        if ">Existing work</h2>" in html:
            headings += 1
    assert headings == 39
