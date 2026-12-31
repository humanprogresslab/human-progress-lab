"""Signed-out community posts: show the form, keep the draft, require an account to publish."""
from __future__ import annotations

from urllib.parse import parse_qs, unquote, urlparse

from app import create_app
from app.config import TestConfig
from conftest import query

SLUG = "eliminating-cervical-cancer-through-hpv-vaccination-and-screening"


def _seeded(db_path):
    return create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)


def test_signed_out_visitor_sees_the_composer(db_path):
    client = _seeded(db_path).test_client()
    html = client.get(f"/problems/{SLUG}", query_string={"country": "Nigeria"}).get_data(as_text=True)
    assert 'id="new-thread"' in html
    assert 'name="title"' in html
    assert 'name="body"' in html
    assert "What kind of contribution?" in html
    assert "Create an account so your note is credited to you." in html
    assert "Working on this in Nigeria" in html
    assert "Add a post (log in needed)" not in html
    assert "Log in or create an account to add a community post" not in html


def test_signed_out_submit_keeps_draft_and_does_not_post(db_path):
    client = _seeded(db_path).test_client()
    before = query(db_path, "SELECT COUNT(*) AS c FROM threads")[0]["c"]
    posted = client.post(
        f"/problems/{SLUG}/threads",
        data={
            "thread_type": "working_on_it",
            "title": "Screening outreach in Nigeria",
            "body": "We run a local screening day and want to share the results.",
            "country": "Nigeria",
        },
        follow_redirects=False,
    )
    assert posted.status_code == 302
    location = posted.headers["Location"]
    assert "/login" in location
    nxt = parse_qs(urlparse(location).query)["next"][0]
    assert SLUG in unquote(nxt)
    assert "country=Nigeria" in unquote(nxt)
    assert query(db_path, "SELECT COUNT(*) AS c FROM threads")[0]["c"] == before
    cookie = posted.headers.get("Set-Cookie", "")
    assert "hpl_thread_draft=" in cookie
    restored = client.get(f"/problems/{SLUG}", query_string={"country": "Nigeria"}).get_data(as_text=True)
    assert "Screening outreach in Nigeria" in restored
    assert "We run a local screening day and want to share the results." in restored


def test_draft_survives_signup_and_posts_only_when_signed_in(db_path):
    app = _seeded(db_path)
    client = app.test_client()
    client.post(
        f"/problems/{SLUG}/threads",
        data={
            "thread_type": "working_on_it",
            "title": "Clinic notes from Nigeria",
            "body": "Draft kept through account creation.",
            "country": "Nigeria",
        },
    )
    signed = client.post("/signup", data={
        "email": "mapper@example.org",
        "handle": "mapper",
        "display_name": "Mapper",
        "role_type": "builder",
        "password": "password123",
        "password_confirm": "password123",
        "next": f"/problems/{SLUG}?country=Nigeria#new-thread",
    })
    assert signed.status_code == 302
    html = client.get(f"/problems/{SLUG}", query_string={"country": "Nigeria"}).get_data(as_text=True)
    assert "Clinic notes from Nigeria" in html
    assert "Draft kept through account creation." in html
    posted = client.post(
        f"/problems/{SLUG}/threads",
        data={
            "thread_type": "working_on_it",
            "title": "Clinic notes from Nigeria",
            "body": "Draft kept through account creation.",
            "country": "Nigeria",
        },
    )
    assert posted.status_code == 302
    rows = query(db_path, "SELECT title, body FROM threads WHERE title = ?", ("Clinic notes from Nigeria",))
    assert len(rows) == 1
    assert rows[0]["body"] == "Draft kept through account creation."


def test_invalid_signed_out_submit_stays_on_the_form(db_path):
    client = _seeded(db_path).test_client()
    before = query(db_path, "SELECT COUNT(*) AS c FROM threads")[0]["c"]
    posted = client.post(
        f"/problems/{SLUG}/threads",
        data={"title": "", "body": "", "country": "Nigeria"},
        follow_redirects=False,
    )
    assert posted.status_code == 302
    assert "/login" not in posted.headers["Location"]
    assert SLUG in posted.headers["Location"]
    assert query(db_path, "SELECT COUNT(*) AS c FROM threads")[0]["c"] == before
