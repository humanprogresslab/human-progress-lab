"""Open roles pilot: adapters, filters, cache, signup, redirects, and metrics."""
from __future__ import annotations

import json
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app import create_app
from app.config import TestConfig
from app.db import SCHEMA_VERSION, init_db
from app.open_roles import (
    fetch_source_jobs,
    parse_ashby,
    parse_greenhouse,
    parse_lever,
    posting_url_allowed,
    role_matches_filters,
)
from app.open_roles_seed import (
    DEFAULT_EXCLUDE_KEYWORDS,
    FORM_ENERGY_BOARD_URL,
    FORM_ENERGY_LEGACY_BOARD_URL,
    LEGACY_EXCLUDE_KEYWORDS_8449A07,
    LEGACY_EXCLUDE_KEYWORDS_V2,
    PILOT_PAGES,
    PILOT_SLUGS,
    filters_json_for,
)
from conftest import query

FIXTURES = Path(__file__).with_name("fixtures") / "open_roles"
BROWSER_UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)
PILOT_SLUG = "long-duration-energy-storage"
NON_PILOT_SLUG = "antimicrobial-resistance"
FUSION_SLUG = "demonstrating-net-energy-fusion-power-for-clean-firm-electricity"
RECYCLE_SLUG = "recovering-critical-battery-minerals-through-large-scale-battery-recycling"


def _load(name):
    return json.loads((FIXTURES / name).read_text())


def _app(db_path, **overrides):
    values = {"SEED_SAMPLE_DATA": True, "SEED_DEMO_USERS": True}
    values.update(overrides)
    return create_app(TestConfig, DATABASE=str(db_path), **values)


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _hours_ago(hours):
    return (datetime.now(timezone.utc) - timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _source(db_path, token):
    return query(db_path, "SELECT * FROM opportunity_sources WHERE token = ?", (token,))[0]


def _problem_id(db_path, slug):
    return query(db_path, "SELECT id FROM problems WHERE slug = ?", (slug,))[0]["id"]


def _insert_role(db_path, token, external_id, title, url, location="Remote", published=None, status="open"):
    source = _source(db_path, token)
    now = _now()
    conn = sqlite3.connect(db_path)
    conn.execute(
        "INSERT INTO opportunities (source_id, external_id, opportunity_type, title, organization, "
        "location, url, department, published_at, first_seen_at, last_seen_at, status, extra_json) "
        "VALUES (?, ?, 'role', ?, ?, ?, ?, '', ?, ?, ?, ?, '{}')",
        (source["id"], external_id, title, source["organization"], location, url, published or now, now, now, status),
    )
    conn.execute(
        "UPDATE opportunity_sources SET last_success_at = ?, last_error = NULL WHERE id = ?",
        (now, source["id"]),
    )
    conn.commit()
    conn.close()
    return query(db_path, "SELECT id FROM opportunities WHERE source_id = ? AND external_id = ?", (source["id"], external_id))[0]["id"]


def _mark_success(db_path, token, when=None):
    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE opportunity_sources SET last_success_at = ?, last_error = NULL WHERE token = ?",
        (when or _now(), token),
    )
    conn.commit()
    conn.close()


def test_schema_includes_opportunity_tables(db_path):
    _app(db_path)
    tables = {row[0] for row in query(db_path, "SELECT name FROM sqlite_master WHERE type='table'")}
    assert {
        "opportunity_sources",
        "problem_opportunity_sources",
        "opportunities",
        "opportunity_subscriptions",
        "opportunity_metrics",
    } <= tables
    assert SCHEMA_VERSION == 15
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = 'schema_version'")[0][0] == "15"
    maps = query(db_path, "SELECT COUNT(*) AS c FROM problem_opportunity_sources WHERE enabled = 1")[0]["c"]
    assert maps == 15
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = 'open_roles_seed_v1'")[0][0] == "done"
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = 'open_roles_defaults_v2'")[0][0] == "done"
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = 'open_roles_filters_v3'")[0][0] == "done"
    slugs = {
        row["slug"]
        for row in query(
            db_path,
            "SELECT DISTINCT p.slug FROM problem_opportunity_sources m "
            "JOIN problems p ON p.id = m.problem_id WHERE m.enabled = 1",
        )
    }
    assert slugs == set(PILOT_SLUGS)
    assert "spacex" not in {row["token"] for row in query(db_path, "SELECT token FROM opportunity_sources")}


def test_migration_preserves_problem_updated_at(db_path):
    _app(db_path)
    before = [tuple(r) for r in query(db_path, "SELECT id, updated_at FROM problems ORDER BY id")]
    conn = sqlite3.connect(db_path)
    conn.execute("DROP TABLE IF EXISTS opportunity_metrics")
    conn.execute("DROP TABLE IF EXISTS opportunity_subscriptions")
    conn.execute("DROP TABLE IF EXISTS opportunities")
    conn.execute("DROP TABLE IF EXISTS problem_opportunity_sources")
    conn.execute("DROP TABLE IF EXISTS opportunity_sources")
    conn.execute(
        "DELETE FROM schema_meta WHERE key IN "
        "('open_roles_seed_v1', 'open_roles_defaults_v2', 'open_roles_filters_v3')"
    )
    conn.execute("UPDATE schema_meta SET value = '11' WHERE key = 'schema_version'")
    conn.commit()
    conn.close()
    app = _app(db_path)
    with app.app_context():
        init_db()
    after = [tuple(r) for r in query(db_path, "SELECT id, updated_at FROM problems ORDER BY id")]
    assert after == before
    assert query(db_path, "SELECT COUNT(*) AS c FROM problem_opportunity_sources")[0]["c"] == 15


