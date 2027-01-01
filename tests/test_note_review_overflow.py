"""Note-review pages must not grow wider than a phone viewport."""
from __future__ import annotations

import threading

import pytest
from werkzeug.serving import make_server

from app import create_app
from app.config import TestConfig

playwright_sync = pytest.importorskip("playwright.sync_api")

WIDTHS = (375, 390)
LONG_SOURCE = (
    "https://www.who.int/news-room/fact-sheets/detail/"
    "cervical-cancer-and-a-very-long-unbroken-path-segment-"
    "abcdefghijklmnopqrstuvwxyz0123456789"
)
LONG_TITLE = "Superbug" + ("X" * 180)
MEASURE = """() => ({
  innerWidth: window.innerWidth,
  scrollWidth: document.documentElement.scrollWidth,
})"""


@pytest.fixture
def live_app(db_path):
    app = create_app(
        TestConfig,
        DATABASE=str(db_path),
        SEED_SAMPLE_DATA=True,
        SEED_DEMO_USERS=True,
        ADMIN_HANDLES="maya_chen",
    )
    server = make_server("127.0.0.1", 0, app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        thread.join(timeout=5)


def _engines(playwright, require_webkit=False):
    launched = []
    webkit_error = None
    for name in ("webkit", "chromium"):
        try:
            launched.append((name, getattr(playwright, name).launch(headless=True)))
        except Exception as exc:
            if name == "webkit":
                webkit_error = exc
            continue
    if require_webkit and not any(name == "webkit" for name, _browser in launched):
        raise AssertionError(
            "Playwright WebKit is required for the long-name overflow check"
            + (f": {webkit_error}" if webkit_error else "")
        )
    assert launched, "Playwright Chromium or WebKit is required for the overflow check"
    return launched


def _login(page, base, handle):
    page.goto(f"{base}/login", wait_until="domcontentloaded")
    page.locator("details.au-email summary").click()
    page.fill('#em-email', handle)
    page.fill('#em-pw', "hpl-demo-password")
    with page.expect_navigation():
        page.click('.au-email-form button[type="submit"]')


def _assert_fits(page, label, failures):
    page.evaluate("() => document.fonts.ready")
    result = page.evaluate(MEASURE)
    if result["scrollWidth"] > result["innerWidth"]:
        failures.append(
            f"{label}: scrollWidth {result['scrollWidth']} > innerWidth {result['innerWidth']}"
        )


def test_note_review_pages_fit_phone_widths(live_app, db_path):
    import sqlite3

    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE threads SET source_url = ? WHERE source_url IS NOT NULL AND source_url != ''",
        (LONG_SOURCE,),
    )
    published = conn.execute(
        "SELECT id FROM threads WHERE review_status = 'published' AND deleted_at IS NULL ORDER BY id LIMIT 1"
    ).fetchone()
    thread_path = None
    if published is not None:
        conn.execute(
            "UPDATE threads SET title = ?, body = ? WHERE id = ?",
            (LONG_TITLE, LONG_TITLE, published[0]),
        )
        problem_id, slug = conn.execute(
            "SELECT p.id, p.slug FROM problems p JOIN threads t ON t.problem_id = p.id WHERE t.id = ?",
            (published[0],),
        ).fetchone()
        conn.execute(
            "INSERT INTO comments (thread_id, user_id, body, created_at, updated_at, review_status) "
            "SELECT ?, user_id, ?, created_at, updated_at, 'published' FROM threads WHERE id = ?",
            (published[0], LONG_TITLE, published[0]),
        )
        thread_path = f"/problems/{slug or problem_id}/threads/{published[0]}"
    conn.commit()
    conn.close()

    base = live_app
    problem = f"{base}/problems/eliminating-cervical-cancer-through-hpv-vaccination-and-screening"
    with playwright_sync.sync_playwright() as playwright:
        failures = []
        for engine, browser in _engines(playwright):
            page = browser.new_page()
            try:
                author = browser.new_page()
                try:
                    _login(author, base, "diego_builds")
                    author.goto(problem, wait_until="domcontentloaded")
                    author.select_option('select[name="thread_type"]', "discussion")
                    author.fill('input[name="title"]', "Overflow check note")
                    author.fill(
                        'textarea[name="body"]',
                        "A short note used only to render the sent-for-review card.",
                    )
                    author.fill('input[name="source_url"]', LONG_SOURCE)
                    author.click('#new-thread button[type="submit"]')
                    author.wait_for_selector(".sent-card")
                    for width in WIDTHS:
                        author.set_viewport_size({"width": width, "height": 844})
                        _assert_fits(author, f"{engine} sent card {width}", failures)
                        author.goto(problem, wait_until="domcontentloaded")
                        _assert_fits(author, f"{engine} pending problem {width}", failures)
                finally:
                    author.close()

                if thread_path:
                    for width in WIDTHS:
                        page.set_viewport_size({"width": width, "height": 844})
                        page.goto(f"{base}{thread_path}", wait_until="domcontentloaded")
                        _assert_fits(page, f"{engine} long title {width}", failures)

                _login(page, base, "maya_chen")
                for width in WIDTHS:
                    page.set_viewport_size({"width": width, "height": 844})
                    page.goto(f"{base}/admin/notes", wait_until="domcontentloaded")
                    page.wait_for_selector("[data-reject-open]")
                    _assert_fits(page, f"{engine} queue closed {width}", failures)
                    page.locator("[data-reject-open]").first.click()
                    _assert_fits(page, f"{engine} queue open {width}", failures)
            finally:
                browser.close()
        assert failures == []


LONG_NAME = "Alexandria Montgomery-Fitzgerald"
LONG_HANDLE = "alexandria_montgomery_fitzgera"
LONG_ORG = "Sanitation Research Institute"


