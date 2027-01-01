"""Social sign-in, write-first drafts, role migration, and OAuth safety."""
from __future__ import annotations

import sqlite3
import threading
from urllib.parse import parse_qs, urlparse

import pytest
from werkzeug.serving import make_server

from app import create_app
from app.config import TestConfig
from app.db import SCHEMA_VERSION
from app.oauth import fetch_x_profile
from conftest import query

SLUG = "antimicrobial-resistance"


def oauth_app(db_path, **kw):
    kw.setdefault("SEED_SAMPLE_DATA", True)
    kw.setdefault("GOOGLE_CLIENT_ID", "google-client")
    kw.setdefault("GOOGLE_CLIENT_SECRET", "google-secret")
    kw.setdefault("X_CLIENT_ID", "x-client")
    kw.setdefault("X_CLIENT_SECRET", "x-secret")
    return create_app(TestConfig, DATABASE=str(db_path), **kw)


def start_and_state(client, provider="google", **params):
    response = client.get(f"/auth/{provider}", query_string=params, follow_redirects=False)
    assert response.status_code == 302
    location = response.headers["Location"]
    state = parse_qs(urlparse(location).query).get("state", [""])[0]
    with client.session_transaction() as sess:
        state = sess.get("oauth_state") or state
        nonce = sess.get("oauth_nonce")
    return location, state, nonce


def google_profile(**overrides):
    data = {
        "provider": "google",
        "provider_user_id": "g-123",
        "email": "new.user@example.org",
        "email_verified": True,
        "display_name": "New User",
        "raw_email": "new.user@example.org",
    }
    data.update(overrides)
    return data


def test_schema_has_identities_and_new_roles(app, db_path):
    assert SCHEMA_VERSION == 17
    tables = {row[0] for row in query(db_path, "SELECT name FROM sqlite_master WHERE type='table'")}
    assert "identities" in tables
    cols = {row[1] for row in query(db_path, "PRAGMA table_info(users)")}
    assert "role_prompted" in cols


def test_providers_hidden_when_env_unset(client):
    html = client.get("/login").get_data(as_text=True)
    assert "Continue with Google" not in html
    assert "Continue with X" not in html
    assert "Continue with email" in html
    assert "Continue with LinkedIn" not in html


def test_providers_shown_when_configured(db_path):
    html = oauth_app(db_path).test_client().get("/signup").get_data(as_text=True)
    assert "Continue with Google" in html
    assert "Continue with X" in html
    assert "Continue with LinkedIn" not in html
    assert html.index("Continue with Google") < html.index("Continue with X")


def test_brand_new_google_user_one_tap_signup(db_path, monkeypatch):
    app = oauth_app(db_path)
    client = app.test_client()
    monkeypatch.setattr("app.auth.exchange_google", lambda code, verifier: {"id_token": "tok"})
    monkeypatch.setattr(
        "app.auth.verify_google_id_token",
        lambda token, nonce: {
            "sub": "g-123",
            "email": "new.user@example.org",
            "email_verified": True,
            "name": "New User",
            "nonce": nonce,
            "iss": "https://accounts.google.com",
        },
    )
    _, state, _ = start_and_state(client, next=f"/problems/{SLUG}")
    done = client.get("/auth/google/callback", query_string={"code": "abc", "state": state})
    assert done.status_code == 302
    assert "/welcome" in done.headers["Location"]
    users = query(db_path, "SELECT email, display_name, password_hash, role_type FROM users WHERE email = ?", ("new.user@example.org",))
    assert len(users) == 1
    assert users[0]["display_name"] == "New User"
    assert users[0]["password_hash"] == ""
    ident = query(db_path, "SELECT provider, provider_user_id FROM identities")
    assert ident[0]["provider_user_id"] == "g-123"
    picked = client.post("/welcome/role", data={"role": "researcher"})
    assert picked.status_code == 302
    assert f"/problems/{SLUG}" in picked.headers["Location"]