def test_parse_greenhouse_lever_ashby_fixtures():
    greenhouse = parse_greenhouse(_load("greenhouse_jobs.json"))
    assert [job["title"] for job in greenhouse] == [
        "Chemical Design Engineer, Recycling",
        "Staff Recruiter",
        "Senior Electrical Engineer, Energy Storage",
        "General Application",
    ]
    lever = parse_lever(_load("lever_page1.json") + _load("lever_page2.json"))
    assert [job["external_id"] for job in lever] == ["lever-1", "lever-2", "lever-3"]
    ashby = parse_ashby(_load("ashby_jobs.json"))
    assert [job["title"] for job in ashby] == [
        "Senior Manufacturing Engineer",
        "Don't see the job you're looking for?",
        "Senior Electrochemical Test Engineer",
    ]
    assert all(job["title"] != "Hidden Role" for job in ashby)


def test_lever_pagination_and_inactive_greenhouse_board():
    pages = {
        0: [{"id": f"id-{i}", "text": f"Role {i}", "hostedUrl": f"https://jobs.lever.co/grailbio/id-{i}", "categories": {}} for i in range(100)],
        100: _load("lever_page2.json"),
    }

    def lever_fetch(url):
        if "skip=100" in url:
            return pages[100]
        return pages[0]

    jobs = fetch_source_jobs("lever", "grailbio", fetcher=lever_fetch)
    assert len(jobs) == 101

    def inactive_fetch(url):
        if url.endswith("/redwoodmaterials"):
            return _load("greenhouse_inactive_board.json")
        return _load("greenhouse_jobs.json")

    try:
        fetch_source_jobs("greenhouse", "redwoodmaterials", fetcher=inactive_fetch)
        raised = False
    except RuntimeError as exc:
        raised = "inactive" in str(exc)
    assert raised


def test_relevance_filters_exclusions_win_and_inclusions():
    recycling = {
        "include_keywords": ["recycl"],
        "exclude_keywords": list(DEFAULT_EXCLUDE_KEYWORDS),
    }
    assert role_matches_filters({"title": "Chemical Design Engineer, Recycling", "department": ""}, recycling)
    assert not role_matches_filters({"title": "Senior Electrical Engineer, Energy Storage", "department": ""}, recycling)
    assert not role_matches_filters({"title": "Recycling Sales Lead", "department": ""}, recycling)
    focused = {"include_keywords": [], "exclude_keywords": list(DEFAULT_EXCLUDE_KEYWORDS)}
    assert role_matches_filters({"title": "Senior Manufacturing Engineer", "department": ""}, focused)
    assert not role_matches_filters({"title": "Staff Recruiter", "department": ""}, focused)
    planet = {
        "include_keywords": ["methane", "geospatial", "spacecraft"],
        "exclude_keywords": list(DEFAULT_EXCLUDE_KEYWORDS),
    }
    assert role_matches_filters({"title": "Spacecraft Propulsion Engineer", "department": ""}, planet)
    assert not role_matches_filters({"title": "Account Executive, Texas", "department": ""}, planet)


def test_pilot_page_shows_top_five_and_see_all(db_path):
    app = _app(db_path)
    client = app.test_client()
    for i in range(1, 7):
        _insert_role(
            db_path,
            "formenergy",
            f"role-{i}",
            f"Manufacturing Engineer {i}",
            f"https://jobs.ashbyhq.com/formenergy/role-{i}",
            published=f"2026-12-{10+i:02d}T00:00:00Z",
        )
    html = client.get(f"/problems/{PILOT_SLUG}").get_data(as_text=True)
    assert 'id="open-roles"' in html
    assert html.count('class="opportunity-title"') == 5
    assert "See all jobs at Form Energy" in html
    assert "See all 6 roles" not in html
    assert "https://formenergy.com/careers/open-jobs/" in html
    assert 'id="roles-signup-copy">Sign up for occasional updates from Human Progress Lab, including new roles. You\'ll finish subscribing on Substack. See <a href="/privacy">Privacy</a>.</p>' in html
    assert 'aria-labelledby="roles-signup-copy"' in html
    assert "Get occasional updates" not in html
    assert "Sign up" in html
    assert "We'll email you" not in html
    assert "we'll email you" not in html
    assert "weekly" not in html.lower()
    assert "/privacy" in html
    csp = client.get(f"/problems/{PILOT_SLUG}").headers["Content-Security-Policy"]
    home_csp = client.get("/").headers["Content-Security-Policy"]
    assert csp == home_csp
    assert "greenhouse.io" not in csp
    assert "ashbyhq.com" not in csp
    assert "lever.co" not in csp


def test_fusion_page_mixes_two_orgs(db_path):
    app = _app(db_path)
    client = app.test_client()
    _insert_role(db_path, "cfsenergy", "cfs-1", "Controls Engineer", "https://jobs.lever.co/cfsenergy/cfs-1")
    _insert_role(db_path, "helion", "helion-1", "Senior Electrical Engineer", "https://jobs.ashbyhq.com/helion/helion-1")
    html = client.get(f"/problems/{FUSION_SLUG}").get_data(as_text=True)
    assert "Commonwealth Fusion Systems" in html
    assert "Helion" in html
    assert "Controls Engineer" in html
    assert "Senior Electrical Engineer" in html


