"""Homepage first impression: plain-language featured shortlist, derived date, social proof."""
from __future__ import annotations

import re
import sqlite3
from datetime import date

from app import create_app
from app.atlas import catalog_updated_label, featured_outside_contribution, select_featured_problem
from app.config import FEATURED_PROBLEM_SHORTLIST, TestConfig
from app.db import get_db
from conftest import query

HFC_SLUG = "phasing-down-super-polluting-hfc-refrigerants-with-low-gwp-and-efficient-cooling"
LEAD_SLUG = "replacing-lead-drinking-water-pipes-faster-with-predictive-mapping-and-lower-cost-removal"
UPDATED_RE = re.compile(r"Updated ([A-Z][a-z]{2} \d{1,2}, \d{4})")


def seeded(db_path, **overrides):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True, **overrides)
    return app, app.test_client()


def execute(db_path, sql, params=()):
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(sql, params)
        conn.commit()
    finally:
        conn.close()


def signup(client, handle, display_name, role="researcher"):
    return client.post("/signup", data={
        "email": f"{handle}@example.org",
        "handle": handle,
        "display_name": display_name,
        "role_type": role,
        "password": "password123",
        "password_confirm": "password123",
    })


def test_shortlist_has_plain_language_catalog_slugs(db_path):
    seeded(db_path)
    assert 6 <= len(FEATURED_PROBLEM_SHORTLIST) <= 8
    assert FEATURED_PROBLEM_SHORTLIST[0] == "antimicrobial-resistance"
    assert LEAD_SLUG in FEATURED_PROBLEM_SHORTLIST
    rows = {
        row["slug"]: row
        for row in query(
            db_path,
            "SELECT p.slug, p.title, "
            "(SELECT COUNT(*) FROM problem_media pm WHERE pm.problem_id = p.id AND pm.media_type = 'image') AS images "
            "FROM problems p",
        )
    }
    for slug in FEATURED_PROBLEM_SHORTLIST:
        assert slug in rows, slug
        assert rows[slug]["images"] >= 1, slug
        title = rows[slug]["title"]
        assert "GWP" not in title
        assert "HFC" not in title
        assert len(title) < 90


def test_featured_slug_stays_on_shortlist_unless_pinned(db_path):
    app, client = seeded(db_path)
    html = client.get("/").get_data(as_text=True)
    featured_html = html.split("Featured problem", 1)[1][:1200]
    assert "Antimicrobial resistance" in featured_html
    assert "HFC refrigerants" not in featured_html
    with app.app_context():
        for week in range(1, 54):
            featured = select_featured_problem(get_db(), today=date.fromisocalendar(2026, week, 1))
            assert featured["slug"] in FEATURED_PROBLEM_SHORTLIST
            assert featured["featured_pinned"] is False
        current = select_featured_problem(get_db(), today=date(2026, 12, 29))
    assert current["slug"] == "antimicrobial-resistance"


def test_featured_problem_slug_pin_overrides_shortlist(db_path):
    app, client = seeded(db_path, FEATURED_PROBLEM_SLUG=HFC_SLUG)
    html = client.get("/").get_data(as_text=True)
    featured_html = html.split("Featured problem", 1)[1][:1200]
    assert "hydrofluorocarbon (HFC) refrigerants" in featured_html
    with app.app_context():
        featured = select_featured_problem(get_db())
    assert featured["slug"] == HFC_SLUG
    assert featured["featured_pinned"] is True


def test_missing_shortlist_slugs_are_skipped(db_path):
    app, _client = seeded(
        db_path,
        FEATURED_PROBLEM_SHORTLIST=(
            "this-slug-is-not-in-the-catalog",
            "antimicrobial-resistance",
            LEAD_SLUG,
        ),
    )
    with app.app_context():
        featured = select_featured_problem(get_db(), today=date(2026, 12, 29))
    assert featured["slug"] == "antimicrobial-resistance"

    execute(db_path, "DELETE FROM problems WHERE slug = ?", ("antimicrobial-resistance",))
    app, client = seeded(
        db_path,
        FEATURED_PROBLEM_SHORTLIST=(
            "this-slug-is-not-in-the-catalog",
            "antimicrobial-resistance",
            LEAD_SLUG,
        ),
    )
    html = client.get("/").get_data(as_text=True)
    assert "Featured problem" in html
    with app.app_context():
        featured = select_featured_problem(get_db(), today=date(2026, 12, 29))
    assert featured["slug"] == LEAD_SLUG


def test_missing_entire_shortlist_falls_back_safely(db_path):
    app, client = seeded(
        db_path,
        FEATURED_PROBLEM_SHORTLIST=("missing-one", "missing-two"),
    )
    html = client.get("/").get_data(as_text=True)
    assert "Featured problem" in html
    with app.app_context():
        featured = select_featured_problem(get_db())
    assert featured is not None
    assert featured["slug"]


