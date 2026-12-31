"""Public privacy page, footer link, and sitemap entry."""


def test_privacy_page_returns_200(client):
    response = client.get("/privacy")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "<h1>Privacy</h1>" in html
    assert "PostHog product analytics only when that service is enabled" in html
    assert "This matters to me" in html
    assert "first-party identifier" in html
    assert "cookie" in html
    assert "localStorage" in html
    assert "Session recording is off" in html
    assert "contents of forms" in html
    assert "Do Not Track" in html
    assert "Account email addresses are never sent to analytics" in html
    assert 'href="/partner"' in html
    assert "partner inquiry form" in html
    assert "You’ll finish subscribing on Substack" in html
    assert "confirm the subscription" in html
    assert "daily counts of visits to those pages" in html
    assert "We'll email you" not in html


def test_footer_links_to_privacy(client):
    for path in ("/", "/about", "/privacy", "/suggest", "/open-questions", "/partner"):
        html = client.get(path).get_data(as_text=True)
        footer = html.split("<footer", 1)[1]
        assert 'href="/privacy"' in footer
        assert ">Privacy</a>" in footer
