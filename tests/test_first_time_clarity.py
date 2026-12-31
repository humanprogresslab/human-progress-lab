"""First-time-visitor clarity fixes: approved P0 and P1 copy, layout, and filters."""
from __future__ import annotations

import re
from html import unescape

from app import create_app
from app.config import TestConfig
from conftest import query

MASTHEAD = "AI on humanity's hardest problems. Real progress, tracked in the open."
INTRO_BANNER = (
    "Human Progress Lab is a public map of real human problems. For each one, we track "
    "why it matters, what is blocking progress, who is working on it, and which questions "
    "still need answers."
)
HOME_PLAIN = (
    "Each problem page shows why it matters, what is blocking progress, who is already "
    "working on it, and the open questions that still need sourced answers."
)
EDITORIAL_NOTE = (
    "An editorial estimate of how widely working solutions reach the people affected — "
    "a rough guide, not a formal measured score."
)
SOURCED_NOTE = (
    "A sourced note is a short written answer (about 150–400 words) that links to the "
    "evidence behind it."
)
COMMUNITY_HEADING_RE = re.compile(r"<h2[^>]*>\s*Community posts\s*</h2>")
LOGGED_OUT_NOTICE = (
    "You’ll create a free account first, so your name stays credited on your answer."
)
EMPTY_POSTS = (
    "No community posts yet. The notes above were added by Human Progress Lab editors. "
    "Be the first researcher, builder, or funder to add yours."
)
STAGE_PHRASES = {
    "Exploring": "Just getting started — the problem and its bottlenecks are still being mapped",
    "Researching": "Early progress — active research is underway, but major gaps remain",
    "Prototyping": "Early solutions are being tested in prototypes",
    "Piloting": "Working solutions are being proven in field pilots",
    "Scaling": "Working solutions are spreading, but not to everyone yet",
}
STAGE_LABELS = {
    "Exploring": "Exploring",
    "Researching": "Research",
    "Prototyping": "Prototype",
    "Piloting": "Field pilot",
    "Scaling": "Scaling",
    "Solved": "Widespread",
}
OPEN_CALL_RE = re.compile(r"open calls?", re.I)
TAG_RE = re.compile(r"<[^>]+>")
DETAIL_WHY = (
    "Help map what’s blocking progress here. A short sourced answer (150–400 words) is reviewed, "
    "added to this problem’s public record, and credited to you."
)


def _seeded(db_path, **overrides):
    return create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True, **overrides)


def _visible(html: str) -> str:
    return unescape(TAG_RE.sub(" ", html))


def _assert_no_open_call(html: str, path: str) -> None:
    match = OPEN_CALL_RE.search(_visible(html))
    assert match is None, f"{path} still shows {match.group(0)!r}"


def test_p0_homepage_h1_intro_and_ctas(db_path):
    client = _seeded(db_path).test_client()
    html = client.get("/").get_data(as_text=True)
    problem_count = query(db_path, "SELECT COUNT(*) AS c FROM problems")[0]["c"]
    assert f'<h1 class="deck">{MASTHEAD}</h1>' in html
    assert html.count("<h1") == 1
    assert (
        f"This is a free, public catalog of {problem_count} real human problems. {HOME_PLAIN}"
        in html
    )
    assert 'href="#catalog">Browse the problems</a>' in html
    assert 'href="/open-questions">Answer an open question</a>' in html
    assert INTRO_BANNER not in html
    _assert_no_open_call(html, "/")


def test_p0_inner_page_intro_banner(db_path):
    client = _seeded(db_path).test_client()
    for path in (
        "/open-questions",
        "/suggest",
        "/partner",
        "/signup",
        "/login",
        "/problems/antimicrobial-resistance",
    ):
        html = client.get(path).get_data(as_text=True)
        assert INTRO_BANNER in html, path
        assert 'href="/about">What is this?</a>' in html, path
        _assert_no_open_call(html, path)
    about = client.get("/about").get_data(as_text=True)
    assert INTRO_BANNER not in about
    home = client.get("/").get_data(as_text=True)
    assert INTRO_BANNER not in home

    slugs = [row["slug"] for row in query(db_path, "SELECT slug FROM problems ORDER BY id")]
    assert len(slugs) == 97
    for slug in slugs:
        html = client.get(f"/problems/{slug}").get_data(as_text=True)
        assert INTRO_BANNER in html, slug
        _assert_no_open_call(html, f"/problems/{slug}")