def test_box_hidden_when_no_relevant_roles(db_path):
    app = _app(db_path)
    client = app.test_client()
    _insert_role(
        db_path,
        "redwoodmaterials",
        "rw-1",
        "Senior Electrical Engineer, Energy Storage",
        "https://job-boards.greenhouse.io/redwoodmaterials/jobs/1",
    )
    html = client.get(f"/problems/{RECYCLE_SLUG}").get_data(as_text=True)
    assert 'id="open-roles"' not in html
    assert "Sign up for occasional updates from Human Progress Lab" not in html


def test_stale_cache_older_than_48_hours_is_hidden(db_path):
    app = _app(db_path)
    client = app.test_client()
    _insert_role(
        db_path,
        "formenergy",
        "old-1",
        "Senior Manufacturing Engineer",
        "https://jobs.ashbyhq.com/formenergy/old-1",
    )
    _mark_success(db_path, "formenergy", _hours_ago(49))
    html = client.get(f"/problems/{PILOT_SLUG}").get_data(as_text=True)
    assert 'id="open-roles"' not in html


def test_fetch_failure_keeps_fresh_cache(db_path, monkeypatch):
    app = _app(db_path, OPEN_ROLES_FETCH=True)
    client = app.test_client()
    _insert_role(
        db_path,
        "formenergy",
        "keep-1",
        "Senior Manufacturing Engineer",
        "https://jobs.ashbyhq.com/formenergy/keep-1",
    )
    _mark_success(db_path, "formenergy", _hours_ago(13))

    def boom(*_args, **_kwargs):
        raise RuntimeError("network down")

    monkeypatch.setattr("app.open_roles.fetch_source_jobs", boom)
    html = client.get(f"/problems/{PILOT_SLUG}").get_data(as_text=True)
    assert "Senior Manufacturing Engineer" in html
    err = query(db_path, "SELECT last_error FROM opportunity_sources WHERE token = 'formenergy'")[0]["last_error"]
    assert err


def test_refresh_closes_missing_roles(db_path):
    app = _app(db_path)
    _insert_role(db_path, "formenergy", "stay", "Stay Role", "https://jobs.ashbyhq.com/formenergy/stay")
    _insert_role(db_path, "formenergy", "gone", "Gone Role", "https://jobs.ashbyhq.com/formenergy/gone")

    def fetcher(url):
        return {
            "jobs": [{
                "id": "stay",
                "title": "Stay Role",
                "jobUrl": "https://jobs.ashbyhq.com/formenergy/stay",
                "location": "Remote",
                "isListed": True,
            }]
        }

    with app.app_context():
        from app.db import get_db
        from app.open_roles import refresh_source
        db = get_db()
        source = db.execute("SELECT * FROM opportunity_sources WHERE token = 'formenergy'").fetchone()
        refresh_source(db, source, fetcher=fetcher)
    statuses = {
        row["external_id"]: row["status"]
        for row in query(db_path, "SELECT external_id, status FROM opportunities")
    }
    assert statuses["stay"] == "open"
    assert statuses["gone"] == "closed"


def test_non_pilot_pages_are_unchanged(db_path):
    app = _app(db_path)
    client = app.test_client()
    html = client.get(f"/problems/{NON_PILOT_SLUG}").get_data(as_text=True)
    assert 'id="open-roles"' not in html
    assert "Sign up for occasional updates from Human Progress Lab" not in html
    assert "Existing work" in html


def test_mapping_orgs_are_named_on_problem_pages(db_path):
    app = _app(db_path)
    client = app.test_client()
    rows = query(
        db_path,
        "SELECT p.slug, s.organization FROM problem_opportunity_sources m "
        "JOIN problems p ON p.id = m.problem_id "
        "JOIN opportunity_sources s ON s.id = m.source_id WHERE m.enabled = 1",
    )
    for row in rows:
        html = client.get(f"/problems/{row['slug']}").get_data(as_text=True)
        needle = row["organization"].replace(" Energy", "")
        assert row["organization"] in html or needle in html, row


def test_signup_validation_dedupe_csrf_and_rate_limit(db_path, freeze_rate_limit_clock):
    app = _app(db_path, CSRF_ENABLED=True, RATELIMIT_ENABLED=True)
    client = app.test_client()
    _insert_role(db_path, "formenergy", "s1", "Senior Manufacturing Engineer", "https://jobs.ashbyhq.com/formenergy/s1")
    page = client.get(f"/problems/{PILOT_SLUG}").get_data(as_text=True)
    token = page.split('name="csrf_token" value="', 1)[1].split('"', 1)[0]
    bad = client.post(
        f"/problems/{PILOT_SLUG}/roles/subscribe",
        data={"csrf_token": token, "email": "not-an-email"},
        follow_redirects=True,
    )
    assert b"Enter a valid email address." in bad.data
    missing = client.post(f"/problems/{PILOT_SLUG}/roles/subscribe", data={"email": "ok@example.org"})
    assert missing.status_code == 400
    first = client.post(
        f"/problems/{PILOT_SLUG}/roles/subscribe",
        data={"csrf_token": token, "email": "Reader@Example.org"},
    )
    assert first.status_code == 303
    thanks = client.get(first.headers["Location"])
    assert thanks.status_code == 200
    assert b"Subscribe on Substack" in thanks.data
    assert b"Thanks! One more step: subscribe on Substack to get updates." in thanks.data
    assert b"We'll email you" not in thanks.data
    assert b"we'll email you" not in thanks.data
    assert b"weekly" not in thanks.data.lower()
    assert b"humanprogresslab.substack.com" in thanks.data
    again = client.post(
        f"/problems/{PILOT_SLUG}/roles/subscribe",
        data={"csrf_token": token, "email": "reader@example.org"},
    )
    assert again.status_code == 303
    rows = query(db_path, "SELECT email, problem_id FROM opportunity_subscriptions")
    assert len(rows) == 1
    assert rows[0]["email"] == "reader@example.org"
    for i in range(6):
        client.post(
            f"/problems/{PILOT_SLUG}/roles/subscribe",
            data={"csrf_token": token, "email": f"user{i}@example.org"},
        )
    limited = client.post(
        f"/problems/{PILOT_SLUG}/roles/subscribe",
        data={"csrf_token": token, "email": "late@example.org"},
    )
    assert limited.status_code == 429


