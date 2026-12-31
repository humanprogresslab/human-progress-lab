"""Live-site UX fixes: problem-page order, open calls, homepage, partner, signup, polish."""
import re
from pathlib import Path

from app import create_app
from app.config import TestConfig
from conftest import ensure_signed_in, query

ROOT = Path(__file__).resolve().parent.parent
CSS = (ROOT / "app" / "static" / "style.css").read_text()


def seeded(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    return app, app.test_client()


def test_problem_page_section_order(db_path):
    _app, client = seeded(db_path)
    html = client.get("/problems/antimicrobial-resistance").get_data(as_text=True)
    markers = [
        "Back to catalog",
        'id="media"',
        'id="bottleneck"',
        'id="open-calls"',
        'id="existing-work"',
        'id="cite"',
        'id="discussions"',
    ]
    positions = [html.index(marker) for marker in markers]
    assert positions == sorted(positions)
    assert "Top bottleneck" in html
    assert html.index('id="media"') < html.index('id="bottleneck"')
    assert html.index('id="bottleneck"') < html.index('id="open-calls"')
    assert html.index('id="open-calls"') < html.index('id="notes-heading"')
    assert html.index("Share or cite this problem") > html.index("Media &amp; visuals")
    assert html.index("Where things stand") < html.index("Share or cite this problem")
    overview = html.split("<h1", 1)[1].split("</h1>", 1)[1]
    summary = overview.split('class="overview', 1)[1].split("</p>", 1)[0]
    if "Why it matters" in html:
        why = html.split("Why it matters", 1)[1][:400]
        assert summary.strip() not in why


def test_open_calls_starters_search_pagination_and_single_status_control(db_path):
    _app, client = seeded(db_path)
    html = client.get("/open-questions").get_data(as_text=True)
    assert "Starter questions across domains" in html
    starter_block = html.split('aria-label="Starter open questions"', 1)[1].split("</ol>", 1)[0]
    starter_domains = re.findall(r'<span class="eyebrow-domain">([^<]+)</span>', starter_block)
    assert 4 <= len(starter_domains) <= 6
    assert len(set(starter_domains)) == len(starter_domains)
    assert "150–400 words" in html or "150-400 words" in html
    assert "display name" in html.lower()
    assert "Example:" in html
    assert 'name="q"' in html
    assert html.count('name="status"') == 1
    assert 'aria-label="Filter open questions by status"' in html
    assert "<select name=\"status\">" not in html
    page_cards = html.split('aria-label="Open questions"', 1)[1]
    assert page_cards.count('class="open-call open-call-') <= 20
    total_open = query(db_path, "SELECT COUNT(*) AS c FROM open_calls WHERE status = 'open'")[0]["c"]
    assert total_open > 20
    assert f"{total_open} open question" in html
    assert "Page 1 of" in html
    title_re = r'<h3 class="open-call-title">(?:<a href="[^"]+"[^>]*>)?([^<]+)'
    starter_titles = set(re.findall(title_re, starter_block))
    listed_titles = set(re.findall(title_re, page_cards))
    assert starter_titles.isdisjoint(listed_titles)
    page2 = client.get("/open-questions?page=2").get_data(as_text=True)
    assert "Page 2 of" in page2
    first_titles = set(re.findall(title_re, page_cards))
    second_titles = set(re.findall(
        title_re,
        page2.split('aria-label="Open questions"', 1)[1],
    ))
    assert first_titles
    assert second_titles
    assert first_titles.isdisjoint(second_titles)

    search = client.get("/open-questions", query_string={"q": "antibiotic"}).get_data(as_text=True)
    assert "antibiotic" in search.lower()
    assert "Starter questions across domains" not in search
    assert search.count('class="open-call open-call-') <= 20


def test_homepage_role_links_pagination_open_call_counts_and_catalog_anchor(db_path):
    _app, client = seeded(db_path)
    html = client.get("/").get_data(as_text=True)
    assert 'href="/open-questions"' in html
    assert "Researchers" in html and "Builders" in html and "Funders" in html
    assert 'href="/#catalog"' in html or 'href="/?#' not in html
    assert "Builders" in html
    assert 'href="/partner"' in html
    assert 'id="catalog"' in html
    assert 'action="/#catalog"' in html
    assert html.count('class="problem-card-title"') == 12
    assert "Page 1 of" in html
    page2 = client.get("/?page=2").get_data(as_text=True)
    assert page2.count('class="problem-card-title"') == 12
    first = set(re.findall(r'class="problem-card-title"><a href="[^"]+">([^<]+)</a>', html))
    second = set(re.findall(r'class="problem-card-title"><a href="[^"]+">([^<]+)</a>', page2))
    assert first.isdisjoint(second)
    assert "open question" in html
    assert "photo" not in html.split('<section class="problem-list"', 1)[1].split("</section>", 1)[0]
    assert 'class="status-text' not in html.split('<section class="problem-list"', 1)[1]
    assert "An editorial estimate of how widely working solutions reach the people affected" in html
    open_calls = query(db_path, "SELECT COUNT(*) AS c FROM open_calls WHERE status <> 'answered'")[0]["c"]
    assert f"{open_calls} open questions" in html
    assert 'stat-label">Solved' not in html
    filtered = client.get("/?q=antibiotic").get_data(as_text=True)
    assert 'action="/#catalog"' in filtered
    assert "Antimicrobial resistance" in filtered


def test_partner_intro_avoids_founder_language(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path))
    html = app.test_client().get("/partner").get_data(as_text=True)
    assert "Three ways to partner" in html
    assert "Partner" in html and "Fund" in html and "Sponsor a pilot" in html
    assert "Example:" in html
    assert "replies by email" in html.lower()
    lowered = html.lower()
    for banned in ("sumit", "founder", "startup", "start-up", "company he is starting"):
        assert banned not in lowered
    form_at = html.index('aria-label="Partner inquiry form"')
    assert html.index("Three ways to partner") < form_at


