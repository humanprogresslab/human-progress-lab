"""Dec 28 Field Atlas content, SEO, copy, and catalog-sync review fixes."""
from __future__ import annotations

import re
import sqlite3
from html import unescape

from app import create_app
from app.atlas import framing_section, split_overview
from app.config import TestConfig
from app.content_review import (
    AGROCARES_NEW_BODY,
    AGROCARES_OLD_BODIES,
    AGROCARES_SLUG,
    AGROCARES_TITLE,
    NOTE_REWRITES_V2,
    apply_content_review_fixes,
)
from app.db import connect, init_db
from app.seo import first_sentence
from conftest import query

MASTHEAD = (
    "Aiming AI, science, and builders at real human problems — "
    "tracking bottlenecks, breakthroughs, and where help is needed."
)
GENERIC_META = "See what's blocking progress and how to contribute."
META_RE = re.compile(
    r'<meta (?:name|property)="(?:description|og:description|twitter:description)" content="([^"]*)">'
)
EXISTING_WORK_HINTS = (
    "clearing landmines",
    "recycling sorting",
    "algae outbreaks",
    "road traffic",
    "ocean shipping",
    "antiviral drugs that work against many viruses",
    "unknown infections",
    "industrial factory heat",
    "malaria",
    "sickle cell",
    "outbreak vaccines",
    "turning seawater into drinking water",
    "far-uvc",
    "hydrofluorocarbon (hfc) refrigerants",
    "snakebite",
    "severe bleeding after childbirth",
    "lead",
    "pfas",
    "fishmeal",
    "coral reefs",
    "jet fuel",
    "textile-to-textile",
    "deoxyribonucleic acid (dna)",
    "dyslexia",
    "biological artificial intelligence (ai) design",
    "illegal, unreported",
)
PROTECTED_NOTES = {
    "scaling-sustainable-aviation-fuel-beyond-waste-oils-with-e-fuels-and-atj": None,
    "breeding-climate-and-stress-tolerant-staple-crops-with-genome-editing": "Pusa Rice DST1",
    "decarbonizing-ocean-shipping-with-green-methanol-ammonia-and-wind-propulsion": "Maersk",
}


def _seeded(db_path, **overrides):
    return create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True, **overrides)


def _meta(html: str) -> list[str]:
    return [unescape(value) for value in META_RE.findall(html)]


