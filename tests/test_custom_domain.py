"""Custom domain: SITE_URL canonicals, legacy-host 308s, cron and /go/role."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlparse

from app import create_app
from app.config import DEFAULT_SITE_URL, LEGACY_PRODUCTION_HOST, TestConfig, site_url_from_env
from app.og_cards import HOME_HEADLINE, SITE_DOMAIN
from conftest import query

SITE = "https://human-progress-lab.com"
LEGACY = f"https://{LEGACY_PRODUCTION_HOST}"
APEX = "https://human-progress-lab.com"
PREVIEW = "https://human-progress-lab-git-domain-humanprogresslab.vercel.app"
BROWSER_UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)
PILOT_SLUG = "long-duration-energy-storage"
SHORT_LINE = "AI on humanity's hardest problems. Real progress, tracked in the open."
PUBLIC_PATHS = (
    "/",
    "/about",
    "/open-questions",
    "/privacy",
    "/suggest",
    "/partner",
    "/login",
    "/signup",
    "/sitemap.xml",
    "/robots.txt",
)


def _app(db_path, **overrides):
    values = {"SEED_SAMPLE_DATA": True, "SITE_URL": SITE}
    values.update(overrides)
    return create_app(TestConfig, DATABASE=str(db_path), **values)


def _insert_role(db_path, url="https://jobs.ashbyhq.com/formenergy/apex-1"):
    source = query(db_path, "SELECT * FROM opportunity_sources WHERE token = ?", ("formenergy",))[0]
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    conn = sqlite3.connect(db_path)
    conn.execute(
        "INSERT INTO opportunities (source_id, external_id, opportunity_type, title, organization, "
        "location, url, department, published_at, first_seen_at, last_seen_at, status, extra_json) "
        "VALUES (?, ?, 'role', ?, ?, ?, ?, '', ?, ?, ?, 'open', '{}')",
        (source["id"], "apex-1", "Senior Manufacturing Engineer", source["organization"], "Remote", url, now, now, now),
    )
    conn.execute(
        "UPDATE opportunity_sources SET last_success_at = ?, last_error = NULL WHERE id = ?",
        (now, source["id"]),
    )
    conn.commit()
    role_id = conn.execute("SELECT id FROM opportunities WHERE external_id = 'apex-1'").fetchone()[0]
    conn.close()
    return role_id


def test_default_site_url_is_the_custom_domain(monkeypatch):
    monkeypatch.delenv("SITE_URL", raising=False)
    monkeypatch.delenv("PUBLIC_BASE_URL", raising=False)
    assert site_url_from_env() == DEFAULT_SITE_URL == SITE
    monkeypatch.setenv("SITE_URL", "https://example.org")
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://ignored.example")
    assert site_url_from_env() == "https://example.org"
    monkeypatch.setenv("SITE_URL", "")
    assert site_url_from_env() == ""


def test_legacy_host_redirects_with_308_and_keeps_path_and_query(db_path):
    client = _app(db_path).test_client()
    response = client.get(
        "/problems/antimicrobial-resistance?utm=1&ref=lab",
        base_url=LEGACY + "/",
        follow_redirects=False,
    )
    assert response.status_code == 308
    assert response.headers["Location"] == (
        f"{SITE}/problems/antimicrobial-resistance?utm=1&ref=lab"
    )


def test_legacy_host_root_and_post_also_redirect(db_path):
    client = _app(db_path).test_client()
    home = client.get("/?q=water", base_url=LEGACY + "/", follow_redirects=False)
    assert home.status_code == 308
    assert home.headers["Location"] == f"{SITE}/?q=water"
    posted = client.post("/login", base_url=LEGACY + "/", follow_redirects=False)
    assert posted.status_code == 308
    assert posted.headers["Location"] == f"{SITE}/login"


def test_preview_localhost_and_apex_hosts_are_not_redirected(db_path):
    client = _app(db_path).test_client()
    for base in (PREVIEW + "/", "http://localhost/", APEX + "/", "http://127.0.0.1:5000/"):
        response = client.get("/", base_url=base, follow_redirects=False)
        assert response.status_code == 200, base
        html = response.get_data(as_text=True)
        assert 'rel="canonical" href="https://human-progress-lab.com/"' in html


def test_cron_and_health_stay_on_the_legacy_host(db_path, monkeypatch):
    app = _app(db_path, CRON_SECRET="cron-test-secret", OPEN_ROLES_FETCH=True)
    client = app.test_client()
    health = client.get("/health", base_url=LEGACY + "/", follow_redirects=False)
    assert health.status_code == 200
    assert health.get_json()["status"] == "ok"

    missing = client.get("/internal/cron/open-roles", base_url=LEGACY + "/", follow_redirects=False)
    assert missing.status_code == 403

    called = {"n": 0}

    def fake_refresh(db, fetcher=None, checker=None):
        called["n"] += 1

    monkeypatch.setattr("app.open_roles.refresh_all_sources", fake_refresh)
    ok = client.get(
        "/internal/cron/open-roles",
        base_url=LEGACY + "/",
        headers={"Authorization": "Bearer cron-test-secret"},
        follow_redirects=False,
    )
    assert ok.status_code == 200
    assert ok.get_json()["ok"] is True
    assert called["n"] == 1

    other_cron = client.get(
        "/internal/cron/other",
        base_url=LEGACY + "/",
        follow_redirects=False,
    )
    assert other_cron.status_code != 308


def test_canonical_sitemap_og_and_robots_use_site_url(db_path):
    client = _app(db_path).test_client()
    home = client.get("/", base_url=APEX + "/").get_data(as_text=True)
    assert f'rel="canonical" href="{SITE}/"' in home
    assert f'property="og:url" content="{SITE}/"' in home
    assert f'name="twitter:image" content="{SITE}/og/default.png?v=' in home
    assert f'property="og:image" content="{SITE}/og/default.png?v=' in home
    problem = client.get("/problems/antimicrobial-resistance").get_data(as_text=True)
    assert f'rel="canonical" href="{SITE}/problems/antimicrobial-resistance"' in problem
    assert f'property="og:url" content="{SITE}/problems/antimicrobial-resistance"' in problem
    sitemap = client.get("/sitemap.xml").get_data(as_text=True)
    robots = client.get("/robots.txt").get_data(as_text=True)
    assert f"{SITE}/" in sitemap
    assert f"{SITE}/problems/antimicrobial-resistance" in sitemap
    assert f"Sitemap: {SITE}/sitemap.xml" in robots
    assert LEGACY_PRODUCTION_HOST not in sitemap
    assert LEGACY_PRODUCTION_HOST not in robots


def test_rendered_pages_do_not_mention_the_legacy_host(db_path):
    client = _app(db_path).test_client()
    for path in PUBLIC_PATHS:
        body = client.get(path, base_url=APEX + "/").get_data(as_text=True)
        assert LEGACY_PRODUCTION_HOST not in body, path
        assert SITE in body or path in ("/login", "/signup"), path
    problem = client.get("/problems/antimicrobial-resistance").get_data(as_text=True)
    assert LEGACY_PRODUCTION_HOST not in problem
    assert f"{SITE}/problems/antimicrobial-resistance" in problem
    intent = problem.split("https://x.com/intent/tweet?", 1)
    assert len(intent) == 2
    assert "human-progress-lab.com" in intent[1]
    assert LEGACY_PRODUCTION_HOST not in intent[1]


def test_share_and_card_copy_use_the_custom_domain():
    assert SITE_DOMAIN == "human-progress-lab.com"
    assert HOME_HEADLINE == SHORT_LINE
    assert "'" in HOME_HEADLINE
    assert "\u2019" not in HOME_HEADLINE


def test_go_role_works_on_apex_and_legacy_host_redirects_first(db_path):
    app = _app(db_path)
    client = app.test_client()
    role_id = _insert_role(db_path)
    path = f"/go/role/{role_id}?problem={PILOT_SLUG}"
    page = client.get(f"/problems/{PILOT_SLUG}", headers={"User-Agent": BROWSER_UA})
    html = page.get_data(as_text=True)
    assert f'href="/go/role/{role_id}?problem={PILOT_SLUG}"' in html
    assert 'rel="nofollow noopener"' in html

    apex = client.get(
        path,
        base_url=APEX + "/",
        headers={"User-Agent": BROWSER_UA},
        follow_redirects=False,
    )
    assert apex.status_code == 302
    assert apex.headers["Location"] == "https://jobs.ashbyhq.com/formenergy/apex-1"
    clicks = query(
        db_path,
        "SELECT SUM(count) AS c FROM opportunity_metrics WHERE event = 'role_click'",
    )[0]["c"]
    assert clicks == 1

    legacy = client.get(
        path,
        base_url=LEGACY + "/",
        headers={"User-Agent": BROWSER_UA},
        follow_redirects=False,
    )
    assert legacy.status_code == 308
    parsed = urlparse(legacy.headers["Location"])
    assert parsed.scheme == "https"
    assert parsed.netloc == "human-progress-lab.com"
    assert parsed.path == f"/go/role/{role_id}"
    assert parse_qs(parsed.query) == {"problem": [PILOT_SLUG]}
    clicks_after = query(
        db_path,
        "SELECT SUM(count) AS c FROM opportunity_metrics WHERE event = 'role_click'",
    )[0]["c"]
    assert clicks_after == 1
