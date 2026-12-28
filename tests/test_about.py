"""Public About page and footer link."""

APPROVED_SENTENCES = [
    "About Human Progress Lab",
    "What this is",
    (
        "Human Progress Lab is a public catalog of real human problems, from affordable "
        "housing and clean water to disease prevention and energy. For each problem, the "
        "catalog records why it matters, what already exists, what is blocking progress, "
        "and who is working on it."
    ),
    (
        "The point is to aim science and AI at outcomes that improve people's lives, and "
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
        "Open calls name the specific notes a problem still needs, such as a bottleneck "
        "nobody has pinned down or existing work missing from the map."
    ),
    "Who it is for",
    (
        "Researchers can add sourced notes on gaps they know well. Builders can see what "
        "is already being tried and where progress is stuck. Funders can see which problems "
        "are open, what is blocking them, and who is working on them."
    ),
    "How to take part",
    "Measured by tangible human progress, not benchmarks.",
]


def test_about_page_returns_200(client):
    response = client.get("/about")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "About Human Progress Lab" in html


def test_footer_links_to_about(client):
    for path in ("/", "/about", "/suggest", "/open-calls", "/partner"):
        html = client.get(path).get_data(as_text=True)
        assert 'href="/about"' in html
        assert ">About</a>" in html


def test_about_page_includes_approved_sentences(client):
    html = client.get("/about").get_data(as_text=True)
    for sentence in APPROVED_SENTENCES:
        assert sentence in html
    lowered = html.lower()
    assert "sumit" not in lowered
    assert "startup" not in lowered
    assert "founder" not in lowered


def test_about_page_take_part_links_work(client):
    html = client.get("/about").get_data(as_text=True)
    assert 'href="/suggest"' in html
    assert "Suggest a problem" in html
    assert 'href="/open-calls"' in html
    assert "Browse open calls" in html
    assert 'href="/partner"' in html
    assert "Partner with the lab" in html
    assert client.get("/suggest").status_code == 200
    assert client.get("/open-calls").status_code == 200
    assert client.get("/partner").status_code == 200