def test_bot_and_prefetch_role_signups_are_ignored(db_path):
    app = _app(db_path)
    client = app.test_client()
    _insert_role(db_path, "formenergy", "bot-1", "Senior Manufacturing Engineer", "https://jobs.ashbyhq.com/formenergy/bot-1")
    for headers in (
        {"User-Agent": "curl/8.0"},
        {"User-Agent": "python-requests/2.32.0"},
        {"User-Agent": BROWSER_UA, "Purpose": "prefetch"},
        {"User-Agent": BROWSER_UA, "Sec-Purpose": "prefetch"},
    ):
        response = client.post(
            f"/problems/{PILOT_SLUG}/roles/subscribe",
            data={"email": "bot-roles@example.org"},
            headers=headers,
        )
        assert response.status_code == 303
    assert query(db_path, "SELECT COUNT(*) AS c FROM opportunity_subscriptions")[0]["c"] == 0
    metrics = client.get("/api/metrics").get_json()["open_roles_pilot"]
    assert metrics["signups"] == 0
    ok = client.post(
        f"/problems/{PILOT_SLUG}/roles/subscribe",
        data={"email": "reader-roles@example.org"},
        headers={"User-Agent": BROWSER_UA},
    )
    assert ok.status_code == 303
    assert query(db_path, "SELECT COUNT(*) AS c FROM opportunity_subscriptions")[0]["c"] == 1


REAL_BROWSER_UAS = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (Linux; Android 11; CUBOT KINGKONG 5) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/96.0.4664.104 Mobile Safari/537.36",
    "Mozilla/5.0 (Linux; Android 13; SAMSUNG SM-S911B) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/23.0 Chrome/115.0.0.0 Mobile Safari/537.36",
)
NAMED_BOT_UAS = (
    "Mozilla/5.0 (compatible; Googlebot/2.1)",
    "bingbot/2.0",
    "AhrefsBot/7.0",
    "facebookexternalhit/1.1",
    "Twitterbot/1.0",
    "Slackbot-LinkExpanding",
    "curl/8.0",
    "python-requests/2.32.0",
    "wget/1.21",
)


def test_real_browser_role_signups_are_stored_and_bots_are_not(db_path):
    app = _app(db_path)
    client = app.test_client()
    _insert_role(db_path, "formenergy", "ua-1", "Senior Manufacturing Engineer", "https://jobs.ashbyhq.com/formenergy/ua-1")
    for index, ua in enumerate(REAL_BROWSER_UAS):
        response = client.post(
            f"/problems/{PILOT_SLUG}/roles/subscribe",
            data={"email": f"roles{index}@example.org"},
            headers={"User-Agent": ua},
        )
        assert response.status_code == 303
        assert "/roles/thanks" in response.headers["Location"]
    stored = {row["email"] for row in query(db_path, "SELECT email FROM opportunity_subscriptions")}
    assert stored == {f"roles{index}@example.org" for index in range(len(REAL_BROWSER_UAS))}

    for ua in NAMED_BOT_UAS:
        response = client.post(
            f"/problems/{PILOT_SLUG}/roles/subscribe",
            data={"email": "bot-roles-ua@example.org"},
            headers={"User-Agent": ua},
        )
        assert response.status_code == 303
    missing = client.post(
        f"/problems/{PILOT_SLUG}/roles/subscribe",
        data={"email": "missing-roles-ua@example.org"},
        headers={"User-Agent": ""},
    )
    assert missing.status_code == 303
    stored = {row["email"] for row in query(db_path, "SELECT email FROM opportunity_subscriptions")}
    assert "bot-roles-ua@example.org" not in stored
    assert "missing-roles-ua@example.org" not in stored
    metrics = client.get("/api/metrics").get_json()["open_roles_pilot"]
    assert metrics["signups"] == len(REAL_BROWSER_UAS)


