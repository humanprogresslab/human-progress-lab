"""Structural user-journey and responsive fixes: question click flow, signup
context, catalog overflow CSS, canonical slug redirects, and Funders /partner."""
from __future__ import annotations

import re
from html import unescape
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from app import create_app
from app.config import TestConfig
from conftest import query

ROOT = Path(__file__).resolve().parent.parent
CSS = (ROOT / "app" / "static" / "style.css").read_text()
OPEN_CALL_RE = re.compile(r"open calls?", re.I)
TAG_RE = re.compile(r"<[^>]+>")


def _seeded(db_path, **overrides):
    return create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True, **overrides)


def _visible(html: str) -> str:
    return unescape(TAG_RE.sub(" ", html))


def _assert_no_open_call(html: str, path: str) -> None:
    match = OPEN_CALL_RE.search(_visible(html))
    assert match is None, f"{path} still shows {match.group(0)!r}"


def _amr_question(db_path):
    return query(
        db_path,
        "SELECT oc.id, oc.title, p.slug, p.title AS problem_title, p.id AS problem_id "
        "FROM open_calls oc JOIN problems p ON p.id = oc.problem_id "
        "WHERE p.slug = 'antimicrobial-resistance' AND oc.status <> 'answered' "
        "ORDER BY oc.id LIMIT 1",
    )[0]


def _signup_next(href: str) -> str:
    parsed = urlparse(href.replace("&amp;", "&"))
    assert parsed.path == "/signup"
    return unquote(parse_qs(parsed.query)["next"][0])


def test_p0_1_homepage_and_index_open_questions_land_on_problem_anchor(db_path):
    client = _seeded(db_path).test_client()
    call = _amr_question(db_path)
    question_href = f"/problems/{call['slug']}#question-{call['id']}"

    home = client.get("/").get_data(as_text=True)
    questions = client.get("/open-questions").get_data(as_text=True)
    home_rail = home.split("Open questions", 1)[1].split("How to use the lab", 1)[0]
    home_links = re.findall(r'href="([^"]+)"[^>]*>Answer question →', home_rail)
    assert home_links
    for href in home_links:
        assert href.startswith("/problems/")
        assert "#question-" in href
        assert "/signup" not in href
    assert "Answer question →" in home
    assert "/signup?next=" not in home_rail
    _assert_no_open_call(home, "/")

    write_links = re.findall(r'href="([^"]+)"[^>]*>Answer question →', questions)
    assert write_links
    for href in write_links:
        assert href.startswith("/problems/")
        assert "#question-" in href
        assert "/signup" not in href
        assert "call_id=" not in href
    title_links = re.findall(
        r'<h3 class="open-call-title"><a href="([^"]+)"[^>]*>', questions
    )
    assert title_links
    for href in title_links:
        assert href.startswith("/problems/") and "#question-" in href
    _assert_no_open_call(questions, "/open-questions")

    detail = client.get(f"/problems/{call['slug']}").get_data(as_text=True)
    assert f'id="question-{call["id"]}"' in detail
    assert "Answer this question" in detail
    answer_links = re.findall(r'href="([^"]+)"[^>]*>Answer this question', detail)
    assert answer_links
    seen_ids = set()
    for href in answer_links:
        nxt = _signup_next(href)
        parsed = urlparse(nxt)
        assert parsed.path == f"/problems/{call['slug']}"
        qid = parse_qs(parsed.query).get("question_id", [None])[0]
        assert qid and qid.isdigit()
        seen_ids.add(qid)
        assert parsed.fragment == "new-thread"
        assert f"/problems/{call['problem_id']}" not in nxt
    assert str(call["id"]) in seen_ids
    _assert_no_open_call(detail, f"/problems/{call['slug']}")


def test_p0_1_logged_in_answer_jumps_to_composer_and_query_aliases_work(db_path):
    app = _seeded(db_path)
    client = app.test_client()
    call = _amr_question(db_path)
    client.post("/signup", data={
        "email": "journey@example.org",
        "display_name": "Journey Writer",
        "role_type": "researcher",
        "password": "password123",
    })

    home = client.get("/").get_data(as_text=True)
    questions = client.get("/open-questions").get_data(as_text=True)
    question_href = f"/problems/{call['slug']}#question-{call['id']}"
    home_links = re.findall(r'href="(/problems/[^"]+#question-\d+)"', home)
    assert home_links
    assert all("/signup" not in href for href in home_links)
    assert f'href="{question_href}"' in questions

    detail = client.get(f"/problems/{call['slug']}").get_data(as_text=True)
    answer_links = re.findall(r'href="([^"]+)"[^>]*>Answer this question', detail)
    assert answer_links
    seen_ids = set()
    for href in answer_links:
        parsed = urlparse(href.replace("&amp;", "&"))
        assert parsed.path == f"/problems/{call['slug']}"
        query_ids = parse_qs(parsed.query)
        qid = (query_ids.get("question_id") or query_ids.get("call_id") or [None])[0]
        assert qid and qid.isdigit()
        seen_ids.add(qid)
        assert parsed.fragment == "new-thread"
    assert str(call["id"]) in seen_ids

    for param in ("question_id", "call_id"):
        html = client.get(
            f"/problems/{call['slug']}?{param}={call['id']}"
        ).get_data(as_text=True)
        assert "Answering open question" in html
        assert f'name="open_call_id" value="{call["id"]}"' in html
        assert call["title"] in html


