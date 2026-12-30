"""Verified researcher Existing Work notes and public correction suggestions."""
from __future__ import annotations

import re

import pytest

from app import create_app
from app.config import TestConfig
from app.db import init_db
from app.seed_researcher_notes import (
    AMR_SLUG,
    HOUSING_SLUG,
    OUTTERSON_NOTE_AUTHORS,
    OUTTERSON_NOTE_CONTENT,
    OUTTERSON_NOTE_TITLE,
    OUTTERSON_NOTE_URL,
    PLESS_NOTE_AUTHORS,
    PLESS_NOTE_CONTENT,
    PLESS_NOTE_TITLE,
    PLESS_NOTE_URL,
    RESEARCHER_EXISTING_WORK_NOTES,
    RESEARCHER_NOTES_SEED_KEY,
)
from conftest import query


@pytest.fixture
def seeded(db_path):
    app = create_app(
        TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True, ADMIN_HANDLES="editor"
    )
    return app, app.test_client()


def _note(db_path, slug, title):
    rows = query(
        db_path,
        "SELECT n.* FROM research_notes n JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ? AND n.title = ?",
        (slug, title),
    )
    return rows[0] if rows else None


def _existing_work_notes(db_path, slug):
    return query(
        db_path,
        "SELECT n.id, n.title, n.note_type FROM research_notes n "
        "JOIN problems p ON p.id = n.problem_id WHERE p.slug = ? ORDER BY n.id",
        (slug,),
    )


def _add_user(app, handle):
    from app.db import connect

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


def _signed_in(app, handle):
    uid = _add_user(app, handle)
    client = app.test_client()
    with client.session_transaction() as sess:
        sess["user_id"] = uid
    return client


def _correction_payload(problem, note, **overrides):
    data = {
        "problem": problem,
        "note": str(note),
        "what_should_change": "The year in this note should be checked against the paper.",
        "source_url": "https://example.org/source",
        "email": "corrector@example.org",
    }
    data.update(overrides)
    return data


def test_verified_researcher_notes_are_seeded_with_exact_citation_fields(seeded, db_path):
    housing = _note(db_path, HOUSING_SLUG, PLESS_NOTE_TITLE)
    amr = _note(db_path, AMR_SLUG, OUTTERSON_NOTE_TITLE)
    assert housing is not None and amr is not None
    assert housing["note_type"] == "Existing Work"
    assert housing["author"] == PLESS_NOTE_AUTHORS
    assert housing["source_url"] == PLESS_NOTE_URL
    from plain_copy import shown_note_content

    assert housing["content"] == shown_note_content(HOUSING_SLUG, PLESS_NOTE_TITLE, PLESS_NOTE_CONTENT)
    assert "2026" in housing["content"]
    assert "American Council for an Energy-Efficient Economy (ACEEE)" in housing["content"]
    assert "20%" in housing["content"]
    assert "per square foot" in housing["content"]
    assert "$818/ft²" in housing["content"]
    assert "$678/ft²" in housing["content"]
    assert amr["note_type"] == "Existing Work"
    assert amr["author"] == OUTTERSON_NOTE_AUTHORS
    assert amr["source_url"] == OUTTERSON_NOTE_URL
    assert amr["content"] == shown_note_content(AMR_SLUG, OUTTERSON_NOTE_TITLE, OUTTERSON_NOTE_CONTENT)
    assert "2021" in amr["content"]
    assert "Health Affairs" in amr["content"]
    html = seeded[1].get(f"/problems/{HOUSING_SLUG}").get_data(as_text=True)
    assert PLESS_NOTE_TITLE in html
    assert PLESS_NOTE_URL in html
    amr_html = seeded[1].get(f"/problems/{AMR_SLUG}").get_data(as_text=True)
    assert OUTTERSON_NOTE_TITLE in amr_html
    assert OUTTERSON_NOTE_URL in amr_html


