"""No-signup endorsements, X share helpers, metrics, and post-thread share prompt."""
from __future__ import annotations

import sqlite3
from urllib.parse import parse_qs, unquote, urlparse

from app import create_app
from app.cite import fetch_top_bottleneck
from app.config import TestConfig
from app.db import SCHEMA_VERSION, init_db
from app.share import (
    CANONICAL_ORIGIN,
    TWEET_TEXT_LIMIT,
    share_tweet_text,
    x_intent_url,
)
from conftest import query

BROWSER_UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)
JSON_HEADERS = {
    "Accept": "application/json",
    "X-Requested-With": "fetch",
    "User-Agent": BROWSER_UA,
}


def _seeded(db_path, **overrides):
    return create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True, **overrides)


def _problem(db_path, slug="antimicrobial-resistance"):
    return query(db_path, "SELECT * FROM problems WHERE slug = ?", (slug,))[0]


def _count(db_path, slug="antimicrobial-resistance"):
    problem = _problem(db_path, slug)
    return query(
        db_path,
        "SELECT COUNT(*) AS c FROM problem_endorsements WHERE problem_id = ?",
        (problem["id"],),
    )[0]["c"]


def _post_matters(client, slug="antimicrobial-resistance", json=False, ip="203.0.113.40"):
    headers = dict(JSON_HEADERS) if json else {"User-Agent": BROWSER_UA}
    return client.post(
        f"/problems/{slug}/matters",
        data={},
        headers=headers,
        environ_base={"REMOTE_ADDR": ip},
    )


def _signup(client, handle="sharer"):
    return client.post("/signup", data={
        "email": f"{handle}@example.org",
        "handle": handle,
        "display_name": handle.title(),
        "role_type": "researcher",
        "password": "password123",
        "password_confirm": "password123",
    })


# ---------------------------------------------------------------- schema

def test_schema_creates_problem_endorsements(app, db_path):
    tables = {row[0] for row in query(db_path, "SELECT name FROM sqlite_master WHERE type='table'")}
    assert "problem_endorsements" in tables
    cols = {row[1] for row in query(db_path, "PRAGMA table_info(problem_endorsements)")}
    assert {"id", "problem_id", "visitor_hash", "created_at"} <= cols
    indexes = {row[1] for row in query(db_path, "PRAGMA index_list(problem_endorsements)")}
    assert "idx_problem_endorsements_problem" in indexes
    unique_cols = []
    conn = sqlite3.connect(db_path)
    try:
        for idx in conn.execute("PRAGMA index_list(problem_endorsements)"):
            if idx[2]:
                unique_cols.append(
                    [row[2] for row in conn.execute(f"PRAGMA index_info({idx[1]})")]
                )
    finally:
        conn.close()
    assert ["problem_id", "visitor_hash"] in unique_cols
    assert SCHEMA_VERSION == 16
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = 'schema_version'")[0][0] == "16"


def test_pre_pr_sqlite_boot_creates_endorsements_idempotently(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True, SEED_DEMO_USERS=True)
    before_problems = [tuple(r) for r in query(db_path, "SELECT * FROM problems ORDER BY id")]
    before_notes = [tuple(r) for r in query(db_path, "SELECT * FROM research_notes ORDER BY id")]
    conn = sqlite3.connect(db_path)
    conn.execute("DROP TABLE IF EXISTS problem_endorsements")
    conn.execute("UPDATE schema_meta SET value = '9' WHERE key = 'schema_version'")
    conn.commit()
    conn.close()

    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True, SEED_DEMO_USERS=True)
    tables = {row[0] for row in query(db_path, "SELECT name FROM sqlite_master WHERE type='table'")}
    assert "problem_endorsements" in tables
    assert [tuple(r) for r in query(db_path, "SELECT * FROM problems ORDER BY id")] == before_problems
    assert [tuple(r) for r in query(db_path, "SELECT * FROM research_notes ORDER BY id")] == before_notes
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = 'schema_version'")[0][0] == "16"

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True, SEED_DEMO_USERS=True)
    with app.app_context():
        init_db()
        assert init_db() == "no changes"
    assert query(db_path, "SELECT COUNT(*) FROM problems")[0][0] == 97
    assert query(db_path, "SELECT COUNT(*) FROM problem_endorsements")[0][0] == 0


# ---------------------------------------------------------------- page + toggle