def test_long_author_names_fit_phone_widths(live_app, db_path):
    import sqlite3

    from werkzeug.security import generate_password_hash

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    published = conn.execute(
        "SELECT t.id, t.problem_id, p.slug FROM threads t "
        "JOIN problems p ON p.id = t.problem_id "
        "WHERE t.review_status = 'published' AND t.deleted_at IS NULL ORDER BY t.id LIMIT 1"
    ).fetchone()
    assert published is not None
    now = conn.execute("SELECT created_at FROM threads WHERE id = ?", (published["id"],)).fetchone()[0]
    cur = conn.execute(
        "INSERT INTO users (email, handle, display_name, password_hash, role_type, affiliation, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, 'researcher', ?, ?, ?)",
        (
            "alexandria@example.org",
            LONG_HANDLE,
            LONG_NAME,
            generate_password_hash("hpl-demo-password"),
            LONG_ORG,
            now,
            now,
        ),
    )
    user_id = cur.lastrowid
    conn.execute("UPDATE threads SET user_id = ? WHERE id = ?", (user_id, published["id"]))
    conn.execute(
        "INSERT INTO comments (thread_id, user_id, body, created_at, updated_at, review_status) "
        "VALUES (?, ?, ?, ?, ?, 'published')",
        (published["id"], user_id, "A comment from the long display name.", now, now),
    )
    pending = conn.execute(
        "INSERT INTO threads (problem_id, user_id, thread_type, title, body, created_at, updated_at, review_status) "
        "VALUES (?, ?, 'discussion', 'Pending long name', 'A pending note from the long display name.', ?, ?, 'pending')",
        (published["problem_id"], user_id, now, now),
    )
    pending_id = pending.lastrowid
    conn.execute(
        "INSERT INTO community_reviews (item_type, item_id, status, created_at) VALUES ('thread', ?, 'pending', ?)",
        (pending_id, now),
    )
    conn.commit()
    conn.close()

    base = live_app
    slug = published["slug"] or published["problem_id"]
    problem = f"{base}/problems/{slug}"
    thread = f"{base}/problems/{slug}/threads/{published['id']}"
    with playwright_sync.sync_playwright() as playwright:
        failures = []
        for engine, browser in _engines(playwright, require_webkit=True):
            page = browser.new_page()
            try:
                _login(page, base, LONG_HANDLE)
                for width in WIDTHS:
                    page.set_viewport_size({"width": width, "height": 844})
                    page.goto(thread, wait_until="domcontentloaded")
                    page.wait_for_selector(".note-author-end")
                    _assert_client_fits(page, f"{engine} long name thread {width}", failures)
                    page.goto(problem, wait_until="domcontentloaded")
                    page.wait_for_selector(".note-author-end")
                    _assert_client_fits(page, f"{engine} long name problem {width}", failures)
                reviewer = browser.new_page()
                try:
                    _login(reviewer, base, "maya_chen")
                    reviewer.wait_for_url(lambda url: "/login" not in url)
                    for width in WIDTHS:
                        reviewer.set_viewport_size({"width": width, "height": 844})
                        reviewer.goto(f"{base}/admin/notes", wait_until="domcontentloaded")
                        reviewer.wait_for_selector(".note-author-end")
                        _assert_client_fits(reviewer, f"{engine} long name queue {width}", failures)
                finally:
                    reviewer.close()
            finally:
                page.close()
                browser.close()
        assert failures == []


NOSPACE_NAME = "AlexandriaMontgomeryFitzgeraldResearchCoordinator"


def test_nospace_display_name_fits_phone_width(live_app, db_path):
    import sqlite3

    from werkzeug.security import generate_password_hash

    assert len(NOSPACE_NAME) == 49
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    published = conn.execute(
        "SELECT t.id, t.problem_id, p.slug FROM threads t "
        "JOIN problems p ON p.id = t.problem_id "
        "WHERE t.review_status = 'published' AND t.deleted_at IS NULL ORDER BY t.id LIMIT 1"
    ).fetchone()
    assert published is not None
    now = conn.execute("SELECT created_at FROM threads WHERE id = ?", (published["id"],)).fetchone()[0]
    cur = conn.execute(
        "INSERT INTO users (email, handle, display_name, password_hash, role_type, affiliation, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, 'researcher', ?, ?, ?)",
        (
            "nospace@example.org",
            "nospace_name_author",
            NOSPACE_NAME,
            generate_password_hash("hpl-demo-password"),
            LONG_ORG,
            now,
            now,
        ),
    )
    user_id = cur.lastrowid
    conn.execute("UPDATE threads SET user_id = ? WHERE id = ?", (user_id, published["id"]))
    conn.commit()
    conn.close()

    base = live_app
    slug = published["slug"] or published["problem_id"]
    thread = f"{base}/problems/{slug}/threads/{published['id']}"
    with playwright_sync.sync_playwright() as playwright:
        failures = []
        for engine, browser in _engines(playwright, require_webkit=True):
            page = browser.new_page()
            try:
                page.set_viewport_size({"width": 375, "height": 844})
                page.goto(thread, wait_until="domcontentloaded")
                page.wait_for_selector(".note-author-end-break")
                _assert_client_fits(page, f"{engine} nospace name thread 375", failures)
            finally:
                page.close()
                browser.close()
        assert failures == []


def _assert_client_fits(page, label, failures):
    page.evaluate("() => document.fonts.ready")
    result = page.evaluate(
        """() => ({
          clientWidth: document.documentElement.clientWidth,
          scrollWidth: document.documentElement.scrollWidth,
        })"""
    )
    if result["scrollWidth"] > result["clientWidth"]:
        failures.append(
            f"{label}: scrollWidth {result['scrollWidth']} > clientWidth {result['clientWidth']}"
        )
