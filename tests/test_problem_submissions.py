"""Public problem suggestions and curator review."""
import json
import re
import sqlite3

import pytest

from app import create_app
from app.config import TestConfig
from app.db import SCHEMA_VERSION, connect, init_db, prepare_postgres_sql, PG_SCHEMA_STATEMENTS
from app.submissions import DOMAINS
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
        "title": "Affordable cooling during extreme heat",
        "why_it_matters": "Older adults and outdoor workers face growing health risks during heat waves.",
        "domain": "Climate",
        "source_links": "https://example.org/heat" + chr(10) + "https://example.org/cooling",
        "name": "Private Submitter",
        "email": "private-submitter@example.org",
    }
    data.update(overrides)
    return data


def submit(client, db_path, **overrides):
    response = client.post("/suggest", data=payload(**overrides))
    assert response.status_code == 303, response.get_data(as_text=True)
    return query(db_path, "SELECT id FROM problem_submissions ORDER BY id DESC LIMIT 1")[0]["id"]


def existing_problem(admin, db_path, title="Existing heat problem"):
    r = admin.post("/problems", data={
        "title": title, "description": "An existing catalog entry.", "domain": "Climate",
    })
    assert r.status_code == 302
    return query(db_path, "SELECT * FROM problems WHERE title = ?", (title,))[0]


def submission(db_path, sid):
    return query(db_path, "SELECT * FROM problem_submissions WHERE id = ?", (sid,))[0]


def review(client, sid, action, **extra):
    return client.post(f"/admin/submissions/{sid}/review", data={"action": action, **extra})


def test_catalog_links_to_public_form_with_ten_domains(client):
    home = client.get("/").get_data(as_text=True)
    assert 'href="/suggest"' in home
    assert "Suggest a problem" in home
    assert "/admin/submissions" not in home
    page = client.get("/suggest")
    assert page.status_code == 200
    html = page.get_data(as_text=True)
    for field in ("title", "why_it_matters", "domain", "source_links", "name", "email", "csrf_token"):
        assert f'name="{field}"' in html
    select = re.search(r'<select id="suggest-domain".*?</select>', html, re.S).group(0)
    options = re.findall(r'<option value="([^"]*)"', select)
    assert len(DOMAINS) == 10
    assert [o.replace("&amp;", "&") for o in options if o] == DOMAINS


def test_domains_match_seeded_catalog(tmp_path):
    path = tmp_path / "seeded.db"
    create_app(TestConfig, DATABASE=str(path), SEED_SAMPLE_DATA=True)
    assert sorted(r[0] for r in query(path, "SELECT DISTINCT domain FROM problems")) == DOMAINS


def test_signed_out_submission_is_pending_and_not_public(client, db_path):
    sid = submit(client, db_path)
    row = submission(db_path, sid)
    assert row["status"] == "pending"
    assert row["title"] == payload()["title"]
    assert row["why_it_matters"] == payload()["why_it_matters"]
    assert row["domain"] == "Climate"
    assert json.loads(row["source_links"]) == ["https://example.org/heat", "https://example.org/cooling"]
    assert row["submitter_name"] == "Private Submitter"
    assert row["submitter_email"] == "private-submitter@example.org"
    assert query(db_path, "SELECT COUNT(*) FROM problems")[0][0] == 0
    for path in ("/", "/?q=Affordable", "/sitemap.xml"):
        body = client.get(path).get_data(as_text=True)
        assert payload()["title"] not in body
        assert "private-submitter@example.org" not in body
    assert client.get("/problems/affordable-cooling-during-extreme-heat").status_code == 404
    thanks = client.get("/suggest/thanks").get_data(as_text=True)
    assert "sent for review" in thanks


def test_optional_fields_can_be_omitted_and_public_status_is_ignored(client, db_path):
    r = client.post("/suggest", data={
        "title": "Anonymous suggestion", "why_it_matters": "It affects many people.",
        "domain": "Health", "status": "approved",
    })
    assert r.status_code == 303
    row = query(db_path, "SELECT * FROM problem_submissions")[0]
    assert row["status"] == "pending"
    assert row["submitter_name"] is None and row["submitter_email"] is None
    assert json.loads(row["source_links"]) == []
    assert query(db_path, "SELECT COUNT(*) FROM problems")[0][0] == 0