def test_p0_signup_about_homepage_footer_and_problem_join(db_path):
    client = _seeded(db_path).test_client()
    signup = client.get("/signup").get_data(as_text=True)
    assert "Answer an open question with a sourced note, credited to you." in signup
    assert "See open questions where a short sourced answer is still needed" in signup
    assert "Put your paper, startup, or project on the map for collaborators and funders" in signup
    assert "Add your work or a sourced answer, with your name on it" in signup
    assert "Follow problems, breakthroughs, and grants" not in signup
    assert "Get the Weekly Progress Brief" not in signup
    assert "Create an account to write a credited, sourced note, share work already underway, or flag a blocker." in signup
    assert "Help catalog and accelerate progress on real human problems." not in signup

    about = client.get("/about").get_data(as_text=True)
    assert (
        "The point is to aim AI, science, and builders at outcomes that improve people's lives, "
        "and to judge progress by those outcomes rather than by benchmarks."
    ) in about
    assert "aim science and AI at outcomes" not in about

    home = client.get("/").get_data(as_text=True)
    assert "See which bottlenecks are still open, who is already working on them, and where a pilot could help." in home
    assert "Partner with the lab →" in home
    assert "Compare domains by open calls, then partner with the lab on a pilot." not in home
    assert MASTHEAD in home
    assert ">Join the lab</a>" in home
    assert "Progress Brief" in home
    assert "Weekly Progress Brief" not in home
    assert "Occasional email updates on new problems, real progress, and where help is needed. The first issue is coming soon." in home
    assert "Occasional, high-signal updates:" not in home

    embed = _seeded(
        db_path,
        SUBSTACK_URL="https://humanprogresslab.substack.com",
        SUBSTACK_MODE="embed",
    ).test_client().get("/").get_data(as_text=True)
    assert "Progress Brief" in embed
    assert "Form not loading? " in embed
    assert "Subscribe on Substack" in embed
    assert "Or <a href=\"/signup\">join the lab</a> to write credited notes" in embed
    assert "Join the lab</a> to add your role" not in embed

    slug = "antimicrobial-resistance"
    detail = client.get(f"/problems/{slug}").get_data(as_text=True)
    assert "Working on this problem? " in detail
    assert "Join</a> to add your work, share a blocker, or write a sourced note." in detail
    assert "add your work or follow updates" not in detail
    assert f'href="/signup?next=/problems/{slug}"' in detail

    signup_next = client.get("/signup", query_string={"next": f"/problems/{slug}"}).get_data(as_text=True)
    assert f'name="next" value="/problems/{slug}"' in signup_next
    created = client.post("/signup", data={
        "email": "join-back@example.org",
        "display_name": "Join Back",
        "role_type": "researcher",
        "password": "password123",
        "next": f"/problems/{slug}",
        "csrf_token": _csrf(client, f"/signup?next=/problems/{slug}"),
    }, follow_redirects=False)
    assert created.status_code == 302
    assert created.headers["Location"].endswith(f"/problems/{slug}")

    evil = client.get("/signup", query_string={"next": "https://evil.example/phish"}).get_data(as_text=True)
    assert 'name="next" value=""' in evil or 'name="next" value="/"' in evil
    blocked = client.post("/signup", data={
        "email": "evil-next@example.org",
        "display_name": "Evil Next",
        "role_type": "researcher",
        "password": "password123",
        "next": "https://evil.example/phish",
        "csrf_token": _csrf(client, "/signup"),
    }, follow_redirects=False)
    assert blocked.status_code == 302
    assert "evil.example" not in blocked.headers["Location"]
    assert blocked.headers["Location"].startswith("/")


def _csrf(client, path):
    html = client.get(path).get_data(as_text=True)
    match = re.search(r'name="csrf_token" value="([^"]+)"', html)
    assert match, path
    return match.group(1)


def test_existing_work_heading_replaces_why_it_matters_prefix(db_path):
    client = _seeded(db_path).test_client()
    rows = query(db_path, "SELECT slug, title, description FROM problems ORDER BY id")
    affected = []
    for row in rows:
        _summary, why = split_overview(row["description"])
        heading, body = framing_section(why)
        html = client.get(f"/problems/{row['slug']}").get_data(as_text=True)
        if (why or "").startswith("Existing work:"):
            affected.append(row)
            assert heading == "Existing work"
            assert ">Existing work</h2>" in html
            assert "Existing work:" not in html
            assert body
            assert body[:40] in unescape(html)
            framing = html.split('class="framing-title">', 1)[1].split("</section>", 1)[0]
            assert "Why it matters" not in framing
        elif why:
            assert heading == "Why it matters"
    assert len(affected) == 39
    titles = " ".join(row["title"].lower() + " " + row["slug"] for row in affected)
    for hint in EXISTING_WORK_HINTS:
        assert hint in titles, hint


def test_all_problem_pages_use_first_sentence_meta_descriptions(db_path):
    client = _seeded(db_path).test_client()
    rows = query(db_path, "SELECT slug, title, description FROM problems ORDER BY id")
    assert len(rows) == 95
    generic = []
    for row in rows:
        html = client.get(f"/problems/{row['slug']}").get_data(as_text=True)
        descriptions = _meta(html)
        assert len(descriptions) >= 3, row["slug"]
        expected = first_sentence(row["description"])
        assert expected, row["slug"]
        assert expected.endswith((".", "!", "?"))
        for desc in descriptions:
            if GENERIC_META in desc:
                generic.append(row["slug"])
            assert desc == expected, (row["slug"], desc, expected)
            assert "…" not in desc and "..." not in desc
    assert generic == []


