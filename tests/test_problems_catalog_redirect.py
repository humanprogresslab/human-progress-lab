"""GET /problems used to 405 because the path was POST-only catalog create."""
from __future__ import annotations

from urllib.parse import parse_qs, urlparse

from app import create_app
from app.config import TestConfig
from conftest import ensure_signed_in, query

CATALOG_SLUG = "antimicrobial-resistance"


def _seeded(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    return app, app.test_client()


def _assert_catalog_redirect(response, *, query=""):
    assert response.status_code == 301
    parsed = urlparse(response.headers["Location"])
    assert parsed.path == "/"
    assert parsed.fragment == "catalog"
    if query:
        assert parse_qs(parsed.query) == parse_qs(query)
        assert parsed.query == query
    else:
        assert parsed.query == ""


def test_homepage_catalog_section_has_anchor(db_path):
    _app, client = _seeded(db_path)
    html = client.get("/").get_data(as_text=True)
    assert 'id="catalog"' in html


def test_get_problems_redirects_to_catalog(db_path):
    _app, client = _seeded(db_path)
    _assert_catalog_redirect(client.get("/problems", follow_redirects=False))


def test_get_problems_slash_redirects_to_catalog(db_path):
    _app, client = _seeded(db_path)
    _assert_catalog_redirect(client.get("/problems/", follow_redirects=False))


def test_get_problems_preserves_query_string(db_path):
    _app, client = _seeded(db_path)
    qs = "domain=Health&page=2"
    _assert_catalog_redirect(
        client.get(f"/problems?{qs}", follow_redirects=False), query=qs
    )
    _assert_catalog_redirect(
        client.get(f"/problems/?{qs}", follow_redirects=False), query=qs
    )


def test_head_problems_redirects_to_catalog(db_path):
    _app, client = _seeded(db_path)
    _assert_catalog_redirect(client.head("/problems", follow_redirects=False))
    _assert_catalog_redirect(client.head("/problems/", follow_redirects=False))


def test_post_problems_still_requires_sign_in(client, db_path):
    response = client.post("/problems", data={"title": "Anon"})
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]
    assert query(db_path, "SELECT COUNT(*) AS c FROM problems")[0]["c"] == 0


def test_post_problems_still_creates_for_curator(client, db_path):
    ensure_signed_in(client)
    response = client.post(
        "/problems",
        data={
            "title": "Redirect host problem",
            "description": "Why it matters.",
            "domain": "Health",
            "status": "Open",
            "priority": "High",
        },
    )
    assert response.status_code == 302
    problem_id = query(db_path, "SELECT id FROM problems WHERE title = ?", ("Redirect host problem",))[0]["id"]
    assert response.headers["Location"].endswith(f"/problems/{problem_id}")


def test_problem_detail_slug_still_ok(db_path):
    _app, client = _seeded(db_path)
    response = client.get(f"/problems/{CATALOG_SLUG}")
    assert response.status_code == 200
    assert CATALOG_SLUG.encode() in response.data or b"Antimicrobial" in response.data