@pytest.mark.parametrize("overrides", [
    {"title": " "},
    {"title": "x" * 201},
    {"why_it_matters": ""},
    {"why_it_matters": "x" * 5001},
    {"domain": ""},
    {"domain": "Made up"},
    {"source_links": "javascript:alert(1)"},
    {"source_links": "ftp://example.org/file"},
    {"source_links": "http://[invalid"},
    {"source_links": chr(10).join(f"https://example.org/{i}" for i in range(6))},
    {"email": "not-an-email"},
    {"name": "x" * 81},
    {"title": "bad" + chr(0) + "title"},
])
def test_invalid_submissions_are_rejected(client, db_path, overrides):
    r = client.post("/suggest", data=payload(**overrides))
    assert r.status_code == 400
    assert query(db_path, "SELECT COUNT(*) FROM problem_submissions")[0][0] == 0
    assert query(db_path, "SELECT COUNT(*) FROM problems")[0][0] == 0


def test_review_queue_forbidden_to_public_and_non_admin(app, client, admin, db_path):
    sid = submit(client, db_path)
    target = existing_problem(admin, db_path)
    member = signed_in(app, "member")

    public_get = client.get("/admin/submissions")
    assert public_get.status_code == 302
    assert "/login" in public_get.headers["Location"]
    assert member.get("/admin/submissions").status_code == 403

    for visitor in (client, member):
        for action in ("approve", "reject", "duplicate"):
            r = review(visitor, sid, action, duplicate_of_id=str(target["id"]))
            assert r.status_code == 403
        assert "private-submitter@example.org" not in visitor.get("/admin/submissions", follow_redirects=True).get_data(as_text=True)

    assert submission(db_path, sid)["status"] == "pending"
    assert query(db_path, "SELECT COUNT(*) FROM problems")[0][0] == 1
    assert client.get(f"/admin/submissions/{sid}/review").status_code == 405

    queue = admin.get("/admin/submissions")
    assert queue.status_code == 200
    assert "private-submitter@example.org" in queue.get_data(as_text=True)
    assert "no-store" in queue.headers["Cache-Control"]
    assert "/admin/submissions" in admin.get("/").get_data(as_text=True)


def test_production_without_admins_denies_review(app, client, admin, db_path):
    sid = submit(client, db_path)
    app.config.update(PRODUCTION=True, ADMIN_HANDLES="", CSRF_ENABLED=False)
    with admin.session_transaction() as sess:
        sess["csrf_token"] = "token"
    assert admin.get("/admin/submissions").status_code == 403
    assert review(admin, sid, "approve", csrf_token="token").status_code == 403
    assert submission(db_path, sid)["status"] == "pending"


def test_approve_creates_listed_problem_once(client, admin, db_path):
    sid = submit(client, db_path)
    r = review(admin, sid, "approve")
    assert r.status_code == 303
    row = submission(db_path, sid)
    assert row["status"] == "approved"
    assert row["reviewed_by"] is not None and row["reviewed_at"]
    problems = query(db_path, "SELECT * FROM problems")
    assert len(problems) == 1
    p = problems[0]
    assert p["id"] == row["approved_problem_id"]
    assert p["title"] == payload()["title"]
    assert p["description"] == payload()["why_it_matters"]
    assert p["domain"] == "Climate"
    assert p["status"] == "Open" and p["stage"] == "Exploring"
    assert payload()["title"] in client.get("/").get_data(as_text=True)
    detail = client.get(f"/problems/{p['slug']}")
    assert detail.status_code == 200
    body = detail.get_data(as_text=True)
    assert "https://example.org/heat" in body
    assert "Private Submitter" not in body
    assert "private-submitter@example.org" not in body
    assert p["slug"] in client.get("/sitemap.xml").get_data(as_text=True)

    review(admin, sid, "approve")
    review(admin, sid, "reject")
    assert len(query(db_path, "SELECT * FROM problems")) == 1
    assert submission(db_path, sid)["status"] == "approved"

    approved = admin.get("/admin/submissions?status=approved").get_data(as_text=True)
    assert "edit_problem=1" in approved
    edited = admin.post(f"/problems/{p['id']}/edit", data={
        "title": p["title"], "description": "Refined by a curator.", "domain": "Climate",
        "status": "Open", "priority": "High",
    })
    assert edited.status_code == 302
    assert query(db_path, "SELECT description FROM problems WHERE id = ?", (p["id"],))[0][0] == "Refined by a curator."


