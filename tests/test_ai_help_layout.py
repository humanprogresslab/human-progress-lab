"""Header fit and in-page anchors for the AI opportunities pages."""
from __future__ import annotations

import threading

import pytest
from werkzeug.serving import make_server

from app import create_app
from app.config import TestConfig

playwright_sync = pytest.importorskip("playwright.sync_api")

WIDTHS = (721, 768, 800, 850, 950, 1000, 1025, 1280, 390)
CERVICAL = "eliminating-cervical-cancer-through-hpv-vaccination-and-screening"
ROAD = "cutting-road-traffic-deaths-in-low-and-middle-income-countries-with-ai-road-safety-audits"


@pytest.fixture
def live_app(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    server = make_server("127.0.0.1", 0, app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        thread.join(timeout=5)


def _header_state(page):
    return page.evaluate(
        """() => {
          const mast = document.querySelector('.mast');
          const nav = document.querySelector('nav.desk');
          const topbar = document.querySelector('.topbar');
          const desktop = mast && getComputedStyle(mast).display !== 'none';
          const brand = desktop
            ? document.querySelector('.mast .wordmark')
            : document.querySelector('.topbar .wordmark');
          const line = parseFloat(getComputedStyle(brand).lineHeight);
          const brandLines = Math.round(brand.getBoundingClientRect().height / line);
          let navRows = 0;
          if (desktop) {
            navRows = new Set(
              [...nav.children].map((el) => Math.round(el.getBoundingClientRect().top))
            ).size;
          }
          return {
            desktop,
            brandLines,
            navRows,
            topbar: topbar ? getComputedStyle(topbar).display : null,
            overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
          };
        }"""
    )


def test_header_fits_at_catalog_widths(live_app):
    with playwright_sync.sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(live_app + "/", wait_until="networkidle")
        failures = []
        for width in WIDTHS:
            page.set_viewport_size({"width": width, "height": 900})
            page.wait_for_timeout(40)
            state = _header_state(page)
            if state["brandLines"] != 1:
                failures.append(f"{width}: brand wraps to {state['brandLines']} lines")
            if state["overflow"] > 1:
                failures.append(f"{width}: horizontal overflow {state['overflow']}")
            if width == 390:
                if state["desktop"] or state["topbar"] == "none":
                    failures.append(f"{width}: mobile header is not shown")
            elif width >= 768:
                if not state["desktop"]:
                    failures.append(f"{width}: desktop header is hidden")
                if state["navRows"] != 1:
                    failures.append(f"{width}: nav wraps to {state['navRows']} rows")
            elif state["desktop"] and state["navRows"] > 2:
                failures.append(f"{width}: nav wraps to {state['navRows']} rows")
        browser.close()
    assert failures == []


def _landing(page, element_id):
    page.wait_for_timeout(1800)
    return page.evaluate(
        """(id) => {
          const el = document.getElementById(id);
          if (!el) return null;
          const box = el.getBoundingClientRect();
          const max = document.documentElement.scrollHeight - window.innerHeight;
          return {
            top: Math.round(box.top),
            visible: box.bottom > 0 && box.top < window.innerHeight,
            atEnd: window.scrollY >= max - 2,
          };
        }""",
        element_id,
    )


def _landed(state):
    if not state or not state["visible"]:
        return False
    if 0 <= state["top"] <= 48:
        return True
    # The note form sits near the end of the page, so the last scroll stop
    # can leave it below the top edge while it is still fully on screen.
    return state["atEnd"] and state["top"] > 0


def test_task_and_form_anchors_land_at_the_top(live_app):
    with playwright_sync.sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()
        failures = []
        for width in (1280, 721):
            page.set_viewport_size({"width": width, "height": 900})
            page.goto(live_app + "/ai-opportunities", wait_until="networkidle")
            page.locator('a.write[href*="cervical-clinic-phones"]').click()
            page.wait_for_load_state("networkidle")
            task = _landing(page, "ai-task-cervical-clinic-phones")
            if not task or not (0 <= task["top"] <= 48):
                failures.append(f"{width}: task anchor landed at {task}")

            page.goto(
                live_app + f"/problems/{CERVICAL}",
                wait_until="networkidle",
            )
            page.locator(".ai-task a.write").first.click()
            page.wait_for_load_state("networkidle")
            form = _landing(page, "new-thread")
            if not _landed(form):
                failures.append(f"{width}: results form landed at {form}")

            page.goto(
                live_app + f"/problems/{CERVICAL}#new-thread",
                wait_until="networkidle",
            )
            missed = _landing(page, "new-thread")
            if not _landed(missed):
                failures.append(f"{width}: #new-thread landed at {missed}")

        for width in (1280, 390):
            page.set_viewport_size({"width": width, "height": 900})
            page.goto(
                live_app + f"/problems/{ROAD}?ai_task=road-data-capture#new-thread",
                wait_until="domcontentloaded",
            )
            form = _landing(page, "new-thread")
            if not _landed(form):
                failures.append(f"{width}: road-data-capture form landed at {form}")

            page.goto(live_app + f"/problems/{ROAD}", wait_until="networkidle")
            page.locator("#ai-task-road-data-capture a.write").click()
            page.wait_for_load_state("networkidle")
            clicked = _landing(page, "new-thread")
            if not _landed(clicked):
                failures.append(f"{width}: road-data-capture form link landed at {clicked}")
        browser.close()
    assert failures == []
