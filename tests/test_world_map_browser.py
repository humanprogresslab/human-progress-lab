"""Browser checks for the map share dialog and the tapped-country layout."""
from __future__ import annotations

import threading

import pytest
from werkzeug.serving import make_server

from app import create_app
from app.config import TestConfig

playwright_sync = pytest.importorskip("playwright.sync_api")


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


def _watch_errors(page):
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    return errors


def test_share_button_opens_dialog_without_console_errors(live_app):
    with playwright_sync.sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        for width, height in ((390, 844), (1280, 900)):
            page = browser.new_page(viewport={"width": width, "height": height})
            errors = _watch_errors(page)
            page.goto(live_app + "/map?problem=cervical-cancer&country=NGA", wait_until="networkidle")
            page.locator("[data-share-open]").click()
            dialog = page.locator("#share-dialog")
            dialog.wait_for(state="visible")
            assert dialog.evaluate("el => el.open") is True
            src = page.locator("#share-card-preview").get_attribute("src")
            assert src and "/map/card/cervical-cancer/NGA.png" in src
            page.wait_for_function(
                "() => { const img = document.getElementById('share-card-preview'); return img && img.complete && img.naturalWidth > 0; }"
            )
            assert errors == []
            page.close()
        browser.close()


def test_tapped_map_stays_full_width_below_960(live_app):
    with playwright_sync.sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()
        for width in (721, 900, 1024, 1280):
            page.set_viewport_size({"width": width, "height": 900})
            page.goto(live_app + "/map?problem=cervical-cancer&country=NGA", wait_until="networkidle")
            state = page.evaluate(
                """() => {
                  const svg = document.querySelector('.map svg').getBoundingClientRect();
                  const col = document.querySelector('.map').getBoundingClientRect();
                  const panel = document.querySelector('#country-panel');
                  const style = getComputedStyle(panel);
                  return {
                    svgW: svg.width,
                    colW: col.width,
                    panelW: panel.getBoundingClientRect().width,
                    position: style.position,
                    overflow: document.documentElement.scrollWidth > window.innerWidth + 1,
                  };
                }"""
            )
            assert state["overflow"] is False
            assert abs(state["svgW"] - state["colW"]) < 2
            if width < 960:
                assert state["position"] == "fixed"
                assert state["svgW"] > 500
            else:
                assert state["position"] != "fixed"
                assert abs(state["panelW"] - 380) < 2
                assert state["svgW"] >= 420
        browser.close()


def test_desktop_map_stays_visible_while_the_panel_scrolls(live_app):
    with playwright_sync.sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        page.goto(live_app + "/map?problem=cervical-cancer&country=NGA", wait_until="networkidle")
        before = page.evaluate(
            """() => {
              const map = document.querySelector('.map');
              const panel = document.querySelector('#country-panel');
              return {
                sticky: getComputedStyle(map).position,
                panelH: panel.getBoundingClientRect().height,
                mapTop: map.getBoundingClientRect().top,
              };
            }"""
        )
        assert before["sticky"] == "sticky"
        assert before["panelH"] > 500
        page.evaluate("() => window.scrollTo(0, 720)")
        page.wait_for_function("() => window.scrollY >= 700")
        after = page.evaluate(
            """() => {
              const map = document.querySelector('.map').getBoundingClientRect();
              const panel = document.querySelector('#country-panel').getBoundingClientRect();
              return { mapTop: map.top, mapBottom: map.bottom, panelTop: panel.top, scrollY: window.scrollY };
            }"""
        )
        assert after["scrollY"] > 200
        assert 0 <= after["mapTop"] <= 24
        assert after["mapBottom"] > 80
        assert after["panelTop"] < after["mapTop"]
        browser.close()