def test_researcher_note_seeding_is_idempotent(seeded, db_path):
    app = seeded[0]
    before = query(db_path, "SELECT COUNT(*) AS c FROM research_notes")[0]["c"]
    housing_before = query(
        db_path,
        "SELECT COUNT(*) AS c FROM research_notes n JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ? AND n.title = ?",
        (HOUSING_SLUG, PLESS_NOTE_TITLE),
    )[0]["c"]
    with app.app_context():
        assert init_db() == "no changes"
        init_db()
    after = query(db_path, "SELECT COUNT(*) AS c FROM research_notes")[0]["c"]
    assert after == before
    assert housing_before == 1
    assert query(
        db_path,
        "SELECT COUNT(*) AS c FROM research_notes n JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ? AND n.title = ?",
        (AMR_SLUG, OUTTERSON_NOTE_TITLE),
    )[0]["c"] == 1
    assert query(
        db_path, "SELECT value FROM schema_meta WHERE key = ?", (RESEARCHER_NOTES_SEED_KEY,)
    )[0]["value"] == "done"
    assert len(RESEARCHER_EXISTING_WORK_NOTES) == 2


def test_outdated_housing_summary_is_rewritten_without_touching_curator_edits(seeded, db_path):
    from app.seed_researcher_notes import PLESS_NOTE_CONTENT_V1

    app = seeded[0]
    housing = _note(db_path, HOUSING_SLUG, PLESS_NOTE_TITLE)
    conn_note_id = housing["id"]
    import sqlite3

    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE research_notes SET content = ? WHERE id = ?",
        (PLESS_NOTE_CONTENT_V1, conn_note_id),
    )
    conn.commit()
    conn.close()
    with app.app_context():
        init_db()
    refreshed = _note(db_path, HOUSING_SLUG, PLESS_NOTE_TITLE)
    from plain_copy import shown_note_content

    assert refreshed["content"] in {
        PLESS_NOTE_CONTENT,
        shown_note_content(HOUSING_SLUG, PLESS_NOTE_TITLE, PLESS_NOTE_CONTENT),
    }

    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE research_notes SET content = ? WHERE id = ?",
        ("Curator kept a custom housing summary.", conn_note_id),
    )
    conn.commit()
    conn.close()
    with app.app_context():
        assert init_db() == "no changes"
    kept = _note(db_path, HOUSING_SLUG, PLESS_NOTE_TITLE)
    assert kept["content"] == "Curator kept a custom housing summary."


def test_suggest_correction_link_renders_on_every_existing_work_note(seeded, db_path):
    client = seeded[1]
    for slug in (HOUSING_SLUG, AMR_SLUG):
        html = client.get(f"/problems/{slug}").get_data(as_text=True)
        notes = _existing_work_notes(db_path, slug)
        assert notes
        for note in notes:
            href = f"/suggest-correction?problem={slug}&amp;note={note['id']}"
            assert href in html
            article = re.search(
                rf'<article class="card note" id="note-{note["id"]}">([\s\S]*?)</article>',
                html,
            )
            assert article, note["id"]
            assert "Suggest a correction" in article.group(1)
            assert href in article.group(1)


def test_correction_form_is_prefilled_and_readonly(seeded, db_path):
    client = seeded[1]
    note = _note(db_path, HOUSING_SLUG, PLESS_NOTE_TITLE)
    page = client.get(
        "/suggest-correction",
        query_string={"problem": HOUSING_SLUG, "note": note["id"]},
    )
    assert page.status_code == 200
    html = page.get_data(as_text=True)
    assert 'name="csrf_token"' in html
    assert 'name="contact_website"' in html
    assert "Building affordable housing faster and at lower cost" in html
    assert PLESS_NOTE_TITLE in html
    assert "Suggest a correction to this note" in html
    assert "existing-work note" not in html.lower()
    assert "Our curators review every correction." in html
    assert re.search(r'id="correction-problem"[^>]*readonly', html)
    assert re.search(r'id="correction-note"[^>]*readonly', html)
    assert 'name="what_should_change"' in html
    assert 'name="source_url"' in html
    assert 'name="email"' in html
    assert "<script" not in html.lower() or "application/ld+json" in html


