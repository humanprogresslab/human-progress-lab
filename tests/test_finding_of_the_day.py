"""Finding of the day: loader validation, homepage fallback, signup, metrics, redirects."""
from __future__ import annotations

import json
import shutil
import sqlite3
from datetime import date, datetime, timezone
from pathlib import Path

from app import create_app
from app.config import TestConfig
from app.db import SCHEMA_VERSION, init_db
from app.findings import art_today, public_source_url, validate_finding
from conftest import query

ROOT = Path(__file__).resolve().parent.parent
COMMITTED = ROOT / "data" / "findings"
FIXTURES = Path(__file__).with_name("fixtures") / "findings"
BROWSER_UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)
BASELINE_CSP = (
    "default-src 'self'; img-src 'self' data: https:; "
    "frame-src https://www.youtube-nocookie.com https://*.substack.com; "
    "style-src 'self' 'unsafe-inline'; script-src 'self'; font-src 'self'; "
    "object-src 'none'; form-action 'self'; frame-ancestors 'none'; base-uri 'self'"
)
TODAY_HEADLINE = "Heat pumps cut home heating fuel use in a large field trial"
EARLIER_HEADLINE = "A cheaper test found more hidden tuberculosis cases in clinics"
SIGNUP_COPY = "Human Progress Lab will send you new findings like this one from time to time."


def _app(db_path, findings_dir=None, **overrides):
    values = {"SEED_SAMPLE_DATA": True, "SEED_DEMO_USERS": True}
    if findings_dir is not None:
        values["FINDINGS_DIR"] = str(findings_dir)
    values.update(overrides)
    return create_app(TestConfig, DATABASE=str(db_path), **values)


def _copy_fixtures(tmp_path, *names):
    dest = tmp_path / "findings"
    dest.mkdir()
    for name in names:
        shutil.copy(FIXTURES / name, dest / name)
    return dest


def _empty_findings(tmp_path):
    dest = tmp_path / "empty-findings"
    dest.mkdir()
    return dest


def _get(client, path="/", ua=BROWSER_UA, **kwargs):
    headers = dict(kwargs.pop("headers", {}) or {})
    headers.setdefault("User-Agent", ua)
    return client.get(path, headers=headers, **kwargs)


def _insert_finding(db_path, **fields):
    payload = {
        "headline": TODAY_HEADLINE,
        "context": "Households that switched to heat pumps used less heating fuel over a full winter.",
        "caveat": "Savings were smaller in poorly insulated homes.",
        "source_name": "International Energy Agency",
        "source_url": "https://www.iea.org/reports/heat-pumps",
        "date": "2026-12-30",
        "problem_slug": "antimicrobial-resistance",
    }
    payload.update(fields)
    conn = sqlite3.connect(db_path)
    conn.execute(
        "INSERT INTO findings (date, headline, context, caveat, source_name, source_url, problem_slug, loaded_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?) "
        "ON CONFLICT(date) DO UPDATE SET headline = excluded.headline, context = excluded.context, "
        "caveat = excluded.caveat, source_name = excluded.source_name, source_url = excluded.source_url, "
        "problem_slug = excluded.problem_slug",
        (
            payload["date"], payload["headline"], payload["context"], payload["caveat"],
            payload["source_name"], payload["source_url"], payload["problem_slug"],
            "2026-12-30T12:00:00Z",
        ),
    )
    conn.commit()
    conn.close()
    return payload