def test_admin_can_edit_before_approval_and_keep_sources_private(client, admin, db_path):
    sid = submit(client, db_path)
    review(admin, sid, "approve", title="Refined cooling problem", description="Refined explanation.",
           domain="Energy", status="Researching", priority="High", publish_sources="no")
    p = query(db_path, "SELECT * FROM problems")[0]
    assert (p["title"], p["description"], p["domain"], p["status"], p["priority"]) == (
        "Refined cooling problem", "Refined explanation.", "Energy", "Researching", "High")
    assert query(db_path, "SELECT COUNT(*) FROM research_notes")[0][0] == 0
    assert submission(db_path, sid)["title"] == payload()["title"]


def test_invalid_approval_leaves_submission_pending(client, admin, db_path):
    sid = submit(client, db_path)
    review(admin, sid, "approve", title="")
    review(admin, sid, "approve", domain="Unknown")
    assert review(admin, sid, "publish").status_code == 400
    assert submission(db_path, sid)["status"] == "pending"
    assert query(db_path, "SELECT COUNT(*) FROM problems")[0][0] == 0


def test_failed_approval_rolls_back(client, admin, db_path, monkeypatch):
    sid = submit(client, db_path)

    def fail(*args, **kwargs):
        raise RuntimeError("simulated failure")

    monkeypatch.setattr("app.submissions.insert_problem", fail)
    review(admin, sid, "approve")
    assert submission(db_path, sid)["status"] == "pending"
    assert query(db_path, "SELECT COUNT(*) FROM problems")[0][0] == 0


def test_reject_and_duplicate_stay_unlisted(client, admin, db_path):
    target = existing_problem(admin, db_path)
    rejected = submit(client, db_path, title="Rejected unique suggestion")
    duplicate = submit(client, db_path, title="Duplicate unique suggestion")

    review(admin, rejected, "reject", review_note="Not enough detail.")
    review(admin, duplicate, "duplicate")
    assert submission(db_path, duplicate)["status"] == "pending"
    review(admin, duplicate, "duplicate", duplicate_of_id="999999")
    assert submission(db_path, duplicate)["status"] == "pending"
    review(admin, duplicate, "duplicate", duplicate_of_id=str(target["id"]))

    assert submission(db_path, rejected)["status"] == "rejected"
    dup = submission(db_path, duplicate)
    assert dup["status"] == "duplicate" and dup["duplicate_of_id"] == target["id"]

    # Final decisions cannot later publish these submissions.
    review(admin, rejected, "approve")
    review(admin, duplicate, "approve")
    assert [p["id"] for p in query(db_path, "SELECT id FROM problems")] == [target["id"]]
    home = client.get("/").get_data(as_text=True)
    sitemap = client.get("/sitemap.xml").get_data(as_text=True)
    for title in ("Rejected unique suggestion", "Duplicate unique suggestion"):
        assert title not in home
    assert "rejected-unique-suggestion" not in sitemap
    assert "duplicate-unique-suggestion" not in sitemap
    assert "Not enough detail." in admin.get("/admin/submissions?status=rejected").get_data(as_text=True)
    assert target["title"] in admin.get("/admin/submissions?status=duplicate").get_data(as_text=True)


