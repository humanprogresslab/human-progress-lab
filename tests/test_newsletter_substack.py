"""Progress Brief form, Substack handoff, and placement."""
from urllib.parse import quote

from app import create_app
from app.config import TestConfig, newsletter_settings, normalize_substack_url
from conftest import query

SUBSTACK = "https://humanprogresslab.substack.com"
SUBSCRIBE = SUBSTACK + "/subscribe"


def make_client(db_path, **overrides):
    app = create_app(TestConfig, DATABASE=str(db_path), **overrides)
    return app, app.test_client()


def footer(html: str) -> str:
    return html[html.index('<footer class="site-footer">'):]


def test_home_renders_progress_brief_form(client):
    html = client.get("/").data.decode()
    band = footer(html)
    assert 'id="progress-brief"' in band
    assert 'action="/subscribe"' in band
    assert 'name="role_type"' in band
    assert "You’ll finish subscribing on Substack." in band
    assert "Newsletter on Substack ↗" in band
    assert "<iframe" not in html
    assert "Form not loading?" not in html
    assert "Keep me posted" not in html


def test_mode_is_case_insensitive_and_pasted_suffix_is_tolerated():
    s = newsletter_settings("HTTPS://HumanProgressLab.substack.com/subscribe/", " Embed ")
    assert s["mode"] == "embed"
    assert s["embed_url"] == SUBSTACK + "/embed"
    assert s["subscribe_url"] == SUBSCRIBE
    assert normalize_substack_url("https://news.example.org/") == "https://news.example.org"


def test_local_subscribe_still_stores_role(client, db_path):
    r = client.post(
        "/subscribe",
        data={"email": "builder@example.org", "role_type": "builder", "source_page": "/about"},
    )
    assert r.status_code == 303
    assert r.headers["Location"] == SUBSCRIBE + "?email=" + quote("builder@example.org", safe="")
    rows = query(db_path, "SELECT role_type, source_page FROM email_subscribers WHERE email = 'builder@example.org'")
    assert rows and rows[0]["role_type"] == "builder"
    assert rows[0]["source_page"] == "/about"


def test_json_subscribe_returns_prefilled_redirect(client, db_path):
    r = client.post(
        "/subscribe",
        data={"email": "maya.chen+lab@example.com", "role_type": "researcher", "source_page": "/"},
        headers={"Accept": "application/json"},
    )
    assert r.status_code == 200
    payload = r.get_json()
    assert payload["ok"] is True
    assert payload["status"] == "subscribed"
    assert payload["redirect"] == SUBSCRIBE + "?email=" + quote("maya.chen+lab@example.com", safe="")
    rows = query(db_path, "SELECT email FROM email_subscribers WHERE email = 'maya.chen+lab@example.com'")
    assert rows


def test_json_already_subscribed_still_returns_prefilled_url(client):
    headers = {"Accept": "application/json"}
    client.post("/subscribe", data={"email": "again@example.org"}, headers=headers)
    r = client.post("/subscribe", data={"email": "again@example.org"}, headers=headers)
    payload = r.get_json()
    assert payload["ok"] is True
    assert payload["status"] == "already"
    assert "email=again%40example.org" in payload["redirect"]


def test_json_invalid_email_returns_invalid(client):
    r = client.post(
        "/subscribe",
        data={"email": "maya.chen@"},
        headers={"Accept": "application/json"},
    )
    assert r.status_code == 400
    assert r.get_json() == {"ok": False, "status": "invalid"}


def test_problem_page_has_inline_brief_and_no_footer_band(db_path):
    _, client = make_client(db_path, SEED_SAMPLE_DATA=True)
    html = client.get("/problems/antimicrobial-resistance").data.decode()
    assert html.count('id="progress-brief"') == 1
    assert "Follow progress on problems like this" not in html
    footer_html = footer(html)
    assert 'id="progress-brief"' not in footer_html
    assert "Newsletter on Substack ↗" in footer_html
    # Inline brief sits after Community posts.
    assert html.index("Community posts") < html.index('id="progress-brief"')


def test_account_and_contribution_pages_hide_the_brief(db_path):
    _, client = make_client(db_path, SEED_SAMPLE_DATA=True)
    for path in ("/login", "/signup", "/suggest", "/partner", "/suggest-correction"):
        html = client.get(path).data.decode()
        assert 'id="progress-brief"' not in html, path
        assert "Newsletter on Substack ↗" in html, path


def test_thanks_and_admin_pages_hide_the_brief(db_path):
    app, client = make_client(db_path, SEED_SAMPLE_DATA=True)
    for path in ("/suggest/thanks", "/partner/thanks", "/finding/thanks"):
        html = client.get(path).data.decode()
        assert 'id="progress-brief"' not in html, path


def test_embed_mode_no_longer_renders_an_iframe(db_path):
    _, c = make_client(db_path, SUBSTACK_URL=SUBSTACK, SUBSTACK_MODE="embed")
    html = c.get("/").data.decode()
    assert "<iframe" not in html
    assert 'action="/subscribe"' in html
    assert "Form not loading?" not in html


def test_production_defaults_use_the_progress_brief_form(db_path, monkeypatch):
    from app.config import Config

    monkeypatch.delenv("SUBSTACK_URL", raising=False)
    monkeypatch.delenv("SUBSTACK_MODE", raising=False)

    class LiveDefault(Config):
        TESTING = True
        PRODUCTION = False
        SECRET_KEY = "test-secret"
        SEED_SAMPLE_DATA = False
        SEED_DEMO_USERS = True
        CSRF_ENABLED = False
        SESSION_COOKIE_SECURE = False
        DATABASE = str(db_path)
        SUBSTACK_URL = Config.SUBSTACK_URL
        SUBSTACK_MODE = Config.SUBSTACK_MODE

    app = create_app(LiveDefault, DATABASE=str(db_path))
    html = app.test_client().get("/").data.decode()
    assert 'action="/subscribe"' in html
    assert "<iframe" not in html
    assert "Newsletter on Substack ↗" in html