def test_go_redirect_counts_click_and_rejects_open_redirect(db_path):
    app = _app(db_path)
    client = app.test_client()
    role_id = _insert_role(
        db_path,
        "formenergy",
        "go-1",
        "Senior Manufacturing Engineer",
        "https://jobs.ashbyhq.com/formenergy/go-1",
    )
    response = client.get(
        f"/go/role/{role_id}?problem={PILOT_SLUG}",
        headers={"User-Agent": BROWSER_UA},
        follow_redirects=False,
    )
    assert response.status_code == 302
    assert response.headers["Location"] == "https://jobs.ashbyhq.com/formenergy/go-1"
    assert response.headers["Cache-Control"] == "no-store"
    clicks = query(
        db_path,
        "SELECT SUM(count) AS c FROM opportunity_metrics WHERE event = 'role_click'",
    )[0]["c"]
    assert clicks == 1
    unknown = client.get("/go/role/999999?problem=" + PILOT_SLUG, headers={"User-Agent": BROWSER_UA})
    assert unknown.status_code == 404
    mismatch = client.get(
        f"/go/role/{role_id}?problem={NON_PILOT_SLUG}",
        headers={"User-Agent": BROWSER_UA},
    )
    assert mismatch.status_code == 404
    conn = sqlite3.connect(db_path)
    conn.execute("UPDATE opportunities SET url = ? WHERE id = ?", ("https://evil.example/phish", role_id))
    conn.commit()
    conn.close()
    blocked = client.get(
        f"/go/role/{role_id}?problem={PILOT_SLUG}&url=https://evil.example",
        headers={"User-Agent": BROWSER_UA},
    )
    assert blocked.status_code == 404
    assert not posting_url_allowed("https://evil.example/phish")
    assert not posting_url_allowed("http://jobs.ashbyhq.com/formenergy/go-1")


def test_metrics_include_open_roles_pilot(db_path):
    app = _app(db_path)
    client = app.test_client()
    role_id = _insert_role(
        db_path,
        "formenergy",
        "m1",
        "Senior Manufacturing Engineer",
        "https://jobs.ashbyhq.com/formenergy/m1",
    )
    client.get(f"/problems/{PILOT_SLUG}", headers={"User-Agent": BROWSER_UA})
    client.get(f"/go/role/{role_id}?problem={PILOT_SLUG}", headers={"User-Agent": BROWSER_UA})
    client.post(f"/problems/{PILOT_SLUG}/roles/subscribe", data={"email": "metrics@example.org"})
    client.get(f"/go/substack?problem={PILOT_SLUG}", headers={"User-Agent": BROWSER_UA})
    payload = client.get("/api/metrics").get_json()
    pilot = payload["open_roles_pilot"]
    assert pilot["page_views"] >= 1
    assert pilot["role_clicks"] >= 1
    assert pilot["signups"] >= 1
    assert pilot["substack_clicks"] >= 1
    assert pilot["click_rate"] > 0
    page = next(item for item in pilot["pages"] if item["slug"] == PILOT_SLUG)
    assert page["page_views"] >= 1
    assert page["role_clicks"] >= 1
    assert len(pilot["pages"]) == 12


def test_csp_unchanged_on_pilot_and_thanks(db_path):
    app = _app(db_path)
    client = app.test_client()
    _insert_role(db_path, "formenergy", "c1", "Senior Manufacturing Engineer", "https://jobs.ashbyhq.com/formenergy/c1")
    baseline = client.get("/").headers["Content-Security-Policy"]
    assert client.get(f"/problems/{PILOT_SLUG}").headers["Content-Security-Policy"] == baseline
    thanks = client.get(f"/problems/{PILOT_SLUG}/roles/thanks")
    assert thanks.headers["Content-Security-Policy"] == baseline


def test_off_topic_titles_are_excluded():
    focused = {"include_keywords": [], "exclude_keywords": list(DEFAULT_EXCLUDE_KEYWORDS)}
    titles = [
        "Talent Acquisition Coordinator",
        "Administrative Assistant, Nuclear QA",
        "Tax Planning Manager",
        "Sr Mgr Indirect & Technology Tax",
        "People Operations & Mobility Specialist",
        "Purchasing Operations Associate",
        "Senior Buyer",
        "Contract Administrator",
        "Senior Contract Specialist",
    ]
    for title in titles:
        assert not role_matches_filters({"title": title, "department": ""}, focused), title
    assert role_matches_filters({"title": "Senior Manufacturing Engineer", "department": ""}, focused)
    assert role_matches_filters({"title": "Controls Engineer", "department": "Hardware"}, focused)
    for title in (
        "Contract Manufacturing Engineer",
        "Manufacturing Engineer - Contract",
        "Machinist - Contract",
        "Senior Quality Engineer - Purchased Hardware",
        "Sorter Operator",
        "Production Operator",
        "Machinist",
        "Facilities Engineer",
        "Plant Operations Manager (Jet Fuel Plant)",
        "Field Mechanical Engineer - Assembly",
    ):
        assert role_matches_filters({"title": title, "department": ""}, focused), title


def test_cpo_corporate_titles_are_excluded():
    focused = {"include_keywords": [], "exclude_keywords": list(DEFAULT_EXCLUDE_KEYWORDS)}
    titles = [
        "Director of Customer Success",
        "Software Engineer, Enterprise Applications",
        "Senior Director, Origination",
        "Technical Customer Success Manager",
        "Manager, Technical Support",
        "Senior Manager, Facilities Operations",
        "Director, Global Supply Chain",
        "Director, Global Supply Chain & Strategic Sourcing",
        "Chief of Staff, Operations",
        "VP, People",
        "Head of People",
        "People Operations & Mobility Specialist",
        "Principal People Business Partner",
    ]
    for title in titles:
        assert not role_matches_filters({"title": title, "department": ""}, focused), title