def test_terminology_core_meta_and_edition_line(db_path):
    client = _seeded(db_path).test_client()
    home = client.get("/").get_data(as_text=True)
    assert "Featured problem · " in home
    assert "Featured dossier" not in home
    assert "Read problem →" in home
    assert "Read dossier →" not in home
    assert "How to use the lab" in home
    assert "How to use the Atlas" not in home
    assert "Public problem catalog · " in home
    assert " problems · " in home
    assert " open questions" in home
    assert "Public Problem Catalog" not in home
    assert re.search(r"Updated [A-Z][a-z]{2} \d{1,2}, \d{4}", home)
    assert "Updated 27 December" not in home
    assert 'content="A field atlas of real human problems. See the bottlenecks, the breakthroughs, and where AI, science, and builders can help."' in home

    about = client.get("/about").get_data(as_text=True)
    assert 'content="Why Human Progress Lab tracks real human problems, how notes are reviewed, and how researchers, builders, and funders can take part."' in about

    signup = client.get("/signup").get_data(as_text=True)
    assert 'content="Join Human Progress Lab to write credited, sourced notes on real human problems."' in signup

    partner = client.get("/partner").get_data(as_text=True)
    assert 'content="Partner, fund, or sponsor work on a cataloged human problem. No account is needed, and inquiries stay private."' in partner
    assert "Three ways to partner" in partner
    assert "Example partnership" in partner
    assert partner.count("Three ways to partner") == 1

    open_questions = client.get("/open-questions").get_data(as_text=True)
    assert 'content="Answer specific unanswered questions on real human problems in our catalog. A short sourced answer helps researchers, builders, and funders see what to work on next."' in open_questions
    assert "Open questions" in open_questions
    assert "we haven’t" in open_questions

    catalog_link = "Browse all open questions →"
    assert catalog_link in home
    detail = client.get("/problems/antimicrobial-resistance").get_data(as_text=True)
    assert "Open questions on this problem" in detail
    assert "notes we'd like written" not in detail
    empty_slug = query(
        db_path,
        "SELECT p.slug FROM problems p "
        "WHERE NOT EXISTS (SELECT 1 FROM threads t WHERE t.problem_id = p.id AND t.deleted_at IS NULL) "
        "ORDER BY p.id LIMIT 1",
    )[0]["slug"]
    empty = client.get(f"/problems/{empty_slug}").get_data(as_text=True)
    assert "Add a post (log in needed)" in empty
    assert ">Contribute to this problem</a>" not in empty
    assert "Community posts" in empty

    suggest = client.get("/suggest").get_data(as_text=True)
    assert "Who is affected, what is missing today, and what progress would look like." in suggest
    assert "what would progress look like?" not in suggest


def test_fragment_note_titles_and_agrocares_body_are_complete_sentences(db_path):
    _seeded(db_path)
    for item in NOTE_REWRITES_V2:
        rows = query(
            db_path,
            "SELECT n.title, n.content FROM research_notes n "
            "JOIN problems p ON p.id = n.problem_id WHERE p.slug = ?",
            (item["slug"],),
        )
        titles = {row["title"] for row in rows}
        for old in item["old_titles"]:
            assert old not in titles
        from plain_copy import shown_note_title

        shown = shown_note_title(item["slug"], item["new_title"])
        assert item["new_title"] in titles or shown in titles
        match = next(row for row in rows if row["title"] in {item["new_title"], shown})
        body = (match["content"] or "").strip()
        from plain_copy import shown_note_content

        shown_body = shown_note_content(item["slug"], item["new_title"], item["new_content"])
        assert body in ("", item["new_content"], shown_body)
    agro = query(
        db_path,
        "SELECT content FROM research_notes n JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ? AND n.title = ?",
        (AGROCARES_SLUG, AGROCARES_TITLE),
    )[0]
    assert agro["content"] == AGROCARES_NEW_BODY


