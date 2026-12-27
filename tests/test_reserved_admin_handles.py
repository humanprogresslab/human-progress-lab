"""Public signup cannot claim configured curator handles."""
from werkzeug.security import generate_password_hash

from app import create_app
from app.config import TestConfig
from app.db import connect
from conftest import query


ADMIN_HANDLES = " @Editor, SUMIT "


def make_app(db_path):
    return create_app(TestConfig, DATABASE=str(db_path), ADMIN_HANDLES=ADMIN_HANDLES)


def signup(client, **extra):
    data = {
        "email": "visitor@example.org",
        "display_name": "Visitor",
        "role_type": "researcher",
        "password": "password123",
    }
    data.update(extra)
    return client.post("/signup", data=data)


def insert_user(app, handle, email=None, password="password123"):
    email = email or f"{handle}@example.org"
    with app.app_context():
        conn = connect(app.config["DATABASE"])
        try:
            cur = conn.execute(
                "INSERT INTO users (email, handle, display_name, password_hash, role_type) "
                "VALUES (?, ?, ?, ?, 'researcher')",
                (email, handle, handle.title(), generate_password_hash(password)),
            )
            conn.commit()
            return cur.lastrowid
        finally:
            conn.close()


def test_posted_admin_handle_cannot_sign_up_or_curate(db_path):
    app = make_app(db_path)
    client = app.test_client()
    for posted in ("editor", "Editor", "@EDITOR", "  sumit  ", "@Sumit"):
        r = signup(client, email=f"{posted.strip('@ ').lower()}@example.org", handle=posted)
        assert r.status_code == 400, posted
        assert b"not available" in r.data
        with client.session_transaction() as sess:
            assert "user_id" not in sess
    assert query(db_path, "SELECT COUNT(*) AS c FROM users")[0]["c"] == 0
    assert client.get("/admin/submissions").status_code == 302


def test_generated_admin_handle_from_display_name_is_skipped(db_path):
    app = make_app(db_path)
    client = app.test_client()
    r = signup(client, email="ed@example.org", display_name="Editor")
    assert r.status_code == 302
    row = query(db_path, "SELECT handle FROM users WHERE email = 'ed@example.org'")[0]
    assert row["handle"] != "editor"
    assert row["handle"] == "editor2"
    assert client.get("/admin/submissions").status_code == 403
    home = client.get("/").data
    assert b"Review suggestions" not in home

    client.post("/logout")
    r = signup(client, email="sumit@example.org", display_name="Sumit")
    assert r.status_code == 302
    handles = {row["handle"] for row in query(db_path, "SELECT handle FROM users")}
    assert "sumit" not in handles
    assert "editor" not in handles
    assert client.get("/admin/submissions").status_code == 403


def test_existing_admin_account_can_sign_in_and_curate(db_path):
    app = make_app(db_path)
    insert_user(app, "editor")
    client = app.test_client()
    r = client.post("/login", data={"email": "editor", "password": "password123"})
    assert r.status_code == 302
    queue = client.get("/admin/submissions")
    assert queue.status_code == 200
    created = client.post("/problems", data={"title": "Curated after login", "description": "Why it matters."})
    assert created.status_code in (302, 303)
    assert query(db_path, "SELECT COUNT(*) AS c FROM problems")[0]["c"] == 1


def test_ordinary_signup_still_works_including_generated_handles(db_path):
    app = make_app(db_path)
    client = app.test_client()
    posted = signup(client, email="ann@example.org", handle="ann", display_name="Ann")
    assert posted.status_code == 302
    assert query(db_path, "SELECT handle FROM users WHERE email = 'ann@example.org'")[0]["handle"] == "ann"
    assert client.get("/admin/submissions").status_code == 403

    client.post("/logout")
    generated = signup(client, email="maya@example.org", display_name="Maya Chen")
    assert generated.status_code == 302
    assert query(db_path, "SELECT handle FROM users WHERE email = 'maya@example.org'")[0]["handle"] == "maya_chen"
    assert client.get("/admin/submissions").status_code == 403