def test_homepage_date_is_derived_from_catalog_timestamps(db_path):
    app, client = seeded(db_path)
    stamp = "2026-11-02T12:00:00Z"
    execute(db_path, "UPDATE problems SET created_at = ?, updated_at = ?", (stamp, stamp))
    execute(db_path, "UPDATE research_notes SET created_at = ?, updated_at = ?", (stamp, stamp))
    execute(db_path, "UPDATE problem_media SET created_at = ?", (stamp,))

    home = client.get("/").get_data(as_text=True)
    assert "Updated Nov 2, 2026" in home
    assert "Most of the catalog was updated Nov 2, 2026" in home
    assert "Dec 27, 2026" not in home
    with app.app_context():
        assert catalog_updated_label(get_db()) == "Nov 2, 2026"

    later = "2026-12-15T08:30:00Z"
    execute(
        db_path,
        "UPDATE problems SET updated_at = ? WHERE slug = ?",
        (later, "antimicrobial-resistance"),
    )
    home = client.get("/").get_data(as_text=True)
    match = UPDATED_RE.search(home)
    assert match is not None
    assert match.group(1) == "Dec 15, 2026"
    assert "Nov 2, 2026" not in home
    with app.app_context():
        assert catalog_updated_label(get_db()) == "Dec 15, 2026"

    note_later = "2026-12-20T09:00:00Z"
    execute(
        db_path,
        "UPDATE research_notes SET updated_at = ? WHERE id = (SELECT MIN(id) FROM research_notes)",
        (note_later,),
    )
    home = client.get("/").get_data(as_text=True)
    assert "Updated Dec 20, 2026" in home


def test_homepage_date_line_omitted_without_reliable_timestamps(db_path):
    app, client = seeded(db_path)
    execute(db_path, "UPDATE problems SET created_at = '', updated_at = ''")
    execute(db_path, "UPDATE research_notes SET created_at = '', updated_at = ''")
    execute(db_path, "UPDATE problem_media SET created_at = ''")
    home = client.get("/").get_data(as_text=True)
    assert UPDATED_RE.search(home) is None
    assert "Most of the catalog was updated" not in home
    with app.app_context():
        assert catalog_updated_label(get_db()) == ""


def test_social_proof_absent_without_outside_contributions(db_path):
    app, client = seeded(db_path)
    html = client.get("/").get_data(as_text=True)
    assert "Credited contribution" not in html
    assert "Maya Chen" not in html
    assert 'class="voice"' not in html
    with app.app_context():
        assert featured_outside_contribution(get_db()) is None


def test_social_proof_absent_for_admin_and_seed_notes(db_path):
    app, client = seeded(db_path, ADMIN_HANDLES="curator")
    signup(client, "curator", "Lab Curator")
    problem_id = query(db_path, "SELECT id FROM problems WHERE slug = 'antimicrobial-resistance'")[0]["id"]
    execute(
        db_path,
        "INSERT INTO research_notes (problem_id, title, note_type, content, source_url, author, created_at, updated_at) "
        "VALUES (?, ?, 'Research Note', ?, NULL, ?, ?, ?)",
        (
            problem_id,
            "Curator note on diagnostics",
            "A curator wrote this editorial note.",
            "Lab Curator",
            "2026-12-28T10:00:00Z",
            "2026-12-28T10:00:00Z",
        ),
    )
    execute(
        db_path,
        "INSERT INTO research_notes (problem_id, title, note_type, content, source_url, author, created_at, updated_at) "
        "VALUES (?, ?, 'Research Note', ?, NULL, ?, ?, ?)",
        (
            problem_id,
            "Seeded editorial note",
            "Human Progress Lab editors added this note.",
            "Human Progress Lab",
            "2026-12-28T11:00:00Z",
            "2026-12-28T11:00:00Z",
        ),
    )
    html = client.get("/").get_data(as_text=True)
    assert "Credited contribution" not in html
    assert "Lab Curator" not in html
    with app.app_context():
        assert featured_outside_contribution(get_db()) is None


def test_social_proof_shows_registered_outside_contributor(db_path):
    app, client = seeded(db_path, ADMIN_HANDLES="curator")
    signup(client, "ada_notes", "Ada Okonkwo", role="researcher")
    problem_id = query(db_path, "SELECT id FROM problems WHERE slug = 'antimicrobial-resistance'")[0]["id"]
    posted = client.post(
        f"/problems/{problem_id}/threads",
        data={
            "thread_type": "discussion",
            "title": "Clinic diagnostics still decide who gets the right antibiotic",
            "body": (
                "In the clinics I work with, treatment still starts before anyone knows "
                "whether the infection is bacterial. A cheap same-day test would change that."
            ),
            "source_url": "https://example.org/amr-diagnostics",
        },
        follow_redirects=True,
    )
    assert posted.status_code == 200
    thread = query(
        db_path,
        "SELECT id FROM threads WHERE title = ?",
        ("Clinic diagnostics still decide who gets the right antibiotic",),
    )[0]
    import sqlite3
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("UPDATE threads SET review_status = 'published' WHERE id = ?", (thread["id"],))
        conn.execute(
            "UPDATE community_reviews SET status = 'approved' WHERE item_type = 'thread' AND item_id = ?",
            (thread["id"],),
        )
        conn.commit()
    finally:
        conn.close()
    html = client.get("/").get_data(as_text=True)
    assert 'class="voice"' in html
    assert "Credited contribution" in html
    assert "Ada Okonkwo" in html
    assert "researcher" in html
    assert "cheap same-day test" in html
    assert f"/problems/antimicrobial-resistance/threads/{thread['id']}" in html
    assert "Maya Chen" not in html.split("Credited contribution", 1)[1][:800]
    with app.app_context():
        contribution = featured_outside_contribution(get_db())
    assert contribution["display_name"] == "Ada Okonkwo"
    assert contribution["role"] == "researcher"