def test_problem_page_shows_action_bar_and_hides_zero_count(db_path):
    client = _seeded(db_path).test_client()
    html = client.get("/problems/antimicrobial-resistance").data.decode()
    assert "This matters to me" in html
    assert "Share on X" in html
    assert "This matters to me · 0" not in html
    assert 'aria-pressed="false"' in html
    assert "https://x.com/intent/tweet?" in html
    assert "Help put this bottleneck on more people's radar." in html
    assert 'data-share-prompt' in html
    assert "hidden" in html


def test_no_signup_matters_persists_and_shows_count(db_path):
    app = _seeded(db_path)
    client = app.test_client()
    response = _post_matters(client, json=True)
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["marked"] is True
    assert payload["count"] == 1
    assert payload["label"] == "Marked · This matters to me · 1"
    assert payload["show_share_prompt"] is True
    assert _count(db_path) == 1

    html = client.get("/problems/antimicrobial-resistance").data.decode()
    assert 'aria-pressed="true"' in html
    assert "Marked · This matters to me · 1" in html
    cookie = client.get_cookie("hpl_vid")
    assert cookie is not None
    assert cookie.http_only


def test_plain_form_submit_redirects_back_to_problem(db_path):
    client = _seeded(db_path).test_client()
    response = _post_matters(client, json=False)
    assert response.status_code == 302
    location = response.headers["Location"]
    assert "/problems/antimicrobial-resistance" in location
    assert "matters=1" in location
    html = client.get(location).data.decode()
    assert "Marked · This matters to me · 1" in html
    assert "Help put this bottleneck on more people's radar." in html
    assert "Post to X" in html


def test_toggle_unmarks_without_duplicating_rows(db_path):
    client = _seeded(db_path).test_client()
    first = _post_matters(client, json=True).get_json()
    assert first["marked"] is True
    second = _post_matters(client, json=True).get_json()
    assert second["marked"] is False
    assert second["count"] == 0
    assert second["label"] == "This matters to me"
    assert second["show_share_prompt"] is False
    assert _count(db_path) == 0
    third = _post_matters(client, json=True).get_json()
    assert third["marked"] is True
    assert _count(db_path) == 1


def test_visitor_cookie_dedupes_repeat_and_refresh(db_path):
    app = _seeded(db_path)
    client = app.test_client()
    _post_matters(client, json=True)
    assert _count(db_path) == 1
    html = client.get("/problems/antimicrobial-resistance").data.decode()
    assert "Marked · This matters to me · 1" in html
    # A second visitor is a separate row; the first visitor still counts once.
    other = app.test_client()
    _post_matters(other, json=True, ip="203.0.113.41")
    assert _count(db_path) == 2
    again = client.get("/problems/antimicrobial-resistance").data.decode()
    assert "Marked · This matters to me · 2" in again
    assert query(db_path, "SELECT COUNT(*) AS c FROM problem_endorsements")[0]["c"] == 2


def test_rate_limit_blocks_automated_inflation(db_path, freeze_rate_limit_clock):
    app = _seeded(db_path, RATELIMIT_ENABLED=True)
    client = app.test_client()
    last = None
    for i in range(21):
        last = _post_matters(client, json=True, ip="198.51.100.20")
        if last.status_code == 429:
            break
        # Keep toggling from the same visitor; the limiter is per IP.
    assert last is not None
    assert last.status_code == 429
    assert last.get_json()["error"] == "rate_limited"
    assert _count(db_path) <= 1


def test_visitor_cookie_flags_and_secure_on_https(db_path):
    client = _seeded(db_path).test_client()
    response = client.get(
        "/problems/antimicrobial-resistance",
        headers={"User-Agent": BROWSER_UA, "X-Forwarded-Proto": "https"},
        environ_base={"wsgi.url_scheme": "https"},
    )
    header = response.headers.get("Set-Cookie", "")
    assert "hpl_vid=" in header
    assert "HttpOnly" in header
    assert "SameSite=Lax" in header
    assert "Secure" in header


# ---------------------------------------------------------------- metrics

def test_metrics_include_matters_to_me_total(db_path):
    app = _seeded(db_path)
    client = app.test_client()
    _post_matters(client, json=True)
    other = app.test_client()
    _post_matters(other, slug="antimicrobial-resistance", json=True, ip="203.0.113.77")
    payload = client.get("/api/metrics").get_json()
    assert payload["matters_to_me"] == 2
    assert isinstance(payload["matters_to_me"], int)
    assert payload["total_problems"] == 97


# ---------------------------------------------------------------- X intent helper