def test_mission_engineering_and_operator_titles_stay_listed():
    focused = {"include_keywords": [], "exclude_keywords": list(DEFAULT_EXCLUDE_KEYWORDS)}
    titles = (
        "Supply Chain Engineer",
        "Supply Chain Data Scientist",
        "Procurement Engineer",
        "Support Engineer",
        "Engineering Support Manager",
        "Business Systems Analyst",
        "Facilities Engineer",
        "Facilities Mechanical Engineer",
        "Field Support Technician",
        "Sourcing Engineer",
        "Contract Manufacturing Engineer",
        "Manufacturing Engineer - Contract",
        "Machinist - Contract",
        "Senior Quality Engineer - Purchased Hardware",
        "Sorter Operator",
        "Production Operator",
        "Maintenance Mechanic Technician",
        "Machinist",
        "Controls Engineer",
        "Plant Operations Manager (Jet Fuel Plant)",
        "Field Mechanical Engineer - Assembly",
    )
    for title in titles:
        assert role_matches_filters({"title": title, "department": ""}, focused), title
    assert "procurement" not in DEFAULT_EXCLUDE_KEYWORDS
    assert "supply chain" not in DEFAULT_EXCLUDE_KEYWORDS
    assert "support" not in DEFAULT_EXCLUDE_KEYWORDS
    assert "business systems" not in DEFAULT_EXCLUDE_KEYWORDS
    assert "technical support" not in DEFAULT_EXCLUDE_KEYWORDS
    assert "support manager" not in DEFAULT_EXCLUDE_KEYWORDS


def test_cold_page_view_fills_cache(db_path, monkeypatch):
    app = _app(db_path, OPEN_ROLES_FETCH=True)
    client = app.test_client()
    payload = _load("ashby_jobs.json")

    def fake_fetch(url, timeout=None, deadline=None):
        assert "formenergy" in url
        return payload

    monkeypatch.setattr("app.open_roles.fetch_json", fake_fetch)
    monkeypatch.setattr("app.open_roles.http_status", lambda url, timeout=5.0: 200)
    html = client.get(f"/problems/{PILOT_SLUG}", headers={"User-Agent": BROWSER_UA}).get_data(as_text=True)
    assert "Senior Manufacturing Engineer" in html
    assert 'id="open-roles"' in html
    source = query(db_path, "SELECT last_success_at, last_error FROM opportunity_sources WHERE token = 'formenergy'")[0]
    assert source["last_success_at"]
    count = query(db_path, "SELECT COUNT(*) AS c FROM opportunities WHERE status = 'open'")[0]["c"]
    assert count >= 2


def test_fetch_source_jobs_does_not_need_app_context(monkeypatch):
    payload = _load("ashby_jobs.json")

    def fake_urlopen(req, timeout=None):
        class Resp:
            status = 200
            headers = {"Content-Encoding": ""}

            def __init__(self):
                self._payload = json.dumps(payload).encode("utf-8")

            def read(self, size=-1):
                if size is None or size < 0:
                    data, self._payload = self._payload, b""
                    return data
                data, self._payload = self._payload[:size], self._payload[size:]
                return data

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        return Resp()

    monkeypatch.setattr("app.open_roles.urlopen", fake_urlopen)
    from concurrent.futures import ThreadPoolExecutor
    from app.open_roles import fetch_source_jobs as fetch_jobs

    with ThreadPoolExecutor(max_workers=1) as pool:
        jobs = pool.submit(fetch_jobs, "ashby", "formenergy", None, 2.0).result(timeout=5)
    assert [job["title"] for job in jobs][:1] == ["Senior Manufacturing Engineer"]


def test_link_health_404_hides_roles(db_path, monkeypatch):
    app = _app(db_path, OPEN_ROLES_FETCH=True)
    client = app.test_client()
    payload = _load("ashby_jobs.json")

    def fake_fetch(url, timeout=None, deadline=None):
        return payload

    def checker(url):
        return 404

    monkeypatch.setattr("app.open_roles.fetch_json", fake_fetch)
    monkeypatch.setattr("app.open_roles.http_status", lambda url, timeout=5.0: checker(url))
    html = client.get(f"/problems/{PILOT_SLUG}").get_data(as_text=True)
    assert 'id="open-roles"' not in html
    links_ok = query(db_path, "SELECT links_ok FROM opportunity_sources WHERE token = 'formenergy'")[0]["links_ok"]
    assert int(links_ok) == 0


def test_curator_edits_survive_reseed(db_path):
    app = _app(db_path)
    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE opportunity_sources SET organization = ?, enabled = 0 WHERE token = 'formenergy'",
        ("Form Energy Labs",),
    )
    conn.execute(
        "UPDATE problem_opportunity_sources SET filters_json = ?, enabled = 0 "
        "WHERE source_id = (SELECT id FROM opportunity_sources WHERE token = 'formenergy')",
        ('{"exclude_keywords":["custom-curator-filter"]}',),
    )
    conn.commit()
    conn.close()
    with app.app_context():
        init_db()
    source = query(db_path, "SELECT organization, enabled FROM opportunity_sources WHERE token = 'formenergy'")[0]
    mapping = query(
        db_path,
        "SELECT filters_json, enabled FROM problem_opportunity_sources "
        "WHERE source_id = (SELECT id FROM opportunity_sources WHERE token = 'formenergy')",
    )[0]
    assert source["organization"] == "Form Energy Labs"
    assert int(source["enabled"]) == 0
    assert "custom-curator-filter" in mapping["filters_json"]
    assert int(mapping["enabled"]) == 0


