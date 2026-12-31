"""Public About page and footer link."""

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

APPROVED_SENTENCES = [
    "About Human Progress Lab",
    "Mission",
    MISSION,
    "Vision",
    VISION,
    "What this is",
    (
        "Human Progress Lab is a public catalog of real human problems, from affordable "
        "housing and clean water to disease prevention and energy. For each problem, the "
        "catalog records why it matters, what already exists, what is blocking progress, "
        "and who is working on it."
    ),
    (
        "The point is to aim AI, science, and builders at outcomes that improve people's lives, and "
        "to judge progress by those outcomes rather than by benchmarks."
    ),
    "How problems are curated",
    (
        "Each problem page brings together sourced research notes and existing work. Notes "
        "are reviewed before they become part of the record, and sources stay attached so "
        "readers can check them."
    ),
    (
        "Anyone can suggest a problem. Suggestions are reviewed before they are listed. "
        "Open questions name the specific unanswered questions a problem still needs, such as a bottleneck "
        "nobody has pinned down or existing work missing from the map."
    ),
    "Who it is for",
    (
        "Researchers can add sourced notes on gaps they know well. Builders can see what "
        "is already being tried and where progress is stuck. Funders can see which problems "
        "are open, what is blocking them, and who is working on them."
    ),
    "How to take part",
    SHORT_LINE,
]


def test_about_page_returns_200(client):
    response = client.get("/about")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "About Human Progress Lab" in html


def test_footer_links_to_about(client):
    for path in ("/", "/about", "/suggest", "/open-questions", "/partner"):
        html = client.get(path).get_data(as_text=True)
        assert 'href="/about"' in html
        assert ">About</a>" in html


def test_about_page_includes_approved_sentences(client):
    html = client.get("/about").get_data(as_text=True)
    for sentence in APPROVED_SENTENCES:
        assert sentence in html
    assert OLD_FOOTER_TAGLINE not in html
    assert html.index("Mission") < html.index("Vision") < html.index("What this is")
    assert html.index(MISSION) < html.index(VISION) < html.index("What this is")
    lowered = html.lower()
    assert "sumit" not in lowered
    assert "startup" not in lowered
    assert "founder" not in lowered


def test_about_page_take_part_links_work(client):
    html = client.get("/about").get_data(as_text=True)
    assert 'href="/suggest"' in html
    assert "Suggest a problem" in html
    assert 'href="/open-questions"' in html
    assert "Browse open questions" in html
    assert 'href="/partner"' in html
    assert "Partner with the lab" in html
    assert 'href="/signup"' in html
    assert "Join the lab" in html
    assert 'href="https://x.com/1000problemsai"' in html
    assert "Follow on X" in html
    assert 'rel="noopener noreferrer"' in html
    assert client.get("/suggest").status_code == 200
    assert client.get("/open-questions").status_code == 200
    assert client.get("/partner").status_code == 200
    assert client.get("/signup").status_code == 200


def test_about_browser_title_and_share_title(client):
    html = client.get("/about").get_data(as_text=True)
    assert "<title>About · Human Progress Lab</title>" in html
    assert 'property="og:title" content="About Human Progress Lab"' in html
    assert "<h1>About Human Progress Lab</h1>" in html
    assert "About Human Progress Lab · Human Progress Lab" not in html
    assert f'name="description" content="{MISSION}"' in html
    assert f'property="og:description" content="{MISSION}"' in html
    assert f'name="twitter:description" content="{MISSION}"' in html


def test_header_and_footer_include_about_and_x(client):
    html = client.get("/").get_data(as_text=True)
    header = html.split("<header", 1)[1].split("</header>", 1)[0]
    assert header.index("Open questions") < header.index(">About</a>") < header.index("Log in")
    footer = html.split("<footer", 1)[1]
    assert 'href="https://x.com/1000problemsai"' in footer
    assert "Follow on X" in footer
    assert 'rel="noopener noreferrer"' in footer