def test_schema_includes_finding_tables(db_path):
    _app(db_path)
    tables = {row[0] for row in query(db_path, "SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"findings", "finding_subscriptions", "finding_metrics"} <= tables
    assert SCHEMA_VERSION == 14
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = 'schema_version'")[0][0] == "14"


def test_committed_finding_files_are_valid():
    files = sorted(COMMITTED.glob("*.json"))
    for path in files:
        payload = json.loads(path.read_text(encoding="utf-8"))
        cleaned = validate_finding(payload, path.name)
        assert cleaned["date"] == path.stem
        assert len(cleaned["headline"]) <= 120


def test_repo_ships_finding_of_the_day():
    path = COMMITTED / "2026-12-30.json"
    assert path.is_file()
    payload = json.loads(path.read_text(encoding="utf-8"))
    cleaned = validate_finding(payload, path.name)
    assert cleaned["headline"].strip()
    assert cleaned["caveat"].strip()
    assert cleaned["date"] == "2026-12-30"
    readme = (COMMITTED / "README.md").read_text(encoding="utf-8")
    assert "YYYY-MM-DD.json" in readme
    assert "headline" in readme
    assert "problem_slug" in readme


def test_committed_finding_loads_and_shows_on_homepage(db_path, monkeypatch):
    payload = json.loads((COMMITTED / "2026-12-30.json").read_text(encoding="utf-8"))
    app = _app(db_path)
    client = app.test_client()
    monkeypatch.setattr("app.findings.art_today", lambda when=None: date(2026, 12, 30))
    html = _get(client, "/").get_data(as_text=True)
    assert payload["headline"] in html
    assert payload["caveat"] in html
    assert payload["source_name"] in html
    row = query(
        db_path,
        "SELECT headline, caveat, source_url, problem_slug FROM findings WHERE date = ?",
        ("2026-12-30",),
    )[0]
    assert row["headline"] == payload["headline"]
    assert row["caveat"] == payload["caveat"]
    assert row["source_url"] == payload["source_url"]
    assert query(
        db_path, "SELECT slug FROM problems WHERE slug = ?", (payload["problem_slug"],)
    )


def test_loader_upserts_valid_files_and_skips_invalid(db_path, tmp_path, caplog):
    findings_dir = _copy_fixtures(tmp_path, "2026-12-28.json", "2026-12-30.json")
    (findings_dir / "2026-12-27.json").write_text("{not json", encoding="utf-8")
    bad = {
        "headline": "x" * 121,
        "context": "One sentence.",
        "caveat": "A caveat.",
        "source_name": "Example",
        "source_url": "https://example.org",
        "date": "2026-12-26",
        "problem_slug": "antimicrobial-resistance",
    }
    (findings_dir / "2026-12-26.json").write_text(json.dumps(bad), encoding="utf-8")
    extra = json.loads((FIXTURES / "2026-12-28.json").read_text())
    extra["date"] = "2026-12-25"
    extra["bonus"] = "nope"
    (findings_dir / "2026-12-25.json").write_text(json.dumps(extra), encoding="utf-8")

    with caplog.at_level("WARNING"):
        app = _app(db_path, findings_dir=findings_dir)
    rows = query(db_path, "SELECT date, headline FROM findings ORDER BY date")
    assert [row["date"] for row in rows] == ["2026-12-28", "2026-12-30"]
    assert "Skipping invalid finding file 2026-12-27.json" in caplog.text
    assert "Skipping invalid finding file 2026-12-26.json" in caplog.text
    assert "Skipping invalid finding file 2026-12-25.json" in caplog.text

    updated = json.loads((FIXTURES / "2026-12-30.json").read_text())
    updated["headline"] = "Updated heat pump finding headline"
    (findings_dir / "2026-12-30.json").write_text(json.dumps(updated), encoding="utf-8")
    with app.app_context():
        report = init_db()
    assert "updated 1 finding" in report
    assert query(db_path, "SELECT headline FROM findings WHERE date = '2026-12-30'")[0][0] == (
        "Updated heat pump finding headline"
    )
    with app.app_context():
        assert init_db() == "no changes"


def test_validate_finding_rejects_bad_payloads():
    good = json.loads((FIXTURES / "2026-12-30.json").read_text())
    validate_finding(good, "2026-12-30.json")
    bad = dict(good)
    bad["headline"] = "x" * 121
    try:
        validate_finding(bad, "2026-12-30.json")
        raise AssertionError("expected headline length rejection")
    except ValueError:
        pass
    mismatch = dict(good)
    try:
        validate_finding(mismatch, "2026-12-29.json")
        raise AssertionError("expected filename mismatch rejection")
    except ValueError:
        pass
    doi = dict(good)
    doi["source_url"] = "not-a-url"
    try:
        validate_finding(doi, "2026-12-30.json")
        raise AssertionError("expected source_url rejection")
    except ValueError:
        pass
    assert public_source_url("10.1038/s41560-026-example") == "https://doi.org/10.1038/s41560-026-example"
    assert public_source_url("http://doi.org/10.1038/s41560-026-example") == "https://doi.org/10.1038/s41560-026-example"
    assert public_source_url("http://dx.doi.org/10.1038/s41560-026-example") == "https://doi.org/10.1038/s41560-026-example"
    assert public_source_url("javascript:alert(1)") is None
    empty_caveat = dict(good)
    empty_caveat["caveat"] = "   "
    try:
        validate_finding(empty_caveat, "2026-12-30.json")
        raise AssertionError("expected empty caveat rejection")
    except ValueError:
        pass
    nul = dict(good)
    nul["headline"] = "Heat pumps\x00cut fuel use"
    try:
        validate_finding(nul, "2026-12-30.json")
        raise AssertionError("expected NUL rejection")
    except ValueError:
        pass
    surrogate = dict(good)
    surrogate["context"] = "Broken \ud800 text."
    try:
        validate_finding(surrogate, "2026-12-30.json")
        raise AssertionError("expected unpaired surrogate rejection")
    except ValueError:
        pass


def test_art_today_uses_buenos_aires_calendar():
    # 02:00 UTC on 31 Dec is still 30 Dec in America/Buenos_Aires (UTC-3).
    assert art_today(datetime(2026, 12, 31, 2, 0, tzinfo=timezone.utc)) == date(2026, 12, 30)
    assert art_today(datetime(2026, 12, 31, 3, 0, tzinfo=timezone.utc)) == date(2026, 12, 31)


def test_homepage_hides_block_when_no_findings(db_path, tmp_path):
    client = _app(db_path, findings_dir=_empty_findings(tmp_path)).test_client()
    html = _get(client, "/").get_data(as_text=True)
    assert "Finding of the day" not in html
    assert SIGNUP_COPY not in html
    assert 'id="finding-of-the-day"' not in html
    metrics = client.get("/api/metrics").get_json()["finding_of_the_day"]
    assert metrics["homepage_views"] == 0


def test_homepage_shows_today_or_falls_back(db_path, monkeypatch):
    app = _app(db_path)
    client = app.test_client()
    _insert_finding(db_path, date="2026-12-28", headline=EARLIER_HEADLINE)
    _insert_finding(db_path, date="2026-12-30", headline=TODAY_HEADLINE)
    _insert_finding(
        db_path,
        date="2026-12-31",
        headline="A future finding that should stay hidden today",
        problem_slug="antimicrobial-resistance",
    )

    monkeypatch.setattr("app.findings.art_today", lambda when=None: date(2026, 12, 30))
    html = _get(client, "/").get_data(as_text=True)
    assert "Finding of the day" in html
    assert TODAY_HEADLINE in html
    assert EARLIER_HEADLINE not in html
    assert "A future finding that should stay hidden today" not in html
    assert "Savings were smaller in poorly insulated homes." in html
    assert "Source: International Energy Agency" in html
    assert 'rel="noopener noreferrer"' in html
    assert "Read more on Antimicrobial resistance" in html
    assert SIGNUP_COPY in html
    assert "Sign up" in html
    assert "daily" not in html.lower()
    assert "weekly" not in html.lower()
    assert "/go/finding/2026-12-30" in html

    monkeypatch.setattr("app.findings.art_today", lambda when=None: date(2026, 12, 29))
    fallback = _get(client, "/").get_data(as_text=True)
    assert EARLIER_HEADLINE in fallback
    assert TODAY_HEADLINE not in fallback
    assert "/go/finding/2026-12-28" in fallback


def test_problem_link_hidden_when_slug_unknown(db_path, monkeypatch):
    app = _app(db_path)
    client = app.test_client()
    _insert_finding(db_path, problem_slug="not-a-real-problem-slug")
    monkeypatch.setattr("app.findings.art_today", lambda when=None: date(2026, 12, 30))
    html = _get(client, "/").get_data(as_text=True)
    assert TODAY_HEADLINE in html
    assert "Read more on" not in html
    missing = _get(client, "/go/finding/2026-12-30/problem")
    assert missing.status_code == 404


def test_doi_source_renders_and_redirects(db_path, monkeypatch):
    findings_dir = Path(db_path).parent / "doi-findings"
    findings_dir.mkdir()
    shutil.copy(FIXTURES / "2026-12-30.json", findings_dir / "2026-12-30.json")
    app = _app(db_path, findings_dir=findings_dir)
    client = app.test_client()
    monkeypatch.setattr("app.findings.art_today", lambda when=None: date(2026, 12, 30))
    html = _get(client, "/").get_data(as_text=True)
    assert TODAY_HEADLINE in html
    response = _get(client, "/go/finding/2026-12-30?url=https://evil.example")
    assert response.status_code == 302
    assert response.headers["Location"] == "https://doi.org/10.1038/s41560-026-example"


def test_signup_validation_dedupe_csrf_honeypot_and_rate_limit(db_path, freeze_rate_limit_clock, monkeypatch):
    app = _app(db_path, CSRF_ENABLED=True, RATELIMIT_ENABLED=True)
    client = app.test_client()
    _insert_finding(db_path)
    monkeypatch.setattr("app.findings.art_today", lambda when=None: date(2026, 12, 30))
    page = _get(client, "/").get_data(as_text=True)
    token = page.split('name="csrf_token" value="', 1)[1].split('"', 1)[0]
    bad = client.post(
        "/finding/subscribe",
        data={"csrf_token": token, "email": "not-an-email"},
        follow_redirects=True,
    )
    assert b"Enter a valid email address." in bad.data
    missing = client.post("/finding/subscribe", data={"email": "ok@example.org"})
    assert missing.status_code == 400
    honeypot = client.post(
        "/finding/subscribe",
        data={"csrf_token": token, "email": "bot@example.org", "contact_website": "https://spam.example"},
    )
    assert honeypot.status_code == 303
    assert query(db_path, "SELECT COUNT(*) AS c FROM finding_subscriptions")[0]["c"] == 0
    first = client.post(
        "/finding/subscribe",
        data={"csrf_token": token, "email": "Reader@Example.org"},
        headers={"User-Agent": BROWSER_UA},
    )
    assert first.status_code == 303
    thanks = client.get(first.headers["Location"])
    assert thanks.status_code == 200
    assert b"Thanks! One more step: subscribe on Substack to get updates." in thanks.data
    assert b"Subscribe on Substack" in thanks.data
    assert b"weekly" not in thanks.data.lower()
    assert b"daily" not in thanks.data.lower()
    again = client.post(
        "/finding/subscribe",
        data={"csrf_token": token, "email": "reader@example.org"},
        headers={"User-Agent": BROWSER_UA},
    )
    assert again.status_code == 303
    rows = query(db_path, "SELECT email, source FROM finding_subscriptions")
    assert len(rows) == 1
    assert rows[0]["email"] == "reader@example.org"
    assert rows[0]["source"] == "finding_of_the_day"
    for i in range(6):
        client.post(
            "/finding/subscribe",
            data={"csrf_token": token, "email": f"user{i}@example.org"},
            headers={"User-Agent": BROWSER_UA},
        )
    limited = client.post(
        "/finding/subscribe",
        data={"csrf_token": token, "email": "late@example.org"},
        headers={"User-Agent": BROWSER_UA},
    )
    assert limited.status_code == 429


def test_signup_hidden_and_rejected_when_no_finding(db_path, tmp_path):
    client = _app(db_path, findings_dir=_empty_findings(tmp_path)).test_client()
    html = client.get("/").get_data(as_text=True)
    assert SIGNUP_COPY not in html
    response = client.post("/finding/subscribe", data={"email": "reader@example.org"})
    assert response.status_code == 302
    assert query(db_path, "SELECT COUNT(*) AS c FROM finding_subscriptions")[0]["c"] == 0


def test_metrics_and_redirect_safety(db_path, monkeypatch):
    app = _app(db_path)
    client = app.test_client()
    _insert_finding(db_path, source_url="https://www.iea.org/reports/heat-pumps")
    monkeypatch.setattr("app.findings.art_today", lambda when=None: date(2026, 12, 30))
    _get(client, "/")
    _get(client, "/", ua="Mozilla/5.0 (compatible; Googlebot/2.1)")
    source = _get(client, "/go/finding/2026-12-30")
    assert source.status_code == 302
    assert source.headers["Location"] == "https://www.iea.org/reports/heat-pumps"
    bot = _get(client, "/go/finding/2026-12-30", ua="curl/8.0")
    assert bot.status_code == 302
    problem = _get(client, "/go/finding/2026-12-30/problem")
    assert problem.status_code == 302
    assert problem.headers["Location"].endswith("/problems/antimicrobial-resistance")
    client.post(
        "/finding/subscribe",
        data={"email": "metrics@example.org"},
        headers={"User-Agent": BROWSER_UA},
    )
    _get(client, "/go/finding/substack")
    payload = client.get("/api/metrics").get_json()
    finding = payload["finding_of_the_day"]
    assert finding["homepage_views"] == 1
    assert finding["source_clicks"] == 1
    assert finding["problem_clicks"] == 1
    assert finding["signups"] == 1
    assert finding["substack_clicks"] == 1
    dumped = json.dumps(payload)
    assert "metrics@example.org" not in dumped
    assert "@" not in dumped

    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE findings SET source_url = ? WHERE date = ?",
        ("javascript:alert(1)", "2026-12-30"),
    )
    conn.commit()
    conn.close()
    blocked = _get(client, "/go/finding/2026-12-30?next=https://evil.example")
    assert blocked.status_code == 404
    unknown = _get(client, "/go/finding/1999-01-01")
    assert unknown.status_code == 404


def test_future_finding_redirects_are_404_and_uncounted(db_path, monkeypatch):
    app = _app(db_path)
    client = app.test_client()
    _insert_finding(db_path, date="2026-12-31", headline="A future finding that should stay hidden today")
    monkeypatch.setattr("app.findings.art_today", lambda when=None: date(2026, 12, 30))
    source = _get(client, "/go/finding/2026-12-31")
    problem = _get(client, "/go/finding/2026-12-31/problem")
    assert source.status_code == 404
    assert problem.status_code == 404
    metrics = client.get("/api/metrics").get_json()["finding_of_the_day"]
    assert metrics["source_clicks"] == 0
    assert metrics["problem_clicks"] == 0


def test_retraction_follows_finding_files(db_path, tmp_path, monkeypatch):
    findings_dir = _copy_fixtures(tmp_path, "2026-12-28.json", "2026-12-30.json")
    app = _app(db_path, findings_dir=findings_dir)
    client = app.test_client()
    monkeypatch.setattr("app.findings.art_today", lambda when=None: date(2026, 12, 30))
    html = _get(client, "/").get_data(as_text=True)
    assert TODAY_HEADLINE in html

    (findings_dir / "2026-12-30.json").unlink()
    with app.app_context():
        init_db()
    html = _get(client, "/").get_data(as_text=True)
    assert TODAY_HEADLINE not in html
    assert EARLIER_HEADLINE in html
    assert _get(client, "/go/finding/2026-12-30").status_code == 404

    invalid = json.loads((FIXTURES / "2026-12-28.json").read_text())
    invalid["headline"] = "x" * 121
    (findings_dir / "2026-12-28.json").write_text(json.dumps(invalid), encoding="utf-8")
    with app.app_context():
        init_db()
    html = _get(client, "/").get_data(as_text=True)
    assert EARLIER_HEADLINE not in html
    assert "Finding of the day" not in html
    assert _get(client, "/go/finding/2026-12-28").status_code == 404

    for path in findings_dir.glob("*.json"):
        path.unlink()
    with app.app_context():
        init_db()
    html = _get(client, "/").get_data(as_text=True)
    assert "Finding of the day" not in html
    assert SIGNUP_COPY not in html
    assert query(db_path, "SELECT COUNT(*) AS c FROM findings")[0]["c"] == 0
    assert _get(client, "/go/finding/2026-12-28").status_code == 404
    assert _get(client, "/go/finding/2026-12-30/problem").status_code == 404


def test_malformed_finding_files_do_not_crash_startup(db_path, tmp_path, caplog):
    findings_dir = tmp_path / "crash-findings"
    findings_dir.mkdir()
    shutil.copy(FIXTURES / "2026-12-30.json", findings_dir / "2026-12-30.json")
    (findings_dir / "2026-12-21.json").write_text("[" * 10000 + "]" * 10000, encoding="utf-8")
    nul = json.loads((FIXTURES / "2026-12-28.json").read_text())
    nul["date"] = "2026-12-22"
    nul["headline"] = "Hidden\x00headline"
    (findings_dir / "2026-12-22.json").write_text(json.dumps(nul), encoding="utf-8")
    surrogate = json.loads((FIXTURES / "2026-12-28.json").read_text())
    surrogate["date"] = "2026-12-23"
    surrogate["context"] = "Broken \ud800 sentence."
    (findings_dir / "2026-12-23.json").write_text(
        json.dumps(surrogate, ensure_ascii=True), encoding="utf-8"
    )
    empty_caveat = json.loads((FIXTURES / "2026-12-28.json").read_text())
    empty_caveat["date"] = "2026-12-24"
    empty_caveat["caveat"] = "  "
    (findings_dir / "2026-12-24.json").write_text(json.dumps(empty_caveat), encoding="utf-8")

    with caplog.at_level("WARNING"):
        app = _app(db_path, findings_dir=findings_dir)
    rows = query(db_path, "SELECT date FROM findings ORDER BY date")
    assert [row["date"] for row in rows] == ["2026-12-30"]
    assert "Skipping invalid finding file 2026-12-21.json" in caplog.text
    assert "Skipping invalid finding file 2026-12-22.json" in caplog.text
    assert "Skipping invalid finding file 2026-12-23.json" in caplog.text
    assert "Skipping invalid finding file 2026-12-24.json" in caplog.text
    assert app.test_client().get("/health").status_code == 200


def test_bot_and_prefetch_signups_are_ignored(db_path, monkeypatch):
    app = _app(db_path)
    client = app.test_client()
    _insert_finding(db_path)
    monkeypatch.setattr("app.findings.art_today", lambda when=None: date(2026, 12, 30))
    for headers in (
        {"User-Agent": "curl/8.0"},
        {"User-Agent": "python-requests/2.32.0"},
        {"User-Agent": BROWSER_UA, "Purpose": "prefetch"},
        {"User-Agent": BROWSER_UA, "Sec-Purpose": "prefetch"},
        {"User-Agent": "Mozilla/5.0 (compatible; Googlebot/2.1)"},
    ):
        response = client.post(
            "/finding/subscribe",
            data={"email": "bot@example.org"},
            headers=headers,
        )
        assert response.status_code == 303
    assert query(db_path, "SELECT COUNT(*) AS c FROM finding_subscriptions")[0]["c"] == 0
    metrics = client.get("/api/metrics").get_json()["finding_of_the_day"]
    assert metrics["signups"] == 0
    ok = client.post(
        "/finding/subscribe",
        data={"email": "reader@example.org"},
        headers={"User-Agent": BROWSER_UA},
    )
    assert ok.status_code == 303
    assert query(db_path, "SELECT COUNT(*) AS c FROM finding_subscriptions")[0]["c"] == 1


REAL_BROWSER_UAS = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (Linux; Android 11; CUBOT KINGKONG 5) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/96.0.4664.104 Mobile Safari/537.36",
    "Mozilla/5.0 (Linux; Android 13; SAMSUNG SM-S911B) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/23.0 Chrome/115.0.0.0 Mobile Safari/537.36",
)
NAMED_BOT_UAS = (
    "Mozilla/5.0 (compatible; Googlebot/2.1)",
    "bingbot/2.0",
    "AhrefsBot/7.0",
    "facebookexternalhit/1.1",
    "Twitterbot/1.0",
    "Slackbot-LinkExpanding",
    "curl/8.0",
    "python-requests/2.32.0",
    "wget/1.21",
)


