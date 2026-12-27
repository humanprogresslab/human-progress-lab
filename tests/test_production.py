"""Production-readiness checks: config, sessions, CSRF, access control, errors."""
import re
import sqlite3

import pytest

from werkzeug.security import generate_password_hash

from app import create_app
from app.config import Config, TestConfig
from app.db import connect
from conftest import query


def _token(client, path="/login"):
    page = client.get(path).data.decode()
    return re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)


def _signup(client, handle="ann", csrf=None):
    data = {"email": f"{handle}@example.org", "handle": handle, "display_name": handle.title(),
            "role_type": "researcher", "password": "password123", "password_confirm": "password123"}
    if csrf:
        data["csrf_token"] = csrf
    return client.post("/signup", data=data)


# ---------------------------------------------------------------- config

def test_production_requires_secret_key(db_path, monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)

    class Prod(Config):
        PRODUCTION = True
        SECRET_KEY = None
        SEED_SAMPLE_DATA = False

    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app(Prod, DATABASE=str(db_path))


def test_production_cookie_flags(db_path):
    class Prod(Config):
        PRODUCTION = True
        SECRET_KEY = "prod-secret"
        SEED_SAMPLE_DATA = False
        SESSION_COOKIE_SECURE = True

    app = create_app(Prod, DATABASE=str(db_path))
    r = app.test_client().get("/login")
    cookie = r.headers.get("Set-Cookie", "")
    assert "Secure" in cookie and "HttpOnly" in cookie and "SameSite=Lax" in cookie
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"
    assert "Strict-Transport-Security" in r.headers


def test_dev_secret_key_is_stable(db_path, monkeypatch, tmp_path):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    from app import config
    monkeypatch.setattr(config, "INSTANCE_DIR", tmp_path / "inst")
    import app as app_pkg
    monkeypatch.setattr(app_pkg, "dev_secret_key", config.dev_secret_key)

    class Dev(Config):
        PRODUCTION = False
        SECRET_KEY = None
        SEED_SAMPLE_DATA = False

    a = create_app(Dev, DATABASE=str(db_path))
    b = create_app(Dev, DATABASE=str(db_path))
    assert a.config["SECRET_KEY"] and a.config["SECRET_KEY"] == b.config["SECRET_KEY"]


def test_database_path_from_env(tmp_path, monkeypatch):
    target = tmp_path / "disk" / "hpl.db"
    monkeypatch.setenv("DATABASE_PATH", str(target))
    from app.config import Config as C
    app = create_app(TestConfig, DATABASE=str(target))
    assert target.exists()
    assert app.test_client().get("/health").status_code == 200
    assert C is not None


def test_production_does_not_seed_demo_users(db_path):
    class Prod(Config):
        PRODUCTION = True
        SECRET_KEY = "prod-secret"
        SEED_SAMPLE_DATA = True
        SEED_DEMO_USERS = False

    create_app(Prod, DATABASE=str(db_path))
    assert query(db_path, "SELECT COUNT(*) AS c FROM problems")[0]["c"] > 0
    assert query(db_path, "SELECT COUNT(*) AS c FROM users")[0]["c"] == 0


# ---------------------------------------------------------------- health / errors

def test_health_and_error_pages(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.get_json()["status"] == "ok"
    assert client.get("/missing").status_code == 404
    assert b"Not found" in client.get("/missing").data


def test_500_page(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path))
    app.config["PROPAGATE_EXCEPTIONS"] = False

    @app.get("/boom")
    def boom():
        raise RuntimeError("boom")

    r = app.test_client().get("/boom")
    assert r.status_code == 500
    assert b"Something went wrong" in r.data


# ---------------------------------------------------------------- csrf

def test_csrf_blocks_state_changing_posts(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), CSRF_ENABLED=True)
    c = app.test_client()
    for path in ("/signup", "/login", "/logout", "/subscribe", "/problems"):
        assert c.post(path, data={"email": "x@example.org"}).status_code == 400, path
    token = _token(c, "/signup")
    assert _signup(c, csrf=token).status_code == 302
    token = _token(c)  # signup clears the session, which issues a fresh token
    pid_resp = c.post("/problems", data={"title": "CSRF ok", "csrf_token": token})
    assert pid_resp.status_code == 302
    assert c.post("/problems", data={"title": "bad", "csrf_token": "wrong"}).status_code == 400


def test_every_post_form_has_csrf_token(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), CSRF_ENABLED=True, SEED_SAMPLE_DATA=True)
    c = app.test_client()
    token = _token(c, "/signup")
    _signup(c, csrf=token)
    token = _token(c)
    c.post("/problems", data={"title": "Form host", "csrf_token": token})
    pid = query(db_path, "SELECT id FROM problems WHERE title = 'Form host'")[0]["id"]
    c.post(f"/problems/{pid}/threads", data={"title": "T", "body": "B", "csrf_token": token})
    tid = query(db_path, "SELECT id FROM threads WHERE problem_id = ?", (pid,))[0]["id"]
    pages = ["/", "/login", "/signup", f"/problems/{pid}", f"/problems/{pid}/threads/{tid}", "/missing"]
    seen = 0
    for path in pages:
        html = c.get(path).data.decode()
        for form in re.findall(r"<form\b[^>]*>.*?</form>", html, flags=re.S | re.I):
            if re.search(r'method="post"', form, flags=re.I):
                seen += 1
                assert 'name="csrf_token"' in form, path
    assert seen >= 8