def test_normal_signed_out_submit_passes_spam_protection_and_csrf(app, client, db_path, freeze_rate_limit_clock):
    app.config.update(CSRF_ENABLED=True, RATELIMIT_ENABLED=True)
    page = client.get("/suggest").get_data(as_text=True)
    token = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
    key = re.search(r'name="submission_key" value="([^"]+)"', page).group(1)
    data = payload(csrf_token=token, submission_key=key, contact_website="")
    r = client.post("/suggest", data=data)
    assert r.status_code == 303
    assert r.headers["Location"].endswith("/suggest/thanks")
    assert len(query(db_path, "SELECT * FROM problem_submissions")) == 1

    # Repeating the same form does not create a second queue entry.
    assert client.post("/suggest", data=data).status_code == 303
    assert len(query(db_path, "SELECT * FROM problem_submissions")) == 1


def test_csrf_required_for_submission_and_review(app, client, admin, db_path):
    sid = submit(client, db_path)
    app.config["CSRF_ENABLED"] = True
    assert client.post("/suggest", data=payload()).status_code == 400
    assert client.post("/suggest", data=payload(csrf_token="wrong")).status_code == 400
    assert review(admin, sid, "approve").status_code == 400
    assert len(query(db_path, "SELECT * FROM problem_submissions")) == 1
    assert submission(db_path, sid)["status"] == "pending"


def test_honeypot_discards_spam(app, client, db_path, freeze_rate_limit_clock):
    app.config["RATELIMIT_ENABLED"] = True
    r = client.post("/suggest", data=payload(contact_website="https://spam.example"))
    assert r.status_code == 303
    assert query(db_path, "SELECT COUNT(*) FROM problem_submissions")[0][0] == 0


def test_rate_limit_blocks_excess_submissions_per_ip(app, client, db_path, freeze_rate_limit_clock):
    app.config["RATELIMIT_ENABLED"] = True
    for i in range(5):
        assert client.post("/suggest", data=payload(title=f"Suggestion {i}")).status_code == 303
    # A new session from the same IP is still limited.
    other_session = app.test_client()
    limited = other_session.post("/suggest", data=payload(title="One too many"))
    assert limited.status_code == 429
    assert int(limited.headers["Retry-After"]) > 0
    assert "One too many" in limited.get_data(as_text=True)
    assert len(query(db_path, "SELECT * FROM problem_submissions")) == 5

    different_ip = app.test_client().post(
        "/suggest", data=payload(title="Another visitor"),
        environ_overrides={"REMOTE_ADDR": "192.0.2.10"},
    )
    assert different_ip.status_code == 303


def test_review_queue_escapes_submitted_content(client, admin, db_path):
    submit(client, db_path, title="<script>alert(1)</script>", why_it_matters="<img src=x onerror=alert(1)>")
    body = admin.get("/admin/submissions").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in body
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in body
    assert "<img src=x onerror=alert(1)>" not in body


def test_migration_from_v7_is_idempotent_and_preserves_data(client, admin, app, db_path):
    target = existing_problem(admin, db_path)
    conn = sqlite3.connect(db_path)
    conn.execute("DROP TABLE problem_submissions")
    conn.execute("UPDATE schema_meta SET value = '7' WHERE key = 'schema_version'")
    conn.commit()
    conn.close()

    with app.app_context():
        init_db()
    sid = submit(client, db_path)
    with app.app_context():
        assert init_db() == "no changes"
        init_db()
    assert SCHEMA_VERSION == 14
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = 'schema_version'")[0][0] == "14"
    assert submission(db_path, sid)["status"] == "pending"
    assert query(db_path, "SELECT title FROM problems WHERE id = ?", (target["id"],))[0][0] == target["title"]


def test_postgres_schema_and_insert_support_submissions():
    statements = [s for s in PG_SCHEMA_STATEMENTS if "CREATE TABLE IF NOT EXISTS problem_submissions" in s]
    assert len(statements) == 1
    assert "SERIAL PRIMARY KEY" in statements[0]
    sql, wants_id = prepare_postgres_sql("INSERT INTO problem_submissions (title) VALUES (?)")
    assert wants_id and "RETURNING id" in sql