def test_real_browser_signups_are_stored_and_bots_are_not(db_path, monkeypatch):
    app = _app(db_path)
    client = app.test_client()
    _insert_finding(db_path)
    monkeypatch.setattr("app.findings.art_today", lambda when=None: date(2026, 12, 30))
    for index, ua in enumerate(REAL_BROWSER_UAS):
        response = client.post(
            "/finding/subscribe",
            data={"email": f"reader{index}@example.org"},
            headers={"User-Agent": ua},
        )
        assert response.status_code == 303
        assert response.headers["Location"].endswith("/finding/thanks")
    stored = {row["email"] for row in query(db_path, "SELECT email FROM finding_subscriptions")}
    assert stored == {f"reader{index}@example.org" for index in range(len(REAL_BROWSER_UAS))}

    for ua in NAMED_BOT_UAS:
        response = client.post(
            "/finding/subscribe",
            data={"email": "bot-signup@example.org"},
            headers={"User-Agent": ua},
        )
        assert response.status_code == 303
    missing = client.post(
        "/finding/subscribe",
        data={"email": "missing-ua@example.org"},
        headers={"User-Agent": ""},
    )
    assert missing.status_code == 303
    stored = {row["email"] for row in query(db_path, "SELECT email FROM finding_subscriptions")}
    assert "bot-signup@example.org" not in stored
    assert "missing-ua@example.org" not in stored
    metrics = client.get("/api/metrics").get_json()["finding_of_the_day"]
    assert metrics["signups"] == len(REAL_BROWSER_UAS)