def test_existing_db_rows_upgrade_note_titles_and_agrocares_body(db_path):
    _seeded(db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    for item in NOTE_REWRITES_V2:
        problem_id = conn.execute("SELECT id FROM problems WHERE slug = ?", (item["slug"],)).fetchone()[0]
        from plain_copy import shown_note_title

        current_title = item["new_title"]
        current = conn.execute(
            "SELECT id FROM research_notes WHERE problem_id = ? AND title = ?",
            (problem_id, current_title),
        ).fetchone()
        if current is None:
            current_title = shown_note_title(item["slug"], item["new_title"])
            current = conn.execute(
                "SELECT id FROM research_notes WHERE problem_id = ? AND title = ?",
                (problem_id, current_title),
            ).fetchone()
        assert current, item["slug"]
        old_title = item["old_titles"][0]
        conn.execute(
            "UPDATE research_notes SET title = ?, content = ? WHERE id = ?",
            (old_title, old_title + ".", current[0]),
        )
    soil_id = conn.execute("SELECT id FROM problems WHERE slug = ?", (AGROCARES_SLUG,)).fetchone()[0]
    conn.execute(
        "UPDATE research_notes SET content = ? WHERE problem_id = ? AND title = ?",
        (AGROCARES_OLD_BODIES[0], soil_id, AGROCARES_TITLE),
    )
    conn.execute(
        "INSERT INTO problems (slug, title, description, domain, status, priority, stage, progress, created_at, updated_at) "
        "VALUES ('curator-kept-atlas', 'Curator kept atlas', 'Keep this row.', 'Health', 'Open', 'Low', 'Exploring', 5, '2026-12-28T00:00:00Z', '2026-12-28T00:00:00Z')"
    )
    before_problems = conn.execute("SELECT COUNT(*) FROM problems").fetchone()[0]
    conn.commit()
    conn.close()

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    for item in NOTE_REWRITES_V2:
        titles = {
            row["title"]
            for row in query(
                db_path,
                "SELECT n.title FROM research_notes n JOIN problems p ON p.id = n.problem_id WHERE p.slug = ?",
                (item["slug"],),
            )
        }
        from plain_copy import shown_note_title

        shown = shown_note_title(item["slug"], item["new_title"])
        assert item["new_title"] in titles or shown in titles
        assert item["old_titles"][0] not in titles
    agro = query(
        db_path,
        "SELECT content FROM research_notes n JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ? AND n.title = ?",
        (AGROCARES_SLUG, AGROCARES_TITLE),
    )[0]
    assert agro["content"] == AGROCARES_NEW_BODY
    assert query(db_path, "SELECT COUNT(*) AS c FROM problems")[0]["c"] == before_problems
    assert query(db_path, "SELECT title FROM problems WHERE slug = 'curator-kept-atlas'")[0]["title"] == (
        "Curator kept atlas"
    )
    with app.app_context():
        assert init_db() == "no changes"


def test_protected_claims_and_masthead_are_unchanged(db_path):
    client = _seeded(db_path).test_client()
    home = client.get("/").get_data(as_text=True)
    assert MASTHEAD in home
    assert f'<h1 class="deck">{MASTHEAD}</h1>' in home
    for slug, needle in PROTECTED_NOTES.items():
        html = client.get(f"/problems/{slug}").get_data(as_text=True)
        assert html
        if needle:
            assert needle in html
    aviation = query(
        db_path,
        "SELECT n.title, n.content FROM research_notes n JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ?",
        ("scaling-sustainable-aviation-fuel-beyond-waste-oils-with-e-fuels-and-atj",),
    )
    rice = query(
        db_path,
        "SELECT n.title, n.content FROM research_notes n JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ?",
        ("breeding-climate-and-stress-tolerant-staple-crops-with-genome-editing",),
    )
    ships = query(
        db_path,
        "SELECT n.title, n.content FROM research_notes n JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ?",
        ("decarbonizing-ocean-shipping-with-green-methanol-ammonia-and-wind-propulsion",),
    )
    assert any("Pusa Rice DST1" in ((row["title"] or "") + (row["content"] or "")) for row in rice)
    assert any("Maersk" in ((row["title"] or "") + (row["content"] or "")) for row in ships)
    assert aviation


def test_csp_and_content_review_direct_apply_stay_idempotent(db_path):
    app = _seeded(db_path)
    client = app.test_client()
    home = client.get("/")
    csp = home.headers["Content-Security-Policy"]
    assert "script-src 'self'" in csp
    assert "font-src 'self'" in csp
    conn = connect(str(db_path))
    try:
        assert apply_content_review_fixes(conn) == []
        conn.commit()
    finally:
        conn.close()