def test_signed_out_correction_is_pending_and_not_public(seeded, db_path):
    app, client = seeded
    note = _note(db_path, AMR_SLUG, OUTTERSON_NOTE_TITLE)
    before_content = note["content"]
    response = client.post(
        "/suggest-correction",
        data=_correction_payload(AMR_SLUG, note["id"]),
    )
    assert response.status_code == 303
    assert response.headers["Location"].endswith("/suggest-correction/thanks")
    rows = query(db_path, "SELECT * FROM note_correction_submissions")
    assert len(rows) == 1
    row = rows[0]
    assert row["status"] == "pending"
    assert row["note_id"] == note["id"]
    assert row["problem_slug"] == AMR_SLUG
    assert row["what_should_change"].startswith("The year")
    thanks = client.get("/suggest-correction/thanks")
    thanks_html = thanks.get_data(as_text=True)
    assert thanks.status_code == 200
    assert 'data-event="suggest_correction_submitted"' in thanks_html
    assert "Thanks — a curator will review your suggestion." in thanks_html
    again = client.get("/suggest-correction/thanks").get_data(as_text=True)
    assert 'data-event="suggest_correction_submitted"' not in again
    public = client.get(f"/problems/{AMR_SLUG}").get_data(as_text=True)
    assert "The year in this note should be checked against the paper." not in public
    assert "corrector@example.org" not in public
    refreshed = _note(db_path, AMR_SLUG, OUTTERSON_NOTE_TITLE)
    assert refreshed["content"] == before_content

    admin = _signed_in(app, "editor")
    queue = admin.get("/admin/submissions")
    assert queue.status_code == 200
    queue_html = queue.get_data(as_text=True)
    assert "The year in this note should be checked against the paper." in queue_html
    assert "corrector@example.org" in queue_html
    member = _signed_in(app, "member")
    assert member.get("/admin/submissions").status_code == 403


def test_reviewed_correction_does_not_change_the_note(seeded, db_path):
    app, client = seeded
    note = _note(db_path, HOUSING_SLUG, PLESS_NOTE_TITLE)
    client.post("/suggest-correction", data=_correction_payload(HOUSING_SLUG, note["id"]))
    correction_id = query(db_path, "SELECT id FROM note_correction_submissions")[0]["id"]
    admin = _signed_in(app, "editor")
    reviewed = admin.post(
        f"/admin/corrections/{correction_id}/review",
        data={"action": "reviewed", "review_note": "Checked the ACEEE page."},
    )
    assert reviewed.status_code == 303
    row = query(db_path, "SELECT * FROM note_correction_submissions WHERE id = ?", (correction_id,))[0]
    assert row["status"] == "reviewed"
    refreshed = _note(db_path, HOUSING_SLUG, PLESS_NOTE_TITLE)
    from plain_copy import shown_note_content

    assert refreshed["content"] in {
        PLESS_NOTE_CONTENT,
        shown_note_content(HOUSING_SLUG, PLESS_NOTE_TITLE, PLESS_NOTE_CONTENT),
    }
    public = client.get(f"/problems/{HOUSING_SLUG}").get_data(as_text=True)
    assert "The year in this note should be checked against the paper." not in public


def test_invalid_problem_or_note_returns_404(seeded, db_path):
    client = seeded[1]
    note = _note(db_path, HOUSING_SLUG, PLESS_NOTE_TITLE)
    other = _note(db_path, AMR_SLUG, OUTTERSON_NOTE_TITLE)
    assert client.get("/suggest-correction").status_code == 404
    assert client.get("/suggest-correction", query_string={"problem": HOUSING_SLUG}).status_code == 404
    assert client.get(
        "/suggest-correction", query_string={"problem": "missing-problem", "note": note["id"]}
    ).status_code == 404
    assert client.get(
        "/suggest-correction", query_string={"problem": HOUSING_SLUG, "note": "999999"}
    ).status_code == 404
    assert client.get(
        "/suggest-correction", query_string={"problem": HOUSING_SLUG, "note": other["id"]}
    ).status_code == 404
    assert client.get(
        "/suggest-correction", query_string={"problem": HOUSING_SLUG, "note": "abc"}
    ).status_code == 404
    posted = client.post(
        "/suggest-correction",
        data=_correction_payload("missing-problem", note["id"]),
    )
    assert posted.status_code == 404
    assert query(db_path, "SELECT COUNT(*) AS c FROM note_correction_submissions")[0]["c"] == 0