def test_returning_user_lands_back_and_pending_note(db_path, monkeypatch):
    app = oauth_app(db_path)
    client = app.test_client()
    monkeypatch.setattr("app.auth.exchange_google", lambda code, verifier: {"id_token": "tok"})
    monkeypatch.setattr(
        "app.auth.verify_google_id_token",
        lambda token, nonce: {
            "sub": "g-return",
            "email": "return.user@example.org",
            "email_verified": True,
            "name": "Return User",
            "nonce": nonce,
        },
    )
    _, state, _ = start_and_state(client)
    client.get("/auth/google/callback", query_string={"code": "abc", "state": state})
    client.post("/welcome/role", data={"role": "builder"})
    client.post("/logout")

    origin = f"/problems/{SLUG}?country=Chad#new-thread"
    _, state, _ = start_and_state(client, next=origin, surface="inline")
    back = client.get("/auth/google/callback", query_string={"code": "abc", "state": state})
    assert back.status_code == 302
    assert "/welcome" not in back.headers["Location"]
    assert SLUG in back.headers["Location"]
    pid = query(db_path, "SELECT id FROM problems WHERE slug = ?", (SLUG,))[0]["id"]
    posted = client.post(
        f"/problems/{pid}/threads",
        data={"thread_type": "working_on_it", "title": "Saved draft title", "body": "Saved draft body for review."},
        follow_redirects=True,
    )
    html = posted.get_data(as_text=True)
    assert "Sent for review" in html
    assert "Usually within a few hours." in html
    row = query(db_path, "SELECT review_status FROM threads WHERE title = ?", ("Saved draft title",))[0]
    assert row["review_status"] == "pending"


def test_existing_email_account_is_linked_not_duplicated(db_path, monkeypatch):
    app = oauth_app(db_path)
    client = app.test_client()
    client.post("/signup", data={
        "email": "linked@example.org", "password": "password123",
        "display_name": "Linked User", "role_type": "funder",
    })
    client.post("/logout")
    monkeypatch.setattr("app.auth.exchange_google", lambda code, verifier: {"id_token": "tok"})
    monkeypatch.setattr(
        "app.auth.verify_google_id_token",
        lambda token, nonce: {
            "sub": "g-link",
            "email": "linked@example.org",
            "email_verified": True,
            "name": "Linked User",
            "nonce": nonce,
        },
    )
    _, state, _ = start_and_state(client)
    callback = client.get("/auth/google/callback", query_string={"code": "abc", "state": state})
    assert callback.status_code == 302
    page = client.get(callback.headers["Location"]).get_data(as_text=True)
    assert "Enter your password once to link Google" in page
    bad = client.post("/auth/link", data={"password": "wrong-password"})
    assert bad.status_code in (302, 401)
    assert query(db_path, "SELECT COUNT(*) AS c FROM users WHERE email = ?", ("linked@example.org",))[0]["c"] == 1
    linked = client.post("/auth/link", data={"password": "password123"}, follow_redirects=False)
    assert linked.status_code == 302
    assert query(db_path, "SELECT COUNT(*) AS c FROM users WHERE email = ?", ("linked@example.org",))[0]["c"] == 1
    ident = query(db_path, "SELECT provider_user_id FROM identities WHERE provider = 'google'")
    assert ident[0]["provider_user_id"] == "g-link"
    with client.session_transaction() as sess:
        assert sess.get("user_id")


def test_cancel_and_x_no_email_messages(db_path, monkeypatch):
    app = oauth_app(db_path)
    client = app.test_client()
    _, state, _ = start_and_state(client, "google")
    cancelled = client.get("/auth/google/callback", query_string={"error": "access_denied", "state": state})
    assert cancelled.status_code == 302
    page = client.get(cancelled.headers["Location"]).get_data(as_text=True)
    assert "Sign-in was cancelled. Try again or use email." in page

    client.post("/signup", data={"email": "cancel.link@example.org", "password": "password123"})
    client.post("/logout")
    monkeypatch.setattr("app.auth.exchange_google", lambda code, verifier: {"id_token": "tok"})
    monkeypatch.setattr(
        "app.auth.verify_google_id_token",
        lambda token, nonce: {
            "sub": "g-cancel-link",
            "email": "cancel.link@example.org",
            "email_verified": True,
            "name": "Cancel Link",
            "nonce": nonce,
        },
    )
    _, state, _ = start_and_state(client, "google")
    client.get("/auth/google/callback", query_string={"code": "abc", "state": state})
    _, state, _ = start_and_state(client, "google")
    cancelled = client.get("/auth/google/callback", query_string={"error": "access_denied", "state": state})
    page = client.get(cancelled.headers["Location"]).get_data(as_text=True)
    assert "Sign-in was cancelled. Try again or use email." in page
    assert "Enter your password once to link Google" not in page

    monkeypatch.setattr("app.auth.exchange_x", lambda code, verifier: {"access_token": "tok"})
    monkeypatch.setattr(
        "app.auth.fetch_x_profile",
        lambda token: {
            "provider": "x",
            "provider_user_id": "x-999",
            "email": None,
            "email_verified": False,
            "display_name": "Amara Okafor",
            "raw_email": None,
        },
    )
    _, state, _ = start_and_state(client, "x")
    done = client.get("/auth/x/callback", query_string={"code": "abc", "state": state})
    assert done.status_code == 302
    assert "/welcome" in done.headers["Location"]
    role = client.get("/welcome").get_data(as_text=True)
    assert "From your X account" in role
    assert "Amara Okafor" in role
    user = query(db_path, "SELECT display_name, email FROM users WHERE display_name = ?", ("Amara Okafor",))[0]
    assert user["email"].endswith("@noreply.invalid")
    ident = query(db_path, "SELECT provider_user_id FROM identities WHERE provider = 'x'")
    assert ident[0]["provider_user_id"] == "x-999"


