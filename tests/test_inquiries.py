"""Public partner / funder inquiry intake and curator-only review."""
import re
import sqlite3

import pytest

from app import create_app
from app.config import TestConfig
from app.db import SCHEMA_VERSION, connect, init_db, prepare_postgres_sql, PG_SCHEMA_STATEMENTS
from app.inquiries import INQUIRY_TYPES
from conftest import query


@pytest.fixture
def app(db_path):
    return create_app(TestConfig, DATABASE=str(db_path), ADMIN_HANDLES="editor")


def add_user(app, handle):
    with app.app_context():
        conn = connect(app.config["DATABASE"])
        try:
            cur = conn.execute(
                "INSERT INTO users (email, handle, display_name, password_hash, role_type) "
                "VALUES (?, ?, ?, ?, 'researcher')",
                (f"{handle}@example.org", handle, handle.title(), "unused"),
            )
            conn.commit()
            return cur.lastrowid
        finally:
            conn.close()


def signed_in(app, handle):
    uid = add_user(app, handle)
    c = app.test_client()
    with c.session_transaction() as sess:
        sess["user_id"] = uid
    return c


@pytest.fixture
def admin(app):
    return signed_in(app, "editor")


def payload(**overrides):
    data = {
        "organization": "Northwind Pilot Lab",
        "contact_name": "Private Contact",
        "email": "private-inquiry@example.org",
        "inquiry_type": "funder",
        "message": "We would like to discuss a pilot partnership.",
    }
    data.update(overrides)
    return data


def submit(client, db_path, **overrides):
    response = client.post("/partner", data=payload(**overrides))
    assert response.status_code == 303, response.get_data(as_text=True)
    return query(db_path, "SELECT id FROM partner_inquiries ORDER BY id DESC LIMIT 1")[0]["id"]


def inquiry(db_path, iid):
    return query(db_path, "SELECT * FROM partner_inquiries WHERE id = ?", (iid,))[0]


def test_footer_links_to_public_inquiry_form(client):
    home = client.get("/").get_data(as_text=True)
    assert 'href="/partner"' in home
    assert "Partner with the lab" in home
    assert "/admin/inquiries" not in home
    page = client.get("/partner")
    assert page.status_code == 200
    html = page.get_data(as_text=True)
    for field in ("organization", "contact_name", "email", "inquiry_type", "message", "csrf_token"):
        assert f'name="{field}"' in html
    select = re.search(r'<select id="inquiry-type".*?</select>', html, re.S).group(0)
    options = re.findall(r'<option value="([^"]*)"', select)
    assert [o for o in options if o] == INQUIRY_TYPES


def test_signed_out_inquiry_is_stored_privately(client, db_path):
    iid = submit(client, db_path)
    row = inquiry(db_path, iid)
    assert row["organization"] == payload()["organization"]
    assert row["contact_name"] == payload()["contact_name"]
    assert row["email"] == payload()["email"]
    assert row["inquiry_type"] == "funder"
    assert row["message"] == payload()["message"]
    for path in ("/", "/partner", "/partner/thanks", "/suggest", "/sitemap.xml", "/api/metrics"):
        body = client.get(path).get_data(as_text=True)
        assert "private-inquiry@example.org" not in body
        assert "Private Contact" not in body
        assert "Northwind Pilot Lab" not in body
        assert "We would like to discuss a pilot partnership." not in body
    thanks = client.get("/partner/thanks").get_data(as_text=True)
    assert "received" in thanks.lower()


@pytest.mark.parametrize("overrides", [
    {"organization": " "},
    {"organization": "x" * 121},
    {"contact_name": ""},
    {"contact_name": "x" * 81},
    {"email": ""},
    {"email": "not-an-email"},
    {"inquiry_type": ""},
    {"inquiry_type": "investor"},
    {"message": ""},
    {"message": "x" * 2001},
    {"organization": "bad" + chr(0) + "org"},
])
def test_invalid_inquiries_are_rejected(client, db_path, overrides):
    r = client.post("/partner", data=payload(**overrides))
    assert r.status_code == 400
    assert query(db_path, "SELECT COUNT(*) FROM partner_inquiries")[0][0] == 0


def test_review_queue_forbidden_to_public_and_non_admin(app, client, admin, db_path):
    submit(client, db_path)
    member = signed_in(app, "member")

    public_get = client.get("/admin/inquiries")
    assert public_get.status_code == 302
    assert "/login" in public_get.headers["Location"]
    assert member.get("/admin/inquiries").status_code == 403

    for visitor in (client, member):
        body = visitor.get("/admin/inquiries", follow_redirects=True).get_data(as_text=True)
        assert "private-inquiry@example.org" not in body
        assert "Private Contact" not in body
        assert "Northwind Pilot Lab" not in body

    queue = admin.get("/admin/inquiries")
    assert queue.status_code == 200
    html = queue.get_data(as_text=True)
    assert "private-inquiry@example.org" in html
    assert "Private Contact" in html
    assert "Northwind Pilot Lab" in html
    assert "We would like to discuss a pilot partnership." in html
    assert "no-store" in queue.headers["Cache-Control"]
    assert queue.headers["X-Robots-Tag"] == "noindex, nofollow"
    assert "/admin/inquiries" in admin.get("/").get_data(as_text=True)