def test_p0_2_signup_context_is_one_plain_line(db_path):
    client = _seeded(db_path).test_client()
    call = _amr_question(db_path)
    plain = client.get("/signup").get_data(as_text=True)
    assert "<h1>Create a free account to join Human Progress Lab</h1>" in plain
    assert "You chose this open question" not in plain
    assert "YOU CHOSE THIS OPEN QUESTION" not in plain
    assert "Why join Human Progress Lab" in plain
    assert "What happens next" in plain
    assert "(Shown next to your name on your notes, so readers know your perspective.)" in plain
    assert "Don’t want an account? Subscribe to the Progress Brief on" in plain

    question_next = f"/problems/{call['slug']}?question_id={call['id']}#new-thread"
    from_question = client.get("/signup", query_string={"next": question_next}).get_data(as_text=True)
    assert "<h1>Create a free account to join Human Progress Lab</h1>" in from_question
    assert "You chose this open question" not in from_question
    assert "YOU CHOSE THIS OPEN QUESTION" not in from_question
    assert f"Create a free account to post your answer on {call['problem_title']}" in from_question
    assert from_question.count(call["title"]) == 0
    assert "Why join Human Progress Lab" in from_question
    assert "Answer an open question with a sourced note, credited to you." in from_question
    assert "What happens next" in from_question
    assert "After you create your account, we’ll take you back to that problem." in from_question
    assert f'name="next" value="{question_next}"' in from_question
    assert "(Shown next to your name on your notes, so readers know your perspective.)" in from_question
    _assert_no_open_call(from_question, "/signup?next=question")

    from_problem = client.get(
        "/signup", query_string={"next": f"/problems/{call['slug']}"}
    ).get_data(as_text=True)
    assert f"You’re joining to contribute to: {call['problem_title']}" in from_problem
    assert "Create a free account to post your answer on" not in from_problem

    evil = client.get("/signup", query_string={"next": "https://evil.example"}).get_data(as_text=True)
    auth_next = re.findall(r'<input type="hidden" name="next" value="([^"]*)">', evil)
    assert auth_next and auth_next[0] in ("", "/")
    _assert_no_open_call(plain, "/signup")


def test_p0_3_catalog_css_constrains_photos_and_grid_items():
    assert "img.photo" in CSS
    assert "min-width: 0" in CSS
    photo_block = CSS.split("img.photo, .card-thumb img, .thumb img, .shot img, .media-item img {", 1)[1].split("}", 1)[0]
    assert "max-width: 100%" in photo_block
    assert "width: 100%" in photo_block
    assert "display: block" in photo_block
    assert "object-fit: cover" in photo_block
    assert "minmax(0, 1.85fr)" in CSS
    assert "repeat(3, minmax(0, 1fr))" in CSS
    assert ".signup-split" in CSS
    assert "scroll-margin-top" in CSS


def test_p1_1_logged_out_add_post_uses_canonical_slug(db_path):
    client = _seeded(db_path).test_client()
    problem = query(
        db_path,
        "SELECT id, slug FROM problems WHERE slug = 'antimicrobial-resistance'",
    )[0]
    html = client.get(f"/problems/{problem['slug']}").get_data(as_text=True)
    assert 'id="new-thread"' in html
    assert 'name="title"' in html
    assert "Create an account so your note is credited to you." in html
    posted = client.post(
        f"/problems/{problem['slug']}/threads",
        data={"title": "Draft from the problem page", "body": "A note that still needs an account."},
        follow_redirects=False,
    )
    assert posted.status_code == 302
    location = posted.headers["Location"]
    assert "/login" in location
    decoded = unquote(location.replace("&amp;", "&"))
    assert f"/problems/{problem['slug']}" in decoded
    assert "#new-thread" in decoded
    assert f"/problems/{problem['id']}#new-thread" not in decoded
    numeric = client.get(f"/problems/{problem['id']}").get_data(as_text=True)
    assert 'id="new-thread"' in numeric
    numeric_post = client.post(
        f"/problems/{problem['id']}/threads",
        data={"title": "Draft from the numeric page", "body": "A note that still needs an account."},
        follow_redirects=False,
    )
    numeric_next = unquote(numeric_post.headers["Location"].replace("&amp;", "&"))
    assert f"/problems/{problem['slug']}" in numeric_next
    assert f"/problems/{problem['id']}#new-thread" not in numeric_next


def test_p1_2_homepage_funders_card_links_to_partner(db_path):
    html = _seeded(db_path).test_client().get("/").get_data(as_text=True)
    how = html.split("How to use the lab", 1)[1].split("Recently updated problems", 1)[0]
    funders = how.split("Funders", 1)[1]
    assert 'href="/partner"' in funders
    assert "Partner with the lab →" in funders
    researchers = how.split("Researchers", 1)[1].split("Builders", 1)[0]
    builders = how.split("Builders", 1)[1].split("Funders", 1)[0]
    assert "→" in researchers and "→" in builders
    _assert_no_open_call(html, "/")
