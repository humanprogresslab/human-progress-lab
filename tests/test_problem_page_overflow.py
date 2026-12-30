"""Problem pages must not overflow horizontally on phone, tablet, or desktop."""
from __future__ import annotations

import io
import threading
from pathlib import Path

import pytest
from PIL import Image
from werkzeug.serving import make_server

from app import create_app
from app.config import TestConfig

playwright_sync = pytest.importorskip("playwright.sync_api")

WIDTHS = (320, 360, 390, 768, 1280)
FUSION_SLUG = "demonstrating-net-energy-fusion-power-for-clean-firm-electricity"
# Same long-token cite URLs that stretch the 390px layout, plus a short-slug control.
SAMPLE_SLUGS = (
    FUSION_SLUG,
    "antimicrobial-resistance",
    "foundational-learning-in-low-income-countries",
    "decarbonizing-heating-with-heat-pumps-and-cleaner-district-heating",
    "decarbonizing-ocean-shipping-with-green-methanol-ammonia-and-wind-propulsion",
    "safe-drinking-water-and-sanitation-access",
    "eliminating-cervical-cancer-through-hpv-vaccination-and-screening",
    "cutting-road-traffic-deaths-in-low-and-middle-income-countries-with-ai-road-safety-audits",
    "supporting-overstretched-elder-care-workers-with-care-robots",
    "restoring-heat-resilient-coral-reefs-at-scale-to-protect-coastal-communities",
    "bringing-affordable-electricity-to-people-without-power",
)


def _stub_png() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (800, 450), (40, 70, 90)).save(buf, format="PNG")
    return buf.getvalue()


STUB_PNG = _stub_png()


@pytest.fixture
def live_app(db_path, tmp_path):
    # Keep the long-URL finding fixture independent of committed finding files.
    empty_findings = tmp_path / "empty-findings"
    empty_findings.mkdir()
    app = create_app(
        TestConfig,
        DATABASE=str(db_path),
        SEED_SAMPLE_DATA=True,
        FINDINGS_DIR=str(empty_findings),
    )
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


OVERFLOW_JS = """() => {
  const doc = document.documentElement;
  const main = document.querySelector('main.container');
  const cite = document.querySelector('.cite-grid');
  const overflowing = [];
  for (const el of document.querySelectorAll('body *')) {
    const box = el.getBoundingClientRect();
    if (box.width < 1 && box.height < 1) continue;
    if (box.left < -50) continue;
    if (box.right > doc.clientWidth + 0.5) {
      overflowing.push({
        tag: el.tagName.toLowerCase(),
        cls: String(el.className || '').slice(0, 80),
        right: Math.round(box.right * 100) / 100,
        text: (el.innerText || '').trim().replace(/\\s+/g, ' ').slice(0, 80),
      });
    }
  }
  overflowing.sort((a, b) => b.right - a.right);
  return {
    clientWidth: doc.clientWidth,
    scrollWidth: doc.scrollWidth,
    docOverflow: doc.scrollWidth - doc.clientWidth,
    mainOverflow: main ? main.scrollWidth - main.clientWidth : 0,
    citeOverflow: cite ? cite.scrollWidth - cite.clientWidth : 0,
    overflowing: overflowing.slice(0, 8),
  };
}"""


def _engines(playwright):
    """Chromium is installed in CI. WebKit is included when available (iPhone-width)."""
    launched = []
    for name in ("chromium", "webkit"):
        try:
            launched.append((name, getattr(playwright, name).launch(headless=True)))
        except Exception:
            continue
    assert launched, "Playwright Chromium is required for the overflow check"
    return launched


def test_homepage_finding_has_no_horizontal_overflow(live_app):
    base, db_path = live_app
    import json
    import sqlite3

    fixture = Path(__file__).with_name("fixtures") / "findings" / "2026-12-29.json"
    payload = json.loads(fixture.read_text())
    conn = sqlite3.connect(db_path)
    conn.execute(
        "INSERT INTO findings (date, headline, context, caveat, source_name, source_url, problem_slug, loaded_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            "2020-01-01", payload["headline"], payload["context"], payload["caveat"],
            payload["source_name"], payload["source_url"], payload["problem_slug"],
            "2020-01-01T12:00:00Z",
        ),
    )
    conn.commit()
    conn.close()

    with playwright_sync.sync_playwright() as p:
        failures = []
        for engine, browser in _engines(p):
            page = browser.new_page()
            page.route("**/*", _handle_route)
            try:
                for width in WIDTHS:
                    page.set_viewport_size({"width": width, "height": 844})
                    page.goto(f"{base}/", wait_until="domcontentloaded")
                    page.wait_for_selector("#finding-of-the-day")
                    page.evaluate("() => document.fonts.ready")
                    result = page.evaluate(OVERFLOW_JS)
                    problems = []
                    if result["docOverflow"] > 0:
                        problems.append(
                            f"document overflow {result['docOverflow']}px "
                            f"(scroll {result['scrollWidth']} > client {result['clientWidth']})"
                        )
                    if result["mainOverflow"] > 1:
                        problems.append(f"main overflow {result['mainOverflow']}px")
                    if result["overflowing"]:
                        problems.append(f"elements past viewport: {result['overflowing']}")
                    if problems:
                        failures.append((engine, width, problems, result))
            finally:
                browser.close()

    assert failures == []


def test_problem_pages_have_no_horizontal_overflow(live_app):
    base, db_path = live_app
    from conftest import query

    slugs = {row["slug"] for row in query(db_path, "SELECT slug FROM problems")}
    for slug in SAMPLE_SLUGS:
        assert slug in slugs, slug

    with playwright_sync.sync_playwright() as p:
        failures = []
        for engine, browser in _engines(p):
            page = browser.new_page()
            page.route("**/*", _handle_route)
            try:
                for width in WIDTHS:
                    page.set_viewport_size({"width": width, "height": 844})
                    for slug in SAMPLE_SLUGS:
                        page.goto(f"{base}/problems/{slug}", wait_until="domcontentloaded")
                        page.wait_for_selector("#cite")
                        page.evaluate("() => document.fonts.ready")
                        result = page.evaluate(OVERFLOW_JS)
                        problems = []
                        if result["docOverflow"] > 0:
                            problems.append(
                                f"document overflow {result['docOverflow']}px "
                                f"(scroll {result['scrollWidth']} > client {result['clientWidth']})"
                            )
                        if result["mainOverflow"] > 1:
                            problems.append(f"main overflow {result['mainOverflow']}px")
                        if result["citeOverflow"] > 1:
                            problems.append(f"cite-grid overflow {result['citeOverflow']}px")
                        if result["overflowing"]:
                            problems.append(f"elements past viewport: {result['overflowing']}")
                        if problems:
                            failures.append((engine, width, slug, problems, result))
            finally:
                browser.close()

    assert failures == []
