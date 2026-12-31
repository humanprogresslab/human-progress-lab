"""Owner-approved mission, vision, and short-line copy."""
from __future__ import annotations

import re

from app import create_app
from app.config import TestConfig

SHORT_LINE = "AI on humanity's hardest problems. Real progress, tracked in the open."
MISSION = (
    "Put AI to work on humanity's most pressing problems: track real progress, "
    "and show where funding and talent are needed most."
)
VISION = (
    "A world where AI is measured by lives improved, not benchmarks, and money "
    "and builders flow to the problems that matter most."
)
OLD_FOOTER_TAGLINE = "Measured by tangible human progress, not benchmarks."
OLD_HOMEPAGE_PROMISE = (
    "Aiming AI, science, and builders at real human problems — "
    "tracking bottlenecks, breakthroughs, and where help is needed."
)
OLD_HOME_META = (
    "A field atlas of real human problems. See the bottlenecks, the breakthroughs, "
    "and where AI, science, and builders can help."
)
OLD_ABOUT_META = (
    "Why Human Progress Lab tracks real human problems, how notes are reviewed, "
    "and how researchers, builders, and funders can take part."
)
OTHER_PAGE_META = {
    "/signup": "Join Human Progress Lab to write credited, sourced notes on real human problems.",
    "/partner": "Partner, fund, or sponsor work on a cataloged human problem. No account is needed, and inquiries stay private.",
    "/open-questions": (
        "Answer specific unanswered questions on real human problems in our catalog. "
        "A short sourced answer helps researchers, builders, and funders see what to work on next."
    ),
    "/privacy": "How Human Progress Lab uses optional product analytics, what is counted, and how to contact the lab.",
    "/suggest": (
        "Suggest a problem for the Human Progress Lab catalog. No account is needed, "
        "and every suggestion is reviewed before it is listed."
    ),
}
JSON_LD_RE = re.compile(
    r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>',
    re.I | re.S,
)


def _client(db_path):
    return create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True).test_client()


def _meta(html, attr, name):
    match = re.search(rf'<meta {attr}="{re.escape(name)}" content="([^"]*)">', html)
    return match.group(1) if match else None


def _assert_share_descriptions(html, expected):
    assert _meta(html, "name", "description") == expected
    assert _meta(html, "property", "og:description") == expected
    assert _meta(html, "name", "twitter:description") == expected


def _assert_straight_apostrophes(*values):
    for value in values:
        assert "\u2018" not in value and "\u2019" not in value
        assert "'" in value or "humanity" not in value


def test_approved_strings_use_straight_apostrophes():
    _assert_straight_apostrophes(SHORT_LINE, MISSION)
    assert "humanity's" in SHORT_LINE
    assert "humanity's" in MISSION
    assert SHORT_LINE.encode("utf-8") == (
        b"AI on humanity's hardest problems. Real progress, tracked in the open."
    )
    assert MISSION.encode("utf-8") == (
        b"Put AI to work on humanity's most pressing problems: track real progress, "
        b"and show where funding and talent are needed most."
    )
    assert VISION.encode("utf-8") == (
        b"A world where AI is measured by lives improved, not benchmarks, and money "
        b"and builders flow to the problems that matter most."
    )


def test_homepage_promise_is_the_short_line(db_path):
    html = _client(db_path).get("/").get_data(as_text=True)
    assert f'<h1 class="deck">{SHORT_LINE}</h1>' in html
    assert OLD_HOMEPAGE_PROMISE not in html
    header = html.split("<header", 1)[1].split("</header>", 1)[0]
    assert SHORT_LINE in header


def test_about_mission_and_vision_sit_above_what_this_is(db_path):
    html = _client(db_path).get("/about").get_data(as_text=True)
    assert '<h2 id="about-mission-heading">Mission</h2>' in html
    assert '<h2 id="about-vision-heading">Vision</h2>' in html
    assert MISSION in html
    assert VISION in html
    assert html.index('id="about-mission-heading"') < html.index('id="about-vision-heading"')
    assert html.index('id="about-vision-heading"') < html.index('id="about-what-heading"')
    assert html.index(MISSION) < html.index(VISION) < html.index("What this is")


def test_footer_tagline_is_the_short_line_everywhere(db_path):
    client = _client(db_path)
    for path in ("/", "/about", "/suggest", "/open-questions", "/partner", "/privacy", "/signup"):
        html = client.get(path).get_data(as_text=True)
        footer = html.split("<footer", 1)[1]
        assert SHORT_LINE in footer, path
        assert OLD_FOOTER_TAGLINE not in html, path
        assert f"<div>{SHORT_LINE}</div>" in footer, path


def test_homepage_and_about_share_descriptions_are_the_mission(db_path):
    client = _client(db_path)
    home = client.get("/").get_data(as_text=True)
    about = client.get("/about").get_data(as_text=True)
    _assert_share_descriptions(home, MISSION)
    _assert_share_descriptions(about, MISSION)
    assert OLD_HOME_META not in home
    assert OLD_ABOUT_META not in about


def test_other_pages_keep_their_existing_meta_descriptions(db_path):
    client = _client(db_path)
    for path, description in OTHER_PAGE_META.items():
        html = client.get(path).get_data(as_text=True)
        _assert_share_descriptions(html, description)
        assert MISSION not in (
            _meta(html, "name", "description"),
            _meta(html, "property", "og:description"),
            _meta(html, "name", "twitter:description"),
        )


def test_json_ld_on_home_and_about_does_not_repeat_the_old_tagline(db_path):
    client = _client(db_path)
    for path in ("/", "/about"):
        html = client.get(path).get_data(as_text=True)
        blocks = JSON_LD_RE.findall(html)
        for block in blocks:
            assert OLD_FOOTER_TAGLINE not in block
            assert OLD_HOMEPAGE_PROMISE not in block
            assert OLD_HOME_META not in block
            assert OLD_ABOUT_META not in block