def test_correction_spam_protection_csrf_honeypot_and_rate_limit(seeded, db_path, freeze_rate_limit_clock):
    app, client = seeded
    note = _note(db_path, HOUSING_SLUG, PLESS_NOTE_TITLE)
    app.config.update(CSRF_ENABLED=True, RATELIMIT_ENABLED=True)
    page = client.get(
        "/suggest-correction",
        query_string={"problem": HOUSING_SLUG, "note": note["id"]},
    ).get_data(as_text=True)
    token = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
    key = re.search(r'name="submission_key" value="([^"]+)"', page).group(1)

    assert client.post(
        "/suggest-correction",
        data=_correction_payload(HOUSING_SLUG, note["id"]),
    ).status_code == 400
    assert query(db_path, "SELECT COUNT(*) AS c FROM note_correction_submissions")[0]["c"] == 0

    honeypot = client.post(
        "/suggest-correction",
        data=_correction_payload(
            HOUSING_SLUG, note["id"], csrf_token=token, contact_website="https://spam.example"
        ),
    )
    assert honeypot.status_code == 303
    assert query(db_path, "SELECT COUNT(*) AS c FROM note_correction_submissions")[0]["c"] == 0

    ok = client.post(
        "/suggest-correction",
        data=_correction_payload(
            HOUSING_SLUG, note["id"], csrf_token=token, submission_key=key, contact_website=""
        ),
    )
    assert ok.status_code == 303
    assert query(db_path, "SELECT COUNT(*) AS c FROM note_correction_submissions")[0]["c"] == 1
    repeat = client.post(
        "/suggest-correction",
        data=_correction_payload(
            HOUSING_SLUG, note["id"], csrf_token=token, submission_key=key, contact_website=""
        ),
    )
    assert repeat.status_code == 303
    assert query(db_path, "SELECT COUNT(*) AS c FROM note_correction_submissions")[0]["c"] == 1

    for i in range(4):
        extra = client.post(
            "/suggest-correction",
            data=_correction_payload(
                HOUSING_SLUG, note["id"], csrf_token=token,
                what_should_change=f"Please check figure {i}.",
            ),
        )
        assert extra.status_code == 303
    limited = client.post(
        "/suggest-correction",
        data=_correction_payload(
            HOUSING_SLUG, note["id"], csrf_token=token,
            what_should_change="One too many corrections.",
        ),
    )
    assert limited.status_code == 429
    assert int(limited.headers["Retry-After"]) > 0
    assert query(db_path, "SELECT COUNT(*) AS c FROM note_correction_submissions")[0]["c"] == 5


def test_thanks_page_emits_analytics_only_after_successful_submit(seeded, db_path):
    client = seeded[1]
    direct = client.get("/suggest-correction/thanks")
    assert direct.status_code == 200
    assert 'data-event="suggest_correction_submitted"' not in direct.get_data(as_text=True)

    note = _note(db_path, HOUSING_SLUG, PLESS_NOTE_TITLE)
    posted = client.post(
        "/suggest-correction",
        data=_correction_payload(HOUSING_SLUG, note["id"]),
    )
    assert posted.status_code == 303
    thanks = client.get("/suggest-correction/thanks")
    assert thanks.status_code == 200
    assert 'data-event="suggest_correction_submitted"' in thanks.get_data(as_text=True)
    reload_page = client.get("/suggest-correction/thanks")
    assert 'data-event="suggest_correction_submitted"' not in reload_page.get_data(as_text=True)

    honeypot = client.post(
        "/suggest-correction",
        data=_correction_payload(
            HOUSING_SLUG, note["id"], contact_website="https://spam.example"
        ),
    )
    assert honeypot.status_code == 303
    spam_thanks = client.get("/suggest-correction/thanks")
    assert 'data-event="suggest_correction_submitted"' not in spam_thanks.get_data(as_text=True)


@pytest.mark.parametrize("overrides", [
    {"what_should_change": ""},
    {"what_should_change": "x" * 4001},
    {"source_url": "javascript:alert(1)"},
    {"email": "not-an-email"},
])
def test_invalid_correction_fields_are_rejected(seeded, db_path, overrides):
    client = seeded[1]
    note = _note(db_path, HOUSING_SLUG, PLESS_NOTE_TITLE)
    response = client.post(
        "/suggest-correction",
        data=_correction_payload(HOUSING_SLUG, note["id"], **overrides),
    )
    assert response.status_code == 400
    assert query(db_path, "SELECT COUNT(*) AS c FROM note_correction_submissions")[0]["c"] == 0