def test_p0_stage_only_and_stage_filter(db_path):
    client = _seeded(db_path).test_client()
    home = client.get("/").get_data(as_text=True)
    assert 'name="stage"' in home
    assert ">All stages</option>" in home
    for label in ("Exploring", "Research", "Prototype", "Field pilot", "Scaling"):
        assert f">{label}</option>" in home
    assert 'name="status"' not in home.split('id="problems"', 1)[1].split("</form>", 1)[0]
    assert ">In progress</option>" not in home

    exploring = query(db_path, "SELECT COUNT(*) AS c FROM problems WHERE stage = 'Exploring'")[0]["c"]
    filtered = client.get("/?stage=Exploring").get_data(as_text=True)
    if exploring:
        assert f"{exploring} problem" in filtered
        assert "matching your filters" in filtered
    research = client.get("/?stage=Research").get_data(as_text=True)
    researching = query(db_path, "SELECT COUNT(*) AS c FROM problems WHERE stage = 'Researching'")[0]["c"]
    if researching:
        assert "matching your filters" in research

    status_kept = client.get("/?status=In+Progress")
    assert status_kept.status_code == 200
    bogus = client.get("/?status=not-a-status&stage=not-a-stage")
    assert bogus.status_code == 200

    detail = client.get("/problems/antimicrobial-resistance").get_data(as_text=True)
    header = detail.split('<article class="detail-header"', 1)[1].split("</article>", 1)[0]
    assert "status-text" not in header
    stand = detail.split("Where things stand", 1)[1].split("Share or cite this problem", 1)[0]
    assert "<dt>Status</dt>" not in stand
    assert "<dt>Community posts</dt>" in stand


def test_p0_estimated_progress_and_stage_phrases(db_path):
    client = _seeded(db_path).test_client()
    home = client.get("/").get_data(as_text=True)
    assert "Overall progress toward reaching everyone affected" not in home
    assert EDITORIAL_NOTE in home
    recent = home.split("Recently updated problems", 1)[1].split('id="catalog"', 1)[0]
    assert "% progress" in recent

    rows = query(db_path, "SELECT slug, stage, progress FROM problems ORDER BY id")
    seen_stages = set()
    for row in rows:
        html = client.get(f"/problems/{row['slug']}").get_data(as_text=True)
        label = STAGE_LABELS.get(row["stage"], row["stage"])
        pct = row["progress"] or 0
        assert f"Stage: {label}" in html, row["slug"]
        assert f"Stage: {label} · " not in html, row["slug"]
        assert f"Estimated progress: {pct}%" in html, row["slug"]
        phrase = STAGE_PHRASES.get(row["stage"])
        if phrase:
            assert phrase in html, row["slug"]
            seen_stages.add(row["stage"])
        assert "Overall progress toward reaching everyone affected" not in html
        assert EDITORIAL_NOTE in html
        assert DETAIL_WHY in html
    assert seen_stages


def test_p0_community_posts_and_logged_out_notice(db_path):
    app = _seeded(db_path)
    client = app.test_client()
    empty_slug = query(
        db_path,
        "SELECT p.slug FROM problems p "
        "WHERE NOT EXISTS (SELECT 1 FROM threads t WHERE t.problem_id = p.id AND t.deleted_at IS NULL) "
        "ORDER BY p.id LIMIT 1",
    )[0]["slug"]
    detail = client.get(f"/problems/{empty_slug}").get_data(as_text=True)
    assert EMPTY_POSTS in detail
    assert "Community posts" in detail
    assert len(COMMUNITY_HEADING_RE.findall(detail)) == 1
    assert "<h2>Add a post</h2>" not in detail
    assert "<h2>Your post</h2>" not in detail
    assert "Add a post (log in needed)" not in detail
    assert "Log in to post or comment." in detail
    assert "Discussion threads" not in detail
    assert LOGGED_OUT_NOTICE in detail
    assert "Answer this" in detail or "No open questions for this problem yet." in detail

    home = client.get("/").get_data(as_text=True)
    questions = client.get("/open-questions").get_data(as_text=True)
    assert LOGGED_OUT_NOTICE in home
    assert LOGGED_OUT_NOTICE in questions

    client.post("/signup", data={
        "email": "clarity@example.org",
        "display_name": "Clarity Writer",
        "role_type": "researcher",
        "password": "password123",
    })
    signed_detail = client.get(f"/problems/{empty_slug}").get_data(as_text=True)
    signed_home = client.get("/").get_data(as_text=True)
    signed_questions = client.get("/open-questions").get_data(as_text=True)
    assert LOGGED_OUT_NOTICE not in signed_detail
    assert LOGGED_OUT_NOTICE not in signed_home
    assert LOGGED_OUT_NOTICE not in signed_questions
    assert f"<h3>{EMPTY_POSTS}</h3>" in signed_detail
    assert "<h2>Your post</h2>" in signed_detail
    assert "<h2>Add a post</h2>" not in signed_detail
    assert 'href="#new-thread">Add a post</a>' in signed_detail
    assert "Add a post (log in needed)" not in signed_detail
    assert "Log in to post or comment." not in signed_detail
    assert "Answer this" in signed_detail or "No open questions for this problem yet." in signed_detail