def test_email_password_signup_and_login_still_work(client, db_path):
    created = client.post("/signup", data={"email": "plain@example.org", "password": "password123"})
    assert created.status_code == 302
    assert "/welcome" in created.headers["Location"]
    client.post("/welcome/skip")
    client.post("/logout")
    signed = client.post("/login", data={"email": "plain@example.org", "password": "password123"})
    assert signed.status_code == 302
    row = query(db_path, "SELECT password_hash FROM users WHERE email = ?", ("plain@example.org",))[0]
    assert row["password_hash"] and row["password_hash"] != "password123"


def test_social_account_password_login_rejected_cleanly(db_path, monkeypatch):
    app = oauth_app(db_path)
    client = app.test_client()
    monkeypatch.setattr("app.auth.exchange_google", lambda code, verifier: {"id_token": "tok"})
    monkeypatch.setattr(
        "app.auth.verify_google_id_token",
        lambda token, nonce: {
            "sub": "g-nopw",
            "email": "nopw@example.org",
            "email_verified": True,
            "name": "No Pass",
            "nonce": nonce,
        },
    )
    _, state, _ = start_and_state(client)
    client.get("/auth/google/callback", query_string={"code": "abc", "state": state})
    client.post("/logout")
    denied = client.post("/login", data={"email": "nopw@example.org", "password": "password123"})
    assert denied.status_code == 401
    assert "Continue with Google" in denied.get_data(as_text=True)


def test_open_redirect_rejected_on_oauth_next(db_path):
    client = oauth_app(db_path).test_client()
    location, _, _ = start_and_state(client, next="https://evil.example/phish")
    with client.session_transaction() as sess:
        assert sess.get("oauth_next") in ("", None) or not str(sess.get("oauth_next")).startswith("https://evil")
    start = client.get("/auth/google", query_string={"next": "//evil.example"})
    assert start.status_code == 302
    with client.session_transaction() as sess:
        nxt = sess.get("oauth_next") or ""
        assert "evil" not in nxt


def test_state_mismatch_is_rejected(db_path, monkeypatch):
    client = oauth_app(db_path).test_client()
    monkeypatch.setattr("app.auth.exchange_google", lambda code, verifier: {"id_token": "tok"})
    start_and_state(client)
    bad = client.get("/auth/google/callback", query_string={"code": "abc", "state": "wrong-state"})
    assert bad.status_code == 302
    page = client.get(bad.headers["Location"]).get_data(as_text=True)
    assert "We couldn’t sign you in with Google" in page
    assert query(db_path, "SELECT COUNT(*) AS c FROM identities")[0]["c"] == 0