def test_signup_open_call_context_and_inline_required_marks(db_path):
    _app, client = seeded(db_path)
    call = query(
        db_path,
        "SELECT oc.id, oc.title FROM open_calls oc JOIN problems p ON p.id = oc.problem_id "
        "WHERE p.slug = 'antimicrobial-resistance' ORDER BY oc.id LIMIT 1",
    )[0]
    target = f"/problems/antimicrobial-resistance?call_id={call['id']}#new-thread"
    html = client.get("/signup", query_string={"next": target}).get_data(as_text=True)
    assert "Create a free account to post your answer on Antimicrobial resistance" in html
    assert "You chose this open question" not in html
    assert "Create an account to answer:" not in html
    form = re.search(r'<form method="post".*?</form>', html, flags=re.S).group(0)
    assert "<label><span>Email <span class=\"req\">*</span></span>" in form
    assert "<label><span>Display name <span class=\"req\">*</span></span>" in form
    assert "<label><span>Which best describes you? <span class=\"req\">*</span></span>" in form
    assert "<label><span>Password <span class=\"req\">*</span></span>" in form
    plain = client.get("/signup").get_data(as_text=True)
    assert "Create an account to answer:" not in plain


def test_problem_page_related_breadcrumb_empty_discussion_and_newsletter(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    client = app.test_client()
    html = client.get("/problems/antimicrobial-resistance").get_data(as_text=True)
    related = html.split('id="related"', 1)[1].split("</section>", 1)[0]
    links = re.findall(r'<a href="/problems/[^"]+">', related)
    assert len(links) == 3
    assert 'href="/?domain=Health#catalog"' in html
    assert 'id="progress-brief"' in html
    assert "Follow progress on problems like this" not in html
    assert "You’ll finish subscribing on Substack." in html
    assert ".progress-note" in CSS

    ensure_signed_in(client)
    created = client.post("/problems", data={
        "title": "Quiet catalog problem",
        "description": "No discussion yet.",
        "domain": "Health",
        "status": "Open",
        "priority": "Low",
    })
    assert created.status_code == 302
    quiet = client.get("/problems/quiet-catalog-problem").get_data(as_text=True)
    discussions = quiet.split('id="discussions"', 1)[1].split('id="media"', 1)[0] if 'id="media"' in quiet.split('id="discussions"', 1)[1] else quiet.split('id="discussions"', 1)[1]
    assert 'aria-label="Sort threads"' not in discussions
    assert 'aria-label="Filter threads by type"' not in discussions
    assert "No community posts yet" in quiet