def test_p1_sourced_note_signup_login_and_open_questions(db_path):
    client = _seeded(db_path).test_client()
    home = client.get("/").get_data(as_text=True)
    questions = client.get("/open-questions").get_data(as_text=True)
    assert SOURCED_NOTE not in home
    assert SOURCED_NOTE not in questions
    assert "Your sourced answer (150–400 words)" in home
    assert "short sourced answer (150–400 words)" in questions
    assert "Pick a question we still need answered and write a short answer with sources." in home

    chips = questions.split('aria-label="Filter open questions by status"', 1)[1].split("</nav>", 1)[0]
    assert "Claimed" not in chips
    claimed = client.get("/open-questions?status=claimed")
    assert claimed.status_code == 200
    claimed_html = claimed.get_data(as_text=True)
    assert "See questions that need answers" in claimed_html
    answered = client.get("/open-questions?status=answered").get_data(as_text=True)
    assert "No questions have been answered yet. Yours could be the first." in answered
    assert 'href="/open-questions">See questions that need answers</a>' in answered
    assert "No answered questions right now" not in answered

    signup = client.get("/signup").get_data(as_text=True)
    assert "<h1>Join Human Progress Lab</h1>" in signup
    assert "What you can do" in signup
    assert "Why join Human Progress Lab" not in signup
    assert "<h2>Create an account</h2>" not in signup
    assert "Join the lab" in signup
    assert "Answer an open question with a sourced note, credited to you." in signup
    assert "Add your work or a sourced answer, with your name on it" in signup
    assert "Follow the problems you care about through the Progress Brief on Substack" not in signup
    assert "(Shown next to your name on your notes, so readers know your perspective.)" in signup
    assert "Don’t want an account? Subscribe to the Progress Brief on" not in signup
    assert "Progress Brief" not in signup
    assert "After you create your account, notes and posts are reviewed before they appear publicly." in signup

    problem = query(
        db_path,
        "SELECT id, slug, title FROM problems WHERE slug = 'antimicrobial-resistance'",
    )[0]
    from_problem = client.get("/signup", query_string={"next": f"/problems/{problem['slug']}"}).get_data(as_text=True)
    assert f"You’re joining to contribute to: {problem['title']}" in from_problem
    assert "After you create your account, we’ll take you back to that problem." in from_problem
    from_id = client.get("/signup", query_string={"next": f"/problems/{problem['id']}"}).get_data(as_text=True)
    assert f"You’re joining to contribute to: {problem['title']}" in from_id

    login = client.get("/login").get_data(as_text=True)
    assert "Log in to write a sourced note, share your work, or add an update on a problem." in login
    assert "Email or username" in login
    assert "Email or handle" not in login


def test_p1_partner_suggest_footer_and_cite_order(db_path):
    client = _seeded(db_path).test_client()
    partner = client.get("/partner").get_data(as_text=True)
    assert "The Human Progress Lab team reviews inquiries privately and replies by email." in partner
    assert "curator" not in partner.lower()
    thanks = client.get("/partner/thanks").get_data(as_text=True)
    assert "curator" not in thanks.lower()

    suggest = client.get("/suggest").get_data(as_text=True)
    assert "Our editors review every suggestion before it is listed. If you leave your email, we’ll tell you whether it was added." in suggest

    home = client.get("/").get_data(as_text=True)
    assert "The first issue is coming soon." in home
    assert "Occasional email updates on new problems, real progress, and where help is needed." in home

    detail = client.get("/problems/antimicrobial-resistance").get_data(as_text=True)
    assert detail.index("Where things stand") < detail.index("Share or cite this problem")
    assert "Copy a link, a citation, or a small preview card to use in an article, brief, or website." in detail
    assert "Cite &amp; embed this problem" not in detail
    _assert_no_open_call(detail, "/problems/antimicrobial-resistance")
    _assert_no_open_call(home, "/")
    _assert_no_open_call(client.get("/signup").get_data(as_text=True), "/signup")
