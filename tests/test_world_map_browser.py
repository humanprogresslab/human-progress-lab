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
            page.locator("[data-share-open]:visible").click()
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


def _share_header_boxes(page):
    return page.evaluate(
        """() => {
          const title = document.getElementById('share-dialog-title');
          const close = document.querySelector('.share-dialog-close button');
          const preview = document.getElementById('share-preview');
          const img = document.getElementById('share-card-preview');
          const titleBox = title.getBoundingClientRect();
          const closeBox = close.getBoundingClientRect();
          const previewBox = preview.getBoundingClientRect();
          return {
            title: title.textContent.trim(),
            titleRight: titleBox.right,
            titleTop: titleBox.top,
            titleBottom: titleBox.bottom,
            closeLeft: closeBox.left,
            closeTop: closeBox.top,
            closeBottom: closeBox.bottom,
            overlap: !(titleBox.right <= closeBox.left + 0.5 || titleBox.left >= closeBox.right || titleBox.bottom <= closeBox.top || titleBox.top >= closeBox.bottom),
            previewRatio: previewBox.width / previewBox.height,
            imageLoaded: img.complete && img.naturalWidth > 0,
          };
        }"""
    )


def test_share_dialog_title_wraps_beside_close_and_preview_loads(live_app):
    with playwright_sync.sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        cases = (
            (390, "NGA", "Share the numbers for Nigeria"),
            (375, "COD", "Share the numbers for the Democratic Republic of the Congo"),
            (390, "COD", "Share the numbers for the Democratic Republic of the Congo"),
            (1280, "COD", "Share the numbers for the Democratic Republic of the Congo"),
        )
        for width, iso, title in cases:
            page = browser.new_page(viewport={"width": width, "height": 900})
            page.goto(live_app + f"/map?problem=cervical-cancer&country={iso}", wait_until="networkidle")
            page.locator("[data-share-open]:visible").click()
            page.locator("#share-dialog").wait_for(state="visible")
            page.wait_for_function(
                "() => { const img = document.getElementById('share-card-preview'); return img && img.complete && img.naturalWidth > 0; }"
            )
            boxes = _share_header_boxes(page)
            assert boxes["title"] == title
            assert boxes["overlap"] is False
            assert boxes["titleRight"] <= boxes["closeLeft"] + 0.5
            assert boxes["imageLoaded"] is True
            assert abs(boxes["previewRatio"] - (1200 / 675)) < 0.05
            page.close()
        browser.close()


def test_tapped_map_stays_full_width_below_1024(live_app):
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
            if width < 1024:
                assert state["position"] == "fixed"
                assert state["svgW"] > 500
            else:
                assert state["position"] != "fixed"
                assert abs(state["panelW"] - 380) < 2
                assert state["svgW"] >= 420
        browser.close()


def _sheet_focus(page):
    return page.evaluate(
        """() => {
          const active = document.activeElement;
          const heading = document.querySelector('#country-panel h2');
          const close = document.querySelector('#country-panel .close');
          return {
            inSheet: !!(active && (active === heading || active === close)),
            tag: active ? active.tagName : '',
            text: active ? (active.textContent || '').trim() : '',
          };
        }"""
    )


def _country_focused(page, iso):
    return page.evaluate(
        """(iso) => {
          const active = document.activeElement;
          const path = active && active.querySelector ? active.querySelector('path[data-country]') : null;
          return !!(path && path.getAttribute('data-country') === iso);
        }""",
        iso,
    )


def test_sheet_moves_focus_and_returns_it_on_close(live_app):
    with playwright_sync.sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 721, "height": 900})
        page.goto(live_app + "/map?problem=cervical-cancer", wait_until="networkidle")
        page.locator('.map path[data-country="NGA"]').click()
        page.wait_for_url("**/map?**country=NGA**")
        page.locator("#country-panel").wait_for(state="visible")
        opened = _sheet_focus(page)
        assert opened["inSheet"] is True

        page.keyboard.press("Escape")
        page.wait_for_url(lambda url: "country=" not in url)
        page.locator("#country-panel").wait_for(state="detached")
        assert _country_focused(page, "NGA") is True

        page.locator('.map path[data-country="NGA"]').click()
        page.wait_for_url("**/map?**country=NGA**")
        page.locator("#country-panel").wait_for(state="visible")
        assert _sheet_focus(page)["inSheet"] is True
        page.locator("#country-panel .close").click()
        page.wait_for_url(lambda url: "country=" not in url)
        page.locator("#country-panel").wait_for(state="detached")
        assert _country_focused(page, "NGA") is True
        browser.close()


