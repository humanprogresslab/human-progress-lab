"""Problem-page media captions stay in normal flow above the next heading."""
from __future__ import annotations

import io
import threading

import pytest
from PIL import Image
from werkzeug.serving import make_server

from app import create_app
from app.config import TestConfig
from conftest import query

playwright_sync = pytest.importorskip("playwright.sync_api")

WIDTHS = (390, 768, 1440)
LONG_CAPTION_SLUGS = (
    "bringing-affordable-electricity-to-people-without-power",
    "diagnosing-and-curing-hepatitis-c-with-direct-acting-antivirals",
    "eliminating-cervical-cancer-through-hpv-vaccination-and-screening",
    "giving-every-child-quality-pre-primary-education",
    "halting-deforestation-by-protecting-standing-forests",
    "preventing-drowning-deaths-through-childcare-barriers-and-swimming-skills",
    "rewetting-drained-peatlands-to-cut-emissions-and-prevent-fires",
    "securing-biological-ai-design-tools-against-pathogen-misuse",
)


def _stub_png() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (800, 450), (40, 70, 90)).save(buf, format="PNG")
    return buf.getvalue()


STUB_PNG = _stub_png()


@pytest.fixture
def live_app(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    server = make_server("127.0.0.1", 0, app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}", db_path
    finally:
        server.shutdown()
        thread.join(timeout=5)


def _handle_route(route):
    request = route.request
    if request.resource_type == "image":
        route.fulfill(status=200, content_type="image/png", body=STUB_PNG)
        return
    if request.url.startswith("http://127.0.0.1"):
        route.continue_()
        return
    route.abort()


def test_media_captions_do_not_overlap_the_next_heading(live_app):
    base, db_path = live_app
    rows = query(db_path, "SELECT slug FROM problems ORDER BY id")
    assert len(rows) == 99
    slugs = [row["slug"] for row in rows]
    for slug in LONG_CAPTION_SLUGS:
        assert slug in slugs

    with playwright_sync.sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.route("**/*", _handle_route)
        failures = []
        captioned = {width: 0 for width in WIDTHS}
        try:
            for width in WIDTHS:
                page.set_viewport_size({"width": width, "height": 900})
                for slug in slugs:
                    page.goto(f"{base}/problems/{slug}", wait_until="domcontentloaded")
                    page.wait_for_selector(".detail-layout .framing-title")
                    if page.locator("figure.media-item").count() == 0:
                        if slug in LONG_CAPTION_SLUGS:
                            failures.append((width, slug, {"reason": "expected a visible caption"}))
                        continue
                    page.wait_for_selector("figure.media-item")
                    result = page.evaluate(
                        """() => {
                          const figures = [...document.querySelectorAll('figure.media-item')];
                          const captions = [...document.querySelectorAll('figure.media-item figcaption.media-caption')];
                          const heading = document.querySelector('.detail-layout .framing-title');
                          if (!figures.length || !heading) {
                            return {ok: false, reason: 'missing media or heading'};
                          }
                          const headingTop = heading.getBoundingClientRect().top;
                          const mediaBottom = Math.max(...figures.map(fig => fig.getBoundingClientRect().bottom));
                          const captionIssues = captions.flatMap(cap => {
                            const box = cap.getBoundingClientRect();
                            const figure = cap.closest('figure').getBoundingClientRect();
                            const issues = [];
                            if (box.bottom > headingTop + 0.5) issues.push('overlaps heading');
                            if (box.bottom > figure.bottom + 0.5) issues.push('overflows figure');
                            return issues.length ? [{text: (cap.textContent || '').trim().slice(0, 80), issues, bottom: box.bottom}] : [];
                          });
                          return {
                            ok: mediaBottom <= headingTop + 0.5 && captionIssues.length === 0,
                            heading: heading.textContent.trim(),
                            headingTop,
                            mediaBottom,
                            captionCount: captions.length,
                            captionIssues,
                          };
                        }"""
                    )
                    if result.get("captionCount"):
                        captioned[width] += 1
                    if slug in LONG_CAPTION_SLUGS and not result.get("captionCount"):
                        failures.append((width, slug, {"reason": "expected a visible caption", **result}))
                    elif not result["ok"]:
                        failures.append((width, slug, result))
        finally:
            browser.close()

    assert captioned[390] > 0
    assert failures == []
