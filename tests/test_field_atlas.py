"""Field Atlas theme, fonts, featured dossier, signup, and open-call counts."""
from datetime import date
from pathlib import Path

from app import create_app
from app.atlas import framing_section, iso_week_tuple, select_featured_problem, split_overview
from app.config import TestConfig
from app.db import get_db
from conftest import query

ROOT = Path(__file__).resolve().parent.parent
CSS = (ROOT / "app" / "static" / "style.css").read_text()
FONTS = ROOT / "app" / "static" / "fonts"


def seeded(db_path, **overrides):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True, **overrides)
    return app, app.test_client()


def test_field_atlas_theme_tokens_and_light_chrome(db_path):
    _app, client = seeded(db_path)
    html = client.get("/").get_data(as_text=True)
    assert 'content="#F8F5EE"' in html
    assert 'name="color-scheme" content="light"' in html
    assert "--paper: #F8F5EE" in CSS
    assert "--ink: #161614" in CSS
    assert "--terra: #9E3F24" in CSS
    assert "--olive: #3F5E43" in CSS
    assert "--rule: #DDD6C8" in CSS
    assert "color-scheme: light" in CSS
    assert "#0a0c10" not in CSS
    assert "Newsreader" in CSS and "Libre Franklin" in CSS and "IBM Plex Mono" in CSS


def test_self_hosted_fonts_and_strict_csp(db_path):
    _app, client = seeded(db_path)
    home = client.get("/")
    html = home.get_data(as_text=True)
    csp = home.headers["Content-Security-Policy"]
    assert "font-src 'self'" in csp
    assert "script-src 'self'" in csp
    assert "fonts.googleapis.com" not in html
    assert "fonts.gstatic.com" not in html
    for name in (
        "newsreader-400.woff2",
        "newsreader-500.woff2",
        "newsreader-400-italic.woff2",
        "libre-franklin-400.woff2",
        "libre-franklin-600.woff2",
        "ibm-plex-mono-400.woff2",
    ):
        assert (FONTS / name).is_file()
        assert client.get(f"/static/fonts/{name}").status_code == 200
    assert (FONTS / "OFL-newsreader.txt").is_file()
    assert (FONTS / "OFL-libre-franklin.txt").is_file()
    assert (FONTS / "OFL-ibm-plex-mono.txt").is_file()
    assert "<script>" not in html
    assert "onclick=" not in html


def test_weekly_featured_dossier_rotation_and_env_pin(db_path):
    from app.config import FEATURED_PROBLEM_SHORTLIST

    app, client = seeded(db_path)
    html = client.get("/").get_data(as_text=True)
    assert "Featured problem" in html
    with app.app_context():
        first = select_featured_problem(get_db(), today=date.fromisocalendar(2026, 10, 1))
        second = select_featured_problem(get_db(), today=date.fromisocalendar(2026, 11, 1))
        again = select_featured_problem(get_db(), today=date.fromisocalendar(2026, 10, 1))
        current = select_featured_problem(get_db(), today=date.fromisocalendar(2026, 53, 1))
    assert first and second and again and current
    assert first["slug"] == again["slug"]
    assert first["slug"] in FEATURED_PROBLEM_SHORTLIST
    assert second["slug"] in FEATURED_PROBLEM_SHORTLIST
    assert first["slug"] != second["slug"]
    assert current["slug"] == "antimicrobial-resistance"
    assert first["priority"] in ("Critical", "High")
    assert iso_week_tuple(date.fromisocalendar(2026, 10, 1)) == (2026, 10)

    pinned_app, pinned_client = seeded(db_path, FEATURED_PROBLEM_SLUG="antimicrobial-resistance")
    pinned = pinned_client.get("/").get_data(as_text=True)
    assert "Antimicrobial resistance" in pinned.split("Featured problem", 1)[1][:800]
    with pinned_app.app_context():
        featured = select_featured_problem(get_db())
    assert featured["slug"] == "antimicrobial-resistance"
    assert featured["featured_pinned"] is True


