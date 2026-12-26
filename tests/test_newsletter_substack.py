"""Newsletter footer: local form vs Substack link / embed modes."""
import pytest

from app import create_app
from app.config import TestConfig, newsletter_settings, normalize_substack_url

SUBSTACK = "https://humanprogresslab.substack.com"


def make_client(db_path, **overrides):
    app = create_app(TestConfig, DATABASE=str(db_path), **overrides)
    return app, app.test_client()


def footer(html: str) -> str:
    return html[html.index('<footer class="site-footer">'):]


def test_test_config_keeps_local_form_for_isolated_tests(client):
    # TestConfig pins local mode so the rest of the suite is independent of the live default.
    html = footer(client.get("/").data.decode())
    assert 'action="/subscribe"' in html
    assert 'name="email"' in html
    assert 'name="role_type"' in html
    assert "substack.com" not in html
    assert "<iframe" not in html


def test_substack_url_alone_keeps_local_form(db_path):
    # Setting the URL without choosing link/embed must not change the footer.
    _, c = make_client(db_path, SUBSTACK_URL=SUBSTACK)
    html = footer(c.get("/").data.decode())
    assert 'action="/subscribe"' in html


def test_link_mode_renders_substack_subscribe_cta(db_path):
    _, c = make_client(db_path, SUBSTACK_URL=SUBSTACK + "/", SUBSTACK_MODE="link")
    html = footer(c.get("/").data.decode())
    assert f'href="{SUBSTACK}/subscribe"' in html
    assert 'target="_blank"' in html
    assert 'rel="noopener noreferrer"' in html
    assert "Subscribe on Substack" in html
    assert 'action="/subscribe"' not in html
    assert "<iframe" not in html


def test_embed_mode_renders_iframe_and_fallback_link(db_path):
    app, c = make_client(db_path, SUBSTACK_URL=SUBSTACK, SUBSTACK_MODE="embed")
    r = c.get("/")
    html = footer(r.data.decode())
    assert f'<iframe src="{SUBSTACK}/embed"' in html
    assert 'loading="lazy"' in html
    assert f'href="{SUBSTACK}/subscribe"' in html
    assert 'action="/subscribe"' not in html
    csp = r.headers.get("Content-Security-Policy")
    if csp is not None:  # deploy repo sets a CSP
        assert "https://*.substack.com" in csp
        assert "https://www.youtube-nocookie.com" in csp


def test_embed_mode_custom_domain_is_allowed_in_csp(db_path):
    _, c = make_client(db_path, SUBSTACK_URL="https://newsletter.example.org", SUBSTACK_MODE="embed")
    r = c.get("/")
    assert 'src="https://newsletter.example.org/embed"' in r.data.decode()
    csp = r.headers.get("Content-Security-Policy")
    if csp is not None:
        assert "https://newsletter.example.org" in csp.split("frame-src", 1)[1].split(";", 1)[0]


@pytest.mark.parametrize("bad_url", [
    "javascript:alert(1)",
    "http://humanprogresslab.substack.com",
    "https://user:pw@humanprogresslab.substack.com",
    'https://humanprogresslab.substack.com" onload="alert(1)',
    "not a url",
])
@pytest.mark.parametrize("mode", ["link", "embed"])
def test_invalid_substack_url_falls_back_to_local(db_path, bad_url, mode):
    app, c = make_client(db_path, SUBSTACK_URL=bad_url, SUBSTACK_MODE=mode)
    assert app.config["NEWSLETTER"]["mode"] == "local"
    html = footer(c.get("/").data.decode())
    assert 'action="/subscribe"' in html
    assert 'name="role_type"' in html
    assert "<iframe" not in html
    assert "javascript:" not in html


def test_link_or_embed_without_url_falls_back_to_local(db_path):
    for mode in ("link", "embed"):
        _, c = make_client(db_path, SUBSTACK_URL="", SUBSTACK_MODE=mode)
        assert 'action="/subscribe"' in footer(c.get("/").data.decode())


def test_unknown_mode_falls_back_to_local(db_path):
    _, c = make_client(db_path, SUBSTACK_URL=SUBSTACK, SUBSTACK_MODE="iframe")
    assert 'action="/subscribe"' in footer(c.get("/").data.decode())


def test_mode_is_case_insensitive_and_pasted_suffix_is_tolerated():
    s = newsletter_settings("HTTPS://HumanProgressLab.substack.com/subscribe/", " Embed ")
    assert s["mode"] == "embed"
    assert s["embed_url"] == SUBSTACK + "/embed"
    assert s["subscribe_url"] == SUBSTACK + "/subscribe"
    assert normalize_substack_url("https://news.example.org/") == "https://news.example.org"


def test_local_subscribe_still_stores_role(client, db_path):
    from conftest import query
    r = client.post("/subscribe", data={"email": "builder@example.org", "role_type": "builder"}, follow_redirects=True)
    assert r.status_code == 200
    rows = query(db_path, "SELECT role_type FROM email_subscribers WHERE email = 'builder@example.org'")
    assert rows and rows[0]["role_type"] == "builder"


def test_substack_modes_render_on_problem_pages_too(db_path):
    _, c = make_client(db_path, SUBSTACK_URL=SUBSTACK, SUBSTACK_MODE="link")
    r = c.get("/problems/1")
    if r.status_code == 200:
        assert f'href="{SUBSTACK}/subscribe"' in footer(r.data.decode())

def test_production_defaults_use_live_substack_embed(db_path, monkeypatch):
    from app.config import Config

    monkeypatch.delenv("SUBSTACK_URL", raising=False)
    monkeypatch.delenv("SUBSTACK_MODE", raising=False)
    assert Config.SUBSTACK_URL == SUBSTACK
    assert Config.SUBSTACK_MODE == "embed"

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
    r = app.test_client().get("/")
    assert r.status_code == 200
    html = footer(r.data.decode())
    assert f'<iframe src="{SUBSTACK}/embed"' in html
    assert f'href="{SUBSTACK}/subscribe"' in html
    assert 'action="/subscribe"' not in html
    csp = r.headers.get("Content-Security-Policy", "")
    if csp:
        frame = csp.split("frame-src", 1)[1].split(";", 1)[0]
        assert "https://*.substack.com" in frame


def test_explicit_local_mode_overrides_live_default(db_path):
    _, c = make_client(db_path, SUBSTACK_URL=SUBSTACK, SUBSTACK_MODE="local")
    html = footer(c.get("/").data.decode())
    assert 'action="/subscribe"' in html
    assert 'name="role_type"' in html
    assert "<iframe" not in html