def test_cron_refresh_requires_secret(db_path, monkeypatch):
    missing = _app(db_path)
    client = missing.test_client()
    assert client.get("/internal/cron/open-roles").status_code == 404

    app = _app(db_path, CRON_SECRET="cron-test-secret", OPEN_ROLES_FETCH=True)
    client = app.test_client()
    assert client.get("/internal/cron/open-roles").status_code == 403
    called = {"n": 0}

    def fake_refresh(db, fetcher=None, checker=None):
        called["n"] += 1

    monkeypatch.setattr("app.open_roles.refresh_all_sources", fake_refresh)
    ok = client.get(
        "/internal/cron/open-roles",
        headers={"Authorization": "Bearer cron-test-secret"},
    )
    assert ok.status_code == 200
    assert ok.get_json()["ok"] is True
    assert called["n"] == 1


def test_hidden_box_logs_box_hidden_not_page_view(db_path):
    app = _app(db_path)
    client = app.test_client()
    client.get(f"/problems/{PILOT_SLUG}", headers={"User-Agent": BROWSER_UA})
    views = query(db_path, "SELECT SUM(count) AS c FROM opportunity_metrics WHERE event = 'page_view'")[0]["c"]
    hidden = query(db_path, "SELECT SUM(count) AS c FROM opportunity_metrics WHERE event = 'box_hidden'")[0]["c"]
    assert not views
    assert hidden == 1


def test_go_role_rejects_filtered_and_stale_roles(db_path):
    app = _app(db_path)
    client = app.test_client()
    filtered_id = _insert_role(
        db_path,
        "formenergy",
        "tax-1",
        "Tax Planning Manager",
        "https://jobs.ashbyhq.com/formenergy/tax-1",
    )
    filtered = client.get(
        f"/go/role/{filtered_id}?problem={PILOT_SLUG}",
        headers={"User-Agent": BROWSER_UA},
        follow_redirects=False,
    )
    assert filtered.status_code in (302, 404)
    if filtered.status_code == 302:
        assert f"/problems/{PILOT_SLUG}" in filtered.headers["Location"]

    stale_id = _insert_role(
        db_path,
        "helion",
        "old-helion",
        "Senior Electrical Engineer",
        "https://jobs.ashbyhq.com/helion/old-helion",
    )
    _mark_success(db_path, "helion", _hours_ago(49))
    stale = client.get(
        f"/go/role/{stale_id}?problem={FUSION_SLUG}",
        headers={"User-Agent": BROWSER_UA},
        follow_redirects=False,
    )
    assert stale.status_code in (302, 404)


def test_deleted_source_and_mapping_stay_deleted(db_path):
    app = _app(db_path)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("DELETE FROM opportunity_sources WHERE token = 'helion'")
    conn.execute(
        "DELETE FROM problem_opportunity_sources WHERE source_id = "
        "(SELECT id FROM opportunity_sources WHERE token = 'planetlabs')"
    )
    conn.commit()
    conn.close()
    with app.app_context():
        init_db()
    assert query(db_path, "SELECT id FROM opportunity_sources WHERE token = 'helion'") == []
    planet_maps = query(
        db_path,
        "SELECT m.id FROM problem_opportunity_sources m "
        "JOIN opportunity_sources s ON s.id = m.source_id WHERE s.token = 'planetlabs'",
    )
    assert planet_maps == []
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = 'open_roles_seed_v1'")[0][0] == "done"