def test_signup_why_join_panel_and_open_call_context(db_path):
    _app, client = seeded(db_path)
    plain = client.get("/signup").get_data(as_text=True)
    assert "What you can do" in plain
    assert "Why join Human Progress Lab" not in plain
    assert "Answer an open question with a sourced note, credited to you." in plain
    assert "Add your work or a sourced answer, with your name on it" in plain
    assert "See open questions where a short sourced answer is still needed" in plain
    assert "Create an account to answer:" not in plain
    assert "Create account" in plain

    call = query(
        db_path,
        "SELECT oc.id, oc.title, oc.brief_hint FROM open_calls oc "
        "JOIN problems p ON p.id = oc.problem_id "
        "WHERE p.slug = 'antimicrobial-resistance' ORDER BY oc.id LIMIT 1",
    )[0]
    html = client.get(
        "/signup",
        query_string={"next": f"/problems/antimicrobial-resistance?call_id={call['id']}#new-thread"},
    ).get_data(as_text=True)
    assert "What you can do" in html
    assert "Create a free account to post your answer on Antimicrobial resistance" in html
    assert "You chose this open question" not in html
    assert "Create an account to answer:" not in html
    assert f"<h2>{call['title']}</h2>" not in html


def test_open_calls_hide_zero_claimed_and_answered_counts(db_path):
    _app, client = seeded(db_path)
    html = client.get("/open-questions").get_data(as_text=True)
    total_open = query(db_path, "SELECT COUNT(*) AS c FROM open_calls WHERE status = 'open'")[0]["c"]
    assert f"{total_open} open question" in html
    assert 'class="filters open-calls-filters"' in html
    filters = html.split('class="filters open-calls-filters"', 1)[1].split("</form>", 1)[0]
    assert 'name="domain"' not in filters or 'type="hidden" name="domain"' in filters
    assert "<select name=\"domain\">" not in html
    heading = html.split('class="catalog-head listhead"', 1)[1].split("</div>", 1)[0]
    assert f"{total_open} open question" in heading
    chips = html.split('aria-label="Filter open questions by status"', 1)[1].split("</nav>", 1)[0]
    assert "chip-count" not in chips
    assert "Claimed 0" not in html
    assert "Answered 0" not in html
    claimed = client.get("/open-questions", query_string={"status": "claimed"}).get_data(as_text=True)
    assert "See questions that need answers" in claimed
    answered = client.get("/open-questions", query_string={"status": "answered"}).get_data(as_text=True)
    assert "No questions have been answered yet. Yours could be the first." in answered
    assert "See questions that need answers" in answered


def test_problem_detail_does_not_repeat_intro_paragraph(db_path):
    _app, client = seeded(db_path)
    html = client.get("/problems/antimicrobial-resistance").get_data(as_text=True)
    description = query(
        db_path, "SELECT description FROM problems WHERE slug = 'antimicrobial-resistance'"
    )[0]["description"]
    summary, why = split_overview(description)
    heading, body = framing_section(why)
    assert html.count(summary) == 1
    if why:
        assert body in html
        assert heading in html
        if heading == "Existing work":
            assert "Existing work:" not in html
    else:
        # A single overview paragraph is not copied again under Why it matters.
        assert html.count(description) == 1


def test_homepage_catalog_login_and_mobile_menu(db_path):
    _app, client = seeded(db_path)
    html = client.get("/").get_data(as_text=True)
    assert 'id="catalog"' in html
    assert 'href="/login"' in html
    assert ">Log in</a>" in html
    assert ">Join the lab</a>" in html
    assert "<summary" in html and "Menu" in html
    assert "Progress Brief" in html
    domain = client.get("/?domain=Health").get_data(as_text=True)
    assert 'id="catalog"' in domain
    assert "Health" in domain


def test_homepage_masthead_tagline(db_path):
    _app, client = seeded(db_path)
    html = client.get("/").get_data(as_text=True)
    tagline = "AI on humanity's hardest problems. Real progress, tracked in the open."
    assert tagline in html
    assert "A field atlas of real human problems, their bottlenecks, and the notes still missing." not in html
    assert "Aiming AI, science, and builders at real human problems" not in html
    assert f'<h1 class="deck">{tagline}</h1>' in html
