"""Optional PostHog analytics: off by default, privacy-preserving when enabled."""
from __future__ import annotations

from app import create_app
from app.analytics import hashed_user_id, posthog_settings
from app.config import TestConfig
from conftest import query

BASELINE_CSP = (
    "default-src 'self'; img-src 'self' data: https:; "
    "frame-src https://www.youtube-nocookie.com https://*.substack.com; "
    "style-src 'self' 'unsafe-inline'; script-src 'self'; font-src 'self'; "
    "object-src 'none'; form-action 'self' https://humanprogresslab.substack.com; frame-ancestors 'none'; base-uri 'self'"
)
ENABLED_CSP = (
    BASELINE_CSP
    + "; connect-src 'self' https://us.i.posthog.com https://us-assets.i.posthog.com"
)
TEST_KEY = "phc_test_project_token"


def _client(db_path, **overrides):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True, **overrides)
    return app, app.test_client()


def _signup(client, handle="analyst"):
    return client.post(
        "/signup",
        data={
            "email": f"{handle}@example.org",
            "handle": handle,
            "display_name": handle.title(),
            "role_type": "researcher",
            "password": "password123",
        },
        follow_redirects=False,
    )


def test_posthog_key_unset_loads_nothing_and_keeps_csp(db_path):
    _, client = _client(db_path)
    response = client.get("/")
    html = response.get_data(as_text=True)
    assert response.headers["Content-Security-Policy"] == BASELINE_CSP
    assert "posthog" not in html.lower()
    assert "analytics.js" not in html
    assert "data-posthog-init" not in html
    assert "vendor/posthog-js" not in html
    assert "connect-src" not in response.headers["Content-Security-Policy"]


def test_empty_or_whitespace_posthog_key_stays_off(db_path):
    for key in ("", "   ", None):
        _, client = _client(db_path, POSTHOG_KEY=key)
        response = client.get("/")
        html = response.get_data(as_text=True)
        assert response.headers["Content-Security-Policy"] == BASELINE_CSP
        assert "data-posthog-init" not in html
        assert "analytics.js" not in html


def test_posthog_key_set_loads_self_hosted_sdk_and_extends_csp(db_path):
    _, client = _client(db_path, POSTHOG_KEY=TEST_KEY)
    response = client.get("/")
    html = response.get_data(as_text=True)
    csp = response.headers["Content-Security-Policy"]
    assert csp == ENABLED_CSP
    assert "script-src 'self'" in csp
    script_src = csp.split("script-src", 1)[1].split(";", 1)[0]
    assert "unsafe-inline" not in script_src
    assert "unsafe-eval" not in csp
    assert "https://us-assets.i.posthog.com" not in script_src
    assert 'src="/static/vendor/posthog-js-1.467.17/array.no-external.js"' in html
    assert 'src="/static/analytics.js"' in html
    assert "data-posthog-init" in html
    assert f'data-key="{TEST_KEY}"' in html
    assert 'data-host="https://us.i.posthog.com"' in html
    assert "data-distinct-id" not in html
    sdk = client.get("/static/vendor/posthog-js-1.467.17/array.no-external.js")
    init = client.get("/static/analytics.js")
    assert sdk.status_code == 200
    assert init.status_code == 200
    assert b"posthog" in sdk.data[:200].lower() or b"PostHog" in sdk.data
    assert b"respect_dnt" in init.data
    assert b"maskAllInputs" in init.data
    assert b"identified_only" in init.data
    assert b"autocapture: false" in init.data
    assert b"disable_session_recording: true" in init.data
    assert b"a[data-event], button[data-event]" in init.data
    assert b"data-event-load" in init.data
    assert b"send_instantly: true" in init.data


def test_custom_posthog_host_is_reflected_in_csp_and_data_attribute(db_path):
    _, client = _client(
        db_path, POSTHOG_KEY=TEST_KEY, POSTHOG_HOST="https://eu.i.posthog.com"
    )
    response = client.get("/")
    html = response.get_data(as_text=True)
    csp = response.headers["Content-Security-Policy"]
    assert 'data-host="https://eu.i.posthog.com"' in html
    assert csp == (
        BASELINE_CSP
        + "; connect-src 'self' https://eu.i.posthog.com https://eu-assets.i.posthog.com"
    )


def test_invalid_posthog_host_falls_back_to_default(db_path):
    settings = posthog_settings(
        {"POSTHOG_KEY": TEST_KEY, "POSTHOG_HOST": "javascript:alert(1)"}
    )
    assert settings["enabled"] is True
    assert settings["host"] == "https://us.i.posthog.com"


def test_event_hooks_present_on_relevant_elements(db_path):
    _, client = _client(db_path)
    home = client.get("/").get_data(as_text=True)
    assert 'data-event="open_question_clicked"' in home
    assert "data-question-id=" in home
    assert "data-slug=" in home

    questions = client.get("/open-questions").get_data(as_text=True)
    assert 'data-event="open_question_clicked"' in questions

    problem = query(
        db_path, "SELECT slug, domain FROM problems WHERE slug = 'antimicrobial-resistance'"
    )[0]
    detail = client.get("/problems/antimicrobial-resistance").get_data(as_text=True)
    assert 'data-event-load="problem_opened"' in detail
    assert f'data-slug="{problem["slug"]}"' in detail
    assert f'data-domain="{problem["domain"]}"' in detail
    assert 'data-event="matters_to_me_clicked"' in detail
    assert 'data-event="post_to_x_clicked"' in detail
    assert 'data-source="action bar"' in detail
    assert 'data-source="share card"' in detail
    assert 'data-event="open_question_clicked"' in detail

    posted = client.get("/problems/antimicrobial-resistance?posted=1").get_data(as_text=True)
    assert "Sent for review" not in posted
    assert 'data-source="post-submit"' not in posted

    signup = client.get("/signup").get_data(as_text=True)
    assert "data-signup-form" in signup


def test_signup_completed_flag_is_one_time(db_path):
    app, client = _client(db_path, POSTHOG_KEY=TEST_KEY)
    created = _signup(client, "freshmember")
    assert created.status_code == 302
    first = client.get(created.headers["Location"])
    html = first.get_data(as_text=True)
    assert first.status_code == 200
    assert 'data-event-load="signup_completed"' in html
    second = client.get(created.headers["Location"]).get_data(as_text=True)
    assert 'data-event-load="signup_completed"' not in second

    with app.app_context():
        user_id = query(db_path, "SELECT id FROM users WHERE handle = 'freshmember'")[0]["id"]
        digest = hashed_user_id(user_id)
    assert f'data-distinct-id="{digest}"' in html
    assert "freshmember@example.org" not in html.split("data-posthog-init", 1)[1]
    assert "Freshmember" not in html.split("data-posthog-init", 1)[1]


def test_logged_in_identify_uses_hashed_id_not_email(db_path):
    app, client = _client(db_path, POSTHOG_KEY=TEST_KEY)
    _signup(client, "hashuser")
    html = client.get("/").get_data(as_text=True)
    with app.app_context():
        user_id = query(db_path, "SELECT id FROM users WHERE handle = 'hashuser'")[0]["id"]
        digest = hashed_user_id(user_id)
    assert f'data-distinct-id="{digest}"' in html
    init = html.split("data-posthog-init", 1)[1]
    assert "hashuser@example.org" not in init
    assert 'data-key="' + TEST_KEY + '"' in init