def test_8449a07_defaults_upgrade_preserves_curator_edit(db_path):
    app = _app(db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute(
        "DELETE FROM schema_meta WHERE key IN "
        "('open_roles_seed_v1', 'open_roles_defaults_v2', 'open_roles_filters_v3')"
    )
    conn.execute(
        "UPDATE opportunity_sources SET board_url = ? WHERE token = 'formenergy'",
        (FORM_ENERGY_LEGACY_BOARD_URL,),
    )
    pages = {page["slug"]: page for page in PILOT_PAGES}
    rows = conn.execute(
        "SELECT m.id, p.slug, s.adapter, s.token FROM problem_opportunity_sources m "
        "JOIN problems p ON p.id = m.problem_id "
        "JOIN opportunity_sources s ON s.id = m.source_id"
    ).fetchall()
    for row in rows:
        org = next(
            item for item in pages[row["slug"]]["orgs"]
            if item["adapter"] == row["adapter"] and item["token"] == row["token"]
        )
        conn.execute(
            "UPDATE problem_opportunity_sources SET filters_json = ? WHERE id = ?",
            (filters_json_for(org, LEGACY_EXCLUDE_KEYWORDS_8449A07), row["id"]),
        )
    conn.execute(
        "UPDATE problem_opportunity_sources SET filters_json = ? "
        "WHERE source_id = (SELECT id FROM opportunity_sources WHERE token = 'grailbio')",
        ('{"exclude_keywords":["curator-kept-filter"]}',),
    )
    conn.execute(
        "UPDATE opportunity_sources SET board_url = ? WHERE token = 'helion'",
        ("https://jobs.ashbyhq.com/helion-curated",),
    )
    conn.commit()
    conn.close()
    with app.app_context():
        init_db()
    form = query(db_path, "SELECT board_url FROM opportunity_sources WHERE token = 'formenergy'")[0]
    helion = query(db_path, "SELECT board_url FROM opportunity_sources WHERE token = 'helion'")[0]
    grail = query(
        db_path,
        "SELECT filters_json FROM problem_opportunity_sources "
        "WHERE source_id = (SELECT id FROM opportunity_sources WHERE token = 'grailbio')",
    )[0]
    planet = query(
        db_path,
        "SELECT filters_json FROM problem_opportunity_sources "
        "WHERE source_id = (SELECT id FROM opportunity_sources WHERE token = 'planetlabs')",
    )[0]
    assert form["board_url"] == FORM_ENERGY_BOARD_URL
    assert helion["board_url"] == "https://jobs.ashbyhq.com/helion-curated"
    assert "curator-kept-filter" in grail["filters_json"]
    assert "talent acquisition" in planet["filters_json"]
    assert "contract administrator" in planet["filters_json"]
    assert "customer success" in planet["filters_json"]
    assert "director, global supply chain" in planet["filters_json"]
    assert '"supply chain"' not in planet["filters_json"]
    assert '"procurement"' not in planet["filters_json"]
    assert '"contract"' not in planet["filters_json"]
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = 'open_roles_seed_v1'")[0][0] == "done"
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = 'open_roles_defaults_v2'")[0][0] == "done"
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = 'open_roles_filters_v3'")[0][0] == "done"


def test_defaults_v2_filters_upgrade_preserves_curator_edit(db_path):
    app = _app(db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("DELETE FROM schema_meta WHERE key = 'open_roles_filters_v3'")
    pages = {page["slug"]: page for page in PILOT_PAGES}
    rows = conn.execute(
        "SELECT m.id, p.slug, s.adapter, s.token FROM problem_opportunity_sources m "
        "JOIN problems p ON p.id = m.problem_id "
        "JOIN opportunity_sources s ON s.id = m.source_id"
    ).fetchall()
    for row in rows:
        org = next(
            item for item in pages[row["slug"]]["orgs"]
            if item["adapter"] == row["adapter"] and item["token"] == row["token"]
        )
        conn.execute(
            "UPDATE problem_opportunity_sources SET filters_json = ? WHERE id = ?",
            (filters_json_for(org, LEGACY_EXCLUDE_KEYWORDS_V2), row["id"]),
        )
    conn.execute(
        "UPDATE problem_opportunity_sources SET filters_json = ? "
        "WHERE source_id = (SELECT id FROM opportunity_sources WHERE token = 'grailbio')",
        ('{"exclude_keywords":["curator-kept-filter"]}',),
    )
    conn.commit()
    conn.close()
    with app.app_context():
        init_db()
    grail = query(
        db_path,
        "SELECT filters_json FROM problem_opportunity_sources "
        "WHERE source_id = (SELECT id FROM opportunity_sources WHERE token = 'grailbio')",
    )[0]
    afresh = query(
        db_path,
        "SELECT filters_json FROM problem_opportunity_sources "
        "WHERE source_id = (SELECT id FROM opportunity_sources WHERE token = 'afresh')",
    )[0]
    planet = query(
        db_path,
        "SELECT filters_json FROM problem_opportunity_sources "
        "WHERE source_id = (SELECT id FROM opportunity_sources WHERE token = 'planetlabs')",
    )[0]
    assert "curator-kept-filter" in grail["filters_json"]
    assert "customer success" not in grail["filters_json"]
    assert "customer success" in afresh["filters_json"]
    assert "enterprise applications" in afresh["filters_json"]
    assert "director, global supply chain" in planet["filters_json"]
    assert "strategic sourcing" in planet["filters_json"]
    assert '"supply chain"' not in planet["filters_json"]
    assert '"procurement"' not in planet["filters_json"]
    assert "methane" in planet["filters_json"]
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = 'open_roles_filters_v3'")[0][0] == "done"
    with app.app_context():
        init_db()
    grail_again = query(
        db_path,
        "SELECT filters_json FROM problem_opportunity_sources "
        "WHERE source_id = (SELECT id FROM opportunity_sources WHERE token = 'grailbio')",
    )[0]
    assert grail_again["filters_json"] == grail["filters_json"]


def test_page_refresh_honors_overall_deadline(db_path, monkeypatch):
    app = _app(db_path, OPEN_ROLES_FETCH=True, OPEN_ROLES_PAGE_BUDGET=0.4)

    def slow_fetch(url, timeout=None, deadline=None):
        wait = 1.2 if timeout is None else min(1.2, float(timeout))
        if deadline is not None:
            wait = min(wait, max(0.0, deadline - time.monotonic()))
        time.sleep(wait)
        if deadline is not None and time.monotonic() >= deadline - 0.01:
            raise RuntimeError("fetch timed out")
        if timeout is not None and wait >= 1.2:
            raise RuntimeError("fetch timed out")
        return _load("ashby_jobs.json")

    monkeypatch.setattr("app.open_roles.fetch_json", slow_fetch)
    monkeypatch.setattr("app.open_roles.http_status", lambda url, timeout=5.0: 200)
    started = time.monotonic()
    html = app.test_client().get(f"/problems/{FUSION_SLUG}").get_data(as_text=True)
    elapsed = time.monotonic() - started
    # Two boards sleep in parallel. A per-source 1.2s wait would miss this bound.
    assert elapsed < 0.9
    assert 'id="open-roles"' not in html