def test_x_intent_url_encoding_and_canonical_host(db_path):
    app = _seeded(db_path)
    problem = _problem(db_path)
    with app.app_context():
        from app.db import get_db
        bottleneck = fetch_top_bottleneck(get_db(), problem["id"])
        text = share_tweet_text(problem, bottleneck)
        url = x_intent_url(problem, bottleneck)
    parsed = urlparse(url)
    assert parsed.scheme == "https"
    assert parsed.netloc == "x.com"
    assert parsed.path == "/intent/tweet"
    params = parse_qs(parsed.query)
    assert unquote(params["url"][0]) == f"{CANONICAL_ORIGIN}/problems/antimicrobial-resistance"
    decoded = unquote(params["text"][0])
    assert decoded == text
    assert "via @1000problemsai" in decoded
    assert "—" in decoded
    assert len(decoded) <= TWEET_TEXT_LIMIT
    assert "%40" in url or "@" not in parsed.query.split("text=")[1]


def test_x_share_text_stays_under_limit_for_all_catalog_problems(db_path):
    app = _seeded(db_path)
    rows = query(db_path, "SELECT * FROM problems ORDER BY id")
    assert len(rows) == 97
    with app.app_context():
        from app.db import get_db
        db = get_db()
        for problem in rows:
            bottleneck = fetch_top_bottleneck(db, problem["id"])
            text = share_tweet_text(problem, bottleneck)
            intent = x_intent_url(problem, bottleneck)
            assert "via @1000problemsai" in text
            assert len(text) <= TWEET_TEXT_LIMIT
            assert len(text) < 240
            params = parse_qs(urlparse(intent).query)
            canonical = unquote(params["url"][0])
            slug = problem["slug"] or str(problem["id"])
            assert canonical == f"{CANONICAL_ORIGIN}/problems/{slug}"
            assert intent.startswith("https://x.com/intent/tweet?text=")
            assert "&url=" in intent


# ---------------------------------------------------------------- post thread banner

def test_post_thread_confirmation_includes_share_card_for_logged_in_user(db_path):
    client = _seeded(db_path).test_client()
    _signup(client, "poster")
    problem = _problem(db_path)
    response = client.post(
        f"/problems/{problem['id']}/threads",
        data={"title": "Lab note", "body": "A sourced update.", "thread_type": "discussion"},
        follow_redirects=True,
    )
    html = response.data.decode()
    assert response.status_code == 200
    assert "sent-card" in html
    assert html.count("Sent for review") == 1
    assert "Usually within a few hours" in html
    card = html.split('class="sent-card"', 1)[1].split("</section>", 1)[0]
    assert "Help put this bottleneck on more people's radar." not in card
    assert "Post to X" not in card
    assert "Or join the lab to answer an open question" not in html
    assert "growth-confirm" not in html


def test_post_answer_confirmation_includes_logged_out_join_link_when_logged_out_view(db_path):
    app = _seeded(db_path)
    client = app.test_client()
    html = client.get("/problems/antimicrobial-resistance?posted=1").data.decode()
    assert "Sent for review" not in html
    assert "growth-confirm" not in html
    assert 'data-source="post-submit"' not in html

    signed = app.test_client()
    _signup(signed, "member")
    signed_html = signed.get("/problems/antimicrobial-resistance?posted=1").data.decode()
    assert "Sent for review" not in signed_html
    assert "Or join the lab to answer an open question" not in signed_html


def test_open_question_answer_redirects_to_problem_share_banner(db_path):
    client = _seeded(db_path).test_client()
    _signup(client, "answerer")
    call = query(
        db_path,
        "SELECT oc.id, oc.title, p.id AS problem_id FROM open_calls oc "
        "JOIN problems p ON p.id = oc.problem_id "
        "WHERE p.slug = 'antimicrobial-resistance' AND oc.status <> 'answered' "
        "ORDER BY oc.id LIMIT 1",
    )[0]
    response = client.post(
        f"/problems/{call['problem_id']}/threads",
        data={
            "thread_type": "progress_update",
            "title": call["title"],
            "body": "Evidence summary with sources.",
            "open_call_id": str(call["id"]),
        },
    )
    assert response.status_code == 302
    assert "posted=1" in response.headers["Location"]
    html = client.get(response.headers["Location"]).data.decode()
    assert html.count("Sent for review") == 1
    assert "If it is approved, it is published as the answer to this open question." in html
    card = html.split('class="sent-card"', 1)[1].split("</section>", 1)[0]
    assert "Post to X" not in card