def test_desktop_share_buttons_are_equal_width(live_app):
    with playwright_sync.sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.goto(live_app + "/map?problem=cervical-cancer&country=NGA", wait_until="networkidle")
        page.locator("[data-share-open]:visible").click()
        page.locator("#share-dialog").wait_for(state="visible")
        widths = page.evaluate(
            """() => ['share-download', 'share-copy', 'share-x'].map((id) => {
              const box = document.getElementById(id).getBoundingClientRect();
              const style = getComputedStyle(document.getElementById(id));
              return { w: box.width, h: box.height, fontSize: style.fontSize, fontWeight: style.fontWeight };
            })"""
        )
        assert max(item["w"] for item in widths) - min(item["w"] for item in widths) < 1
        assert all(item["h"] == widths[0]["h"] for item in widths)
        assert all(item["fontSize"] == widths[0]["fontSize"] and item["fontWeight"] == widths[0]["fontWeight"] for item in widths)
        browser.close()


def test_page_legend_swatches_align_with_labels(live_app):
    with playwright_sync.sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()
        for width in (390, 1280):
            page.set_viewport_size({"width": width, "height": 900})
            page.goto(live_app + "/map?problem=tuberculosis", wait_until="networkidle")
            rows = page.evaluate(
                """() => [...document.querySelectorAll('.legend-list.gap li')].map((item) => {
                  const swatch = item.querySelector('.sw').getBoundingClientRect();
                  const label = item.querySelector('span:last-child');
                  const box = label.getBoundingClientRect();
                  const lineHeight = parseFloat(getComputedStyle(label).lineHeight);
                  return {
                    text: label.textContent.trim(),
                    swatchMid: (swatch.top + swatch.bottom) / 2,
                    firstLineMid: box.top + lineHeight / 2,
                    gap: box.left - swatch.right,
                    ndClass: item.querySelector('.sw').className,
                    ndImage: getComputedStyle(item.querySelector('.sw.nd') || item.querySelector('.sw')).backgroundImage,
                  };
                })"""
            )
            assert [row["text"] for row in rows] == [
                "High TB incidence and low case detection",
                "Other countries with data",
                "No data",
            ]
            for row in rows:
                assert abs(row["swatchMid"] - row["firstLineMid"]) <= 2, (width, row)
            gaps = [row["gap"] for row in rows]
            assert max(gaps) - min(gaps) <= 1
            nodata = next(row for row in rows if row["text"] == "No data")
            assert "radial-gradient" in nodata["ndImage"]
            assert "repeating-linear-gradient" not in nodata["ndImage"]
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
                sticky: getComputedStyle(panel).position,
                panelTop: panel.getBoundingClientRect().top,
                panelH: panel.getBoundingClientRect().height,
                mapTop: map.getBoundingClientRect().top,
              };
            }"""
        )
        assert before["sticky"] == "sticky"
        assert before["panelH"] > 400
        page.evaluate("() => window.scrollTo(0, 220)")
        page.wait_for_function("() => window.scrollY >= 200")
        after = page.evaluate(
            """() => {
              const map = document.querySelector('.map').getBoundingClientRect();
              const panel = document.querySelector('#country-panel').getBoundingClientRect();
              return { mapTop: map.top, mapBottom: map.bottom, panelTop: panel.top, scrollY: window.scrollY };
            }"""
        )
        assert after["scrollY"] > 180
        assert 0 <= after["panelTop"] <= 24
        assert after["mapTop"] < before["mapTop"]
        browser.close()