def test_production_without_admins_denies_review(app, admin, db_path, client):
    submit(client, db_path)
    app.config.update(PRODUCTION=True, ADMIN_HANDLES="", CSRF_ENABLED=False)
    assert admin.get("/admin/inquiries").status_code == 403


def test_normal_signed_out_submit_passes_spam_protection_and_csrf(app, client, db_path, freeze_rate_limit_clock):
    app.config.update(CSRF_ENABLED=True, RATELIMIT_ENABLED=True)
    page = client.get("/partner").get_data(as_text=True)
    token = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
    key = re.search(r'name="submission_key" value="([^"]+)"', page).group(1)
    data = payload(csrf_token=token, submission_key=key, contact_website="")
    r = client.post("/partner", data=data)
    assert r.status_code == 303
    assert r.headers["Location"].endswith("/partner/thanks")
    assert len(query(db_path, "SELECT * FROM partner_inquiries")) == 1

    assert client.post("/partner", data=data).status_code == 303
    assert len(query(db_path, "SELECT * FROM partner_inquiries")) == 1


def test_csrf_required_for_inquiry(app, client, db_path):
    app.config["CSRF_ENABLED"] = True
    assert client.post("/partner", data=payload()).status_code == 400
    assert client.post("/partner", data=payload(csrf_token="wrong")).status_code == 400
    assert query(db_path, "SELECT COUNT(*) FROM partner_inquiries")[0][0] == 0


def test_honeypot_discards_spam(app, client, db_path, freeze_rate_limit_clock):
    app.config["RATELIMIT_ENABLED"] = True
    r = client.post("/partner", data=payload(contact_website="https://spam.example"))
    assert r.status_code == 303
    assert query(db_path, "SELECT COUNT(*) FROM partner_inquiries")[0][0] == 0


def test_rate_limit_blocks_excess_inquiries_per_ip(app, client, db_path, freeze_rate_limit_clock):
    app.config["RATELIMIT_ENABLED"] = True
    for i in range(5):
        assert client.post("/partner", data=payload(organization=f"Org {i}")).status_code == 303
    other_session = app.test_client()
    limited = other_session.post("/partner", data=payload(organization="One too many"))
    assert limited.status_code == 429
    assert int(limited.headers["Retry-After"]) > 0
    assert "One too many" in limited.get_data(as_text=True)
    assert len(query(db_path, "SELECT * FROM partner_inquiries")) == 5

    different_ip = app.test_client().post(
        "/partner", data=payload(organization="Another visitor"),
        environ_overrides={"REMOTE_ADDR": "192.0.2.10"},
    )
    assert different_ip.status_code == 303


def test_review_queue_escapes_submitted_content(client, admin, db_path):
    submit(
        client, db_path,
        organization="<script>alert(1)</script>",
        message="<img src=x onerror=alert(1)>",
    )
    body = admin.get("/admin/inquiries").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in body
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in body
    assert "<img src=x onerror=alert(1)>" not in body


def test_migration_from_v8_is_idempotent_and_preserves_data(client, app, db_path):
    conn = sqlite3.connect(db_path)
    conn.execute("DROP TABLE partner_inquiries")
    conn.execute("UPDATE schema_meta SET value = '8' WHERE key = 'schema_version'")
    conn.commit()
    conn.close()

    with app.app_context():
        init_db()
    iid = submit(client, db_path)
    with app.app_context():
        assert init_db() == "no changes"
        init_db()
    assert SCHEMA_VERSION == 13
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = 'schema_version'")[0][0] == "13"
    tables = {row[0] for row in query(db_path, "SELECT name FROM sqlite_master WHERE type='table'")}
    assert "partner_inquiries" in tables
    assert inquiry(db_path, iid)["email"] == payload()["email"]


def test_postgres_schema_and_insert_support_inquiries():
    statements = [s for s in PG_SCHEMA_STATEMENTS if "CREATE TABLE IF NOT EXISTS partner_inquiries" in s]
    assert len(statements) == 1
    assert "SERIAL PRIMARY KEY" in statements[0]
    sql, wants_id = prepare_postgres_sql("INSERT INTO partner_inquiries (organization) VALUES (?)")
    assert wants_id and "RETURNING id" in sql