def test_cubot_views_and_clicks_are_counted(db_path, monkeypatch):
    app = _app(db_path)
    client = app.test_client()
    _insert_finding(db_path, source_url="https://www.iea.org/reports/heat-pumps")
    monkeypatch.setattr("app.findings.art_today", lambda when=None: date(2026, 12, 30))
    cubot = REAL_BROWSER_UAS[4]
    _get(client, "/", ua=cubot)
    source = _get(client, "/go/finding/2026-12-30", ua=cubot)
    problem = _get(client, "/go/finding/2026-12-30/problem", ua=cubot)
    assert source.status_code == 302
    assert problem.status_code == 302
    metrics = client.get("/api/metrics").get_json()["finding_of_the_day"]
    assert metrics["homepage_views"] == 1
    assert metrics["source_clicks"] == 1
    assert metrics["problem_clicks"] == 1


def test_privacy_mentions_finding_consent_version(db_path):
    html = _app(db_path).test_client().get("/privacy").get_data(as_text=True)
    assert "consent version" in html


def test_no_findings_homepage_matches_main_spacing(db_path, tmp_path):
    html = _app(db_path, findings_dir=_empty_findings(tmp_path)).test_client().get("/").get_data(as_text=True)
    assert "Finding of the day" not in html
    start = html.find("You’ll create a free account first")
    assert start != -1
    featured_close = html.find("</section>", start)
    assert featured_close != -1
    # Main leaves four blank lines between the featured section and the next block.
    assert html[featured_close:].startswith("</section>\n\n\n\n\n")
    assert not html[featured_close:].startswith("</section>\n\n\n\n\n\n")


def test_csp_byte_identical_with_finding(db_path, monkeypatch):
    app = _app(db_path)
    client = app.test_client()
    hidden = client.get("/")
    assert hidden.headers["Content-Security-Policy"] == BASELINE_CSP
    _insert_finding(db_path)
    monkeypatch.setattr("app.findings.art_today", lambda when=None: date(2026, 12, 30))
    shown = client.get("/")
    thanks = client.get("/finding/thanks")
    assert shown.headers["Content-Security-Policy"] == BASELINE_CSP
    assert thanks.headers["Content-Security-Policy"] == BASELINE_CSP
    assert shown.headers["Content-Security-Policy"] == hidden.headers["Content-Security-Policy"]