# ---------------------------------------------------------------- access control

def test_anonymous_cannot_change_catalog(client, db_path):
    r = client.post("/problems", data={"title": "Anon"})
    assert r.status_code == 302 and "/login" in r.headers["Location"]
    assert query(db_path, "SELECT COUNT(*) AS c FROM problems")[0]["c"] == 0
    assert b"Add a problem" not in client.get("/").data


def test_production_catalog_limited_to_admin_handles(db_path):
    class Prod(Config):
        PRODUCTION = True
        SECRET_KEY = "prod-secret"
        SEED_SAMPLE_DATA = False
        SEED_DEMO_USERS = False
        CSRF_ENABLED = False
        SESSION_COOKIE_SECURE = False
        ADMIN_HANDLES = "editor"

    app = create_app(Prod, DATABASE=str(db_path))
    member = app.test_client()
    token = _token(member, "/signup")
    _signup(member, "member", csrf=token)
    token = _token(member)
    r = member.post("/problems", data={"title": "Nope", "csrf_token": token})
    assert r.status_code == 403
    with app.app_context():
        conn = connect(str(db_path))
        try:
            conn.execute(
                "INSERT INTO users (email, handle, display_name, password_hash, role_type) "
                "VALUES (?, ?, ?, ?, 'researcher')",
                ("editor@example.org", "editor", "Editor", generate_password_hash("password123")),
            )
            conn.commit()
        finally:
            conn.close()
    editor = app.test_client()
    token = _token(editor, "/login")
    login = editor.post("/login", data={"email": "editor", "password": "password123", "csrf_token": token})
    assert login.status_code == 302
    token = _token(editor)
    assert editor.post("/problems", data={"title": "Yes", "csrf_token": token}).status_code == 302
    titles = [row["title"] for row in query(db_path, "SELECT title FROM problems")]
    assert titles == ["Yes"]


def test_production_without_admins_locks_catalog(db_path):
    class Prod(Config):
        PRODUCTION = True
        SECRET_KEY = "prod-secret"
        SEED_SAMPLE_DATA = False
        CSRF_ENABLED = False
        SESSION_COOKIE_SECURE = False
        ADMIN_HANDLES = ""

    app = create_app(Prod, DATABASE=str(db_path))
    c = app.test_client()
    token = _token(c, "/signup")
    _signup(c, "anyone", csrf=token)
    token = _token(c)
    assert c.post("/problems", data={"title": "Nope", "csrf_token": token}).status_code == 403


# ---------------------------------------------------------------- redirects, sql, passwords

def test_open_redirect_variants_rejected(client):
    _signup(client)
    client.post("/logout")
    for bad in ("//evil.example", "/\\evil.example", "https://evil.example", "/\t/evil.example", "\\\\evil.example"):
        r = client.post("/login", data={"email": "ann@example.org", "password": "password123", "next": bad})
        assert r.status_code == 302
        assert "evil.example" not in r.headers["Location"], bad
        client.post("/logout")


def test_search_is_parameterized(client, db_path):
    from conftest import ensure_signed_in
    ensure_signed_in(client)
    client.post("/problems", data={"title": "Safe search"})
    client.get("/")  # consume flash messages, which repeat the title
    r = client.get("/", query_string={"q": "' OR 1=1 --"})
    assert r.status_code == 200
    assert b"Safe search" not in r.data
    r = client.get("/", query_string={"q": "Safe"})
    assert b"Safe search" in r.data


def test_passwords_are_hashed(client, db_path):
    _signup(client, "hashme")
    row = query(db_path, "SELECT password_hash FROM users WHERE handle = 'hashme'")[0]
    assert row["password_hash"] != "password123"
    assert row["password_hash"].startswith(("scrypt:", "pbkdf2:"))


def test_xss_in_thread_is_escaped(client, db_path):
    from conftest import ensure_signed_in
    ensure_signed_in(client)
    client.post("/problems", data={"title": "XSS host"})
    pid = query(db_path, "SELECT id FROM problems WHERE title = 'XSS host'")[0]["id"]
    client.post(f"/problems/{pid}/threads", data={
        "title": "<script>alert(1)</script>", "body": "<img src=x onerror=alert(1)>", "thread_type": "discussion",
    })
    tid = query(db_path, "SELECT id FROM threads WHERE problem_id = ?", (pid,))[0]["id"]
    page = client.get(f"/problems/{pid}/threads/{tid}").data.decode()
    assert "<script>alert(1)</script>" not in page
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in page
    assert "<img src=x onerror=alert(1)>" not in page


def test_head_requests_behave_like_get(client):
    for path in ("/", "/login", "/signup", "/health"):
        assert client.head(path).status_code == client.get(path).status_code, path