def test_role_migration_maps_curious_and_journalist(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=False, SEED_DEMO_USERS=False)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = OFF")
    conn.execute("DROP TABLE IF EXISTS identities")
    conn.execute("DROP TABLE users")
    conn.execute(
        """
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL UNIQUE,
            handle TEXT NOT NULL UNIQUE,
            display_name TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            role_type TEXT NOT NULL DEFAULT 'curious'
                      CHECK (role_type IN ('researcher', 'builder', 'funder', 'curious', 'journalist')),
            affiliation TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        "INSERT INTO users (email, handle, display_name, password_hash, role_type, created_at, updated_at) "
        "VALUES ('c@example.org', 'curious_one', 'Curious One', 'x', 'curious', '2026-01-01', '2026-01-01')"
    )
    conn.execute(
        "INSERT INTO users (email, handle, display_name, password_hash, role_type, created_at, updated_at) "
        "VALUES ('j@example.org', 'journo_one', 'Journo One', 'x', 'journalist', '2026-01-01', '2026-01-01')"
    )
    conn.execute("UPDATE schema_meta SET value = '15' WHERE key = 'schema_version'")
    conn.commit()
    conn.close()
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=False, SEED_DEMO_USERS=False)
    rows = {r["handle"]: r["role_type"] for r in query(db_path, "SELECT handle, role_type FROM users")}
    assert rows["curious_one"] == "just_following"
    assert rows["journo_one"] == "just_following"


def test_write_first_form_accepts_type_preset(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    html = app.test_client().get(f"/problems/{SLUG}", query_string={"type": "existing_work"}).get_data(as_text=True)
    assert 'data-type-preset="existing_work"' in html
    assert 'value="existing_work" selected' in html or "existing_work" in html
    assert "No account needed to write. Sign in only when you submit." in html


def test_terms_hidden_in_production_until_live(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), PRODUCTION=True, SECRET_KEY="prod-secret", TERMS_LIVE=False)
    client = app.test_client()
    assert client.get("/terms").status_code == 404
    html = client.get("/login").get_data(as_text=True)
    assert "Terms" in html
    assert 'href="/terms"' not in html
    live = create_app(TestConfig, DATABASE=str(db_path), PRODUCTION=True, SECRET_KEY="prod-secret", TERMS_LIVE=True)
    assert live.test_client().get("/terms").status_code == 200


def test_signed_out_composer_has_no_login_wall(db_path):
    html = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True).test_client().get(
        f"/problems/{SLUG}"
    ).get_data(as_text=True)
    assert "Log in to post or comment." not in html
    assert "Create an account so your note is credited to you." not in html
    assert "No account needed to write. Sign in only when you submit." in html


def test_write_first_auto_submit_posts_once(db_path):
    playwright_sync = pytest.importorskip("playwright.sync_api")
    app = create_app(
        TestConfig,
        DATABASE=str(db_path),
        SEED_SAMPLE_DATA=True,
        GOOGLE_CLIENT_ID="google-client",
        GOOGLE_CLIENT_SECRET="google-secret",
        X_CLIENT_ID="x-client",
        X_CLIENT_SECRET="x-secret",
        OAUTH_MOCK=True,
        CSRF_ENABLED=True,
    )
    server = make_server("127.0.0.1", 0, app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        with playwright_sync.sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(f"{base}/problems/{SLUG}", wait_until="domcontentloaded")
            page.select_option('select[name="thread_type"]', "working_on_it")
            page.fill('input[name="title"]', "Auto submit once")
            page.fill('textarea[name="body"]', "This draft should be sent for review exactly once.")
            page.click('#new-thread button[type="submit"]')
            page.wait_for_selector("#sign-in-to-send:not([hidden])")
            page.click("a.pv-x")
            page.wait_for_url("**/welcome**")
            page.click('button[name="role"][value="researcher"]')
            page.wait_for_selector(".sent-card")
            html = page.content()
            assert "Usually within a few hours." in html
            assert "Your saved note was sent for review." in html
            browser.close()
    finally:
        server.shutdown()
        thread.join(timeout=5)
    rows = query(db_path, "SELECT title, review_status FROM threads WHERE title = ?", ("Auto submit once",))
    assert len(rows) == 1
    assert rows[0]["review_status"] == "pending"


def _live_oauth_app(db_path, **kw):
    kw.setdefault("SEED_SAMPLE_DATA", True)
    kw.setdefault("SEED_DEMO_USERS", True)
    kw.setdefault("GOOGLE_CLIENT_ID", "google-client")
    kw.setdefault("GOOGLE_CLIENT_SECRET", "google-secret")
    kw.setdefault("X_CLIENT_ID", "x-client")
    kw.setdefault("X_CLIENT_SECRET", "x-secret")
    kw.setdefault("OAUTH_MOCK", True)
    kw.setdefault("CSRF_ENABLED", True)
    app = create_app(TestConfig, DATABASE=str(db_path), **kw)
    server = make_server("127.0.0.1", 0, app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return app, server, thread, f"http://127.0.0.1:{server.server_port}"


def test_abandoned_draft_is_not_auto_submitted_for_another_account(db_path):
    playwright_sync = pytest.importorskip("playwright.sync_api")
    _app, server, thread, base = _live_oauth_app(db_path)
    try:
        with playwright_sync.sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(f"{base}/problems/{SLUG}", wait_until="domcontentloaded")
            page.select_option('select[name="thread_type"]', "working_on_it")
            page.fill('input[name="title"]', "Abandoned draft from A")
            page.fill('textarea[name="body"]', "User A wrote this and never signed in.")
            page.click('#new-thread button[type="submit"]')
            page.wait_for_selector("#sign-in-to-send:not([hidden])")
            page.goto(f"{base}/login", wait_until="domcontentloaded")
            page.locator("details.au-email summary").click()
            page.fill("#em-email", "maya_chen")
            page.fill("#em-pw", "hpl-demo-password")
            with page.expect_navigation():
                page.click('.au-email-form button[type="submit"]')
            page.goto(f"{base}/problems/{SLUG}", wait_until="domcontentloaded")
            page.wait_for_timeout(500)
            assert page.locator(".sent-card").count() == 0
            assert "Abandoned draft from A" not in (page.input_value('input[name="title"]') or "")
            browser.close()
    finally:
        server.shutdown()
        thread.join(timeout=5)
    rows = query(db_path, "SELECT title FROM threads WHERE title = ?", ("Abandoned draft from A",))
    assert rows == []


def test_logout_clears_draft_keys_before_another_account_signs_in(db_path):
    playwright_sync = pytest.importorskip("playwright.sync_api")
    _app, server, thread, base = _live_oauth_app(db_path)
    try:
        with playwright_sync.sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(f"{base}/problems/{SLUG}", wait_until="domcontentloaded")
            page.fill('input[name="title"]', "Draft left after logout")
            page.fill('textarea[name="body"]', "This must not survive logout into another account.")
            page.click('#new-thread button[type="submit"]')
            page.wait_for_selector("#sign-in-to-send:not([hidden])")
            page.locator("#sign-in-to-send details.au-email summary").click()
            page.fill("#sign-in-to-send #em-email", "maya_chen")
            page.fill("#sign-in-to-send #em-pw", "hpl-demo-password")
            with page.expect_navigation():
                page.click('#sign-in-to-send .au-email-form button[type="submit"]')
            page.wait_for_selector(".sent-card")
            page.locator("nav.desk form.inline button").click()
            page.wait_for_url("**/?signed_out=1")
            leftover = page.evaluate(
                """() => {
                  const keys = [];
                  for (const store of [localStorage, sessionStorage]) {
                    for (let i = 0; i < store.length; i += 1) keys.push(store.key(i));
                  }
                  return keys.filter((key) => key && (key.indexOf('hpl-draft') === 0 || key === 'hpl-pending-submit'));
                }"""
            )
            assert leftover == []
            page.goto(f"{base}/login", wait_until="domcontentloaded")
            page.locator("details.au-email summary").click()
            page.fill("#em-email", "diego_builds")
            page.fill("#em-pw", "hpl-demo-password")
            with page.expect_navigation():
                page.click('.au-email-form button[type="submit"]')
            page.goto(f"{base}/problems/{SLUG}", wait_until="domcontentloaded")
            assert "Draft left after logout" not in (page.input_value('input[name="title"]') or "")
            browser.close()
    finally:
        server.shutdown()
        thread.join(timeout=5)


def test_auth_surface_pending_link_does_not_lock_problem_form(db_path, monkeypatch):
    app = oauth_app(db_path)
    client = app.test_client()
    client.post("/signup", data={"email": "linked.lock@example.org", "password": "password123"})
    client.post("/logout")
    monkeypatch.setattr("app.auth.exchange_google", lambda code, verifier: {"id_token": "tok"})
    monkeypatch.setattr(
        "app.auth.verify_google_id_token",
        lambda token, nonce: {
            "sub": "g-lock",
            "email": "linked.lock@example.org",
            "email_verified": True,
            "name": "Linked Lock",
            "nonce": nonce,
        },
    )
    _, state, _ = start_and_state(client, "google")
    client.get("/auth/google/callback", query_string={"code": "abc", "state": state})
    html = client.get(f"/problems/{SLUG}").get_data(as_text=True)
    assert 'id="sign-in-to-send"' in html
    assert 'id="sign-in-to-send"' in html and "hidden" in html.split('id="sign-in-to-send"', 1)[1][:80]
    assert "draft-locked" not in html
    with client.session_transaction() as sess:
        assert sess.get("pending_link") is None


def test_pending_link_expires(db_path, monkeypatch):
    app = oauth_app(db_path)
    client = app.test_client()
    client.post("/signup", data={"email": "expire.link@example.org", "password": "password123"})
    client.post("/logout")
    monkeypatch.setattr("app.auth.exchange_google", lambda code, verifier: {"id_token": "tok"})
    monkeypatch.setattr(
        "app.auth.verify_google_id_token",
        lambda token, nonce: {
            "sub": "g-expire",
            "email": "expire.link@example.org",
            "email_verified": True,
            "name": "Expire Link",
            "nonce": nonce,
        },
    )
    _, state, _ = start_and_state(client, "google")
    client.get("/auth/google/callback", query_string={"code": "abc", "state": state})
    with client.session_transaction() as sess:
        pending = dict(sess["pending_link"])
        pending["created_at"] = 1
        sess["pending_link"] = pending
    html = client.get("/login", query_string={"link": 1}).get_data(as_text=True)
    assert "Enter your password once to link Google" not in html
    with client.session_transaction() as sess:
        assert sess.get("pending_link") is None


def test_x_profile_trusts_only_confirmed_email(db_path, monkeypatch):
    app = oauth_app(db_path)

    class Resp:
        status_code = 200

        def json(self):
            return {"data": {"id": "x-77", "name": "Pat", "username": "pat", "email": "pat@example.org"}}

    monkeypatch.setattr("app.oauth.http_get", lambda *a, **k: Resp())
    with app.app_context():
        profile = fetch_x_profile("tok")
    assert profile["email"] is None
    assert profile["email_verified"] is False
    assert profile["raw_email"] == "pat@example.org"

    client = app.test_client()
    client.post("/signup", data={"email": "pat@example.org", "password": "password123"})
    client.post("/logout")
    monkeypatch.setattr("app.auth.exchange_x", lambda code, verifier: {"access_token": "tok"})
    monkeypatch.setattr("app.auth.fetch_x_profile", lambda token: profile)
    _, state, _ = start_and_state(client, "x")
    done = client.get("/auth/x/callback", query_string={"code": "abc", "state": state})
    assert done.status_code == 302
    assert "/welcome" in done.headers["Location"]
    assert query(db_path, "SELECT COUNT(*) AS c FROM users WHERE email = ?", ("pat@example.org",))[0]["c"] == 1


def test_login_rotates_csrf_token(db_path):
    app = create_app(
        TestConfig, DATABASE=str(db_path), CSRF_ENABLED=True, SEED_SAMPLE_DATA=True, SEED_DEMO_USERS=True
    )
    client = app.test_client()
    page = client.get("/login").get_data(as_text=True)
    token = page.split('name="csrf_token" value="', 1)[1].split('"', 1)[0]
    with client.session_transaction() as sess:
        before = sess["csrf_token"]
    signed = client.post(
        "/login",
        data={"email": "maya_chen", "password": "hpl-demo-password", "csrf_token": token},
    )
    assert signed.status_code == 302
    with client.session_transaction() as sess:
        assert sess["csrf_token"] != before


def test_oauth_start_is_rate_limited(db_path):
    app = oauth_app(db_path, RATELIMIT_ENABLED=True)
    client = app.test_client()
    codes = [client.get("/auth/google").status_code for _ in range(21)]
    assert codes[:20] == [302] * 20
    assert codes[20] == 429


def test_inline_oauth_start_echoes_client_submit_nonce(db_path):
    app = oauth_app(db_path, OAUTH_MOCK=True)
    client = app.test_client()
    nonce = "inlineNonceValue_01"
    started = client.get(
        "/auth/google",
        query_string={"surface": "inline", "next": f"/problems/{SLUG}", "submit_nonce": nonce},
    )
    assert started.status_code == 302
    with client.session_transaction() as sess:
        assert sess.get("inline_submit_nonce") == nonce
        assert sess.get("oauth_surface") == "inline"
    html = client.get(f"/problems/{SLUG}", query_string={"signin": 1}).get_data(as_text=True)
    assert f'data-submit-nonce="{nonce}"' not in html
    state = None
    with client.session_transaction() as sess:
        state = sess.get("oauth_state")
    done = client.get("/auth/google/callback", query_string={"code": "mock-code", "state": state})
    assert done.status_code == 302
    html = client.get(f"/problems/{SLUG}").get_data(as_text=True)
    assert f'data-submit-nonce="{nonce}"' in html
