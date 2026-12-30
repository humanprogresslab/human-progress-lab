"""JSON-LD, /llms.txt, and problem-page short answers."""
from __future__ import annotations

import csv
import json
import re
from datetime import datetime
from pathlib import Path

from markupsafe import escape

from app import create_app
from app.config import TestConfig
from app.db import SCHEMA_VERSION
from app.short_answers import CSV_PATH, SHORT_ANSWER_SEED_KEY, load_short_answer_rows
from conftest import query

BASE = "https://human-progress-lab.vercel.app"
ROOT = Path(__file__).resolve().parent.parent
BASELINE_CSP = (
    "default-src 'self'; img-src 'self' data: https:; "
    "frame-src https://www.youtube-nocookie.com https://*.substack.com; "
    "style-src 'self' 'unsafe-inline'; script-src 'self'; font-src 'self'; "
    "object-src 'none'; form-action 'self'; frame-ancestors 'none'; base-uri 'self'"
)
ISO_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?)?$"
)
ABS_RE = re.compile(r"^https?://[^/]+/")
LD_RE = re.compile(
    r'<script type="application/ld\+json">(.*?)</script>',
    flags=re.S,
)


def public_client(db_path, **overrides):
    app = create_app(
        TestConfig, DATABASE=str(db_path), PUBLIC_BASE_URL=BASE, SEED_SAMPLE_DATA=True, **overrides
    )
    return app.test_client()


def extract_ld(html):
    blocks = LD_RE.findall(html)
    assert blocks, "missing JSON-LD block"
    parsed = [json.loads(block) for block in blocks]
    return parsed


def format_visible_date(value):
    dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return dt.strftime("%b %-d, %Y")


def assert_absolute(url):
    assert isinstance(url, str) and ABS_RE.match(url), url


def test_schema_version_includes_short_answer(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    assert SCHEMA_VERSION == 14
    cols = {row[1] for row in query(db_path, "PRAGMA table_info(problems)")}
    assert "short_answer" in cols
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = 'schema_version'")[0][0] == "14"


def test_short_answer_csv_has_95_sourced_rows():
    rows = load_short_answer_rows()
    assert CSV_PATH == ROOT / "data" / "short-answers.csv"
    assert len(rows) == 95
    slugs = [row["slug"] for row in rows]
    assert len(slugs) == len(set(slugs))
    with CSV_PATH.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        assert reader.fieldnames == [
            "slug",
            "short_answer",
            "source_fields_used",
            "changed_vs_previous",
        ]
    for row in rows:
        assert row["short_answer"]
        assert row["source_fields_used"].startswith("description")
        assert "Bottleneck" in row["source_fields_used"]
        assert row["changed_vs_previous"] in {"yes", "no"}


def test_seed_fills_short_answers_and_does_not_overwrite(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    filled = query(
        db_path,
        "SELECT COUNT(*) FROM problems WHERE short_answer IS NOT NULL AND trim(short_answer) != ''",
    )[0][0]
    assert filled == 95
    csv_by_slug = {row["slug"]: row["short_answer"] for row in load_short_answer_rows()}
    db_rows = query(db_path, "SELECT slug, short_answer FROM problems")
    for row in db_rows:
        assert row["short_answer"] == csv_by_slug[row["slug"]]
    assert query(
        db_path, "SELECT value FROM schema_meta WHERE key = ?", (SHORT_ANSWER_SEED_KEY,)
    )[0][0] == "done"

    conn_sql = "UPDATE problems SET short_answer = ? WHERE slug = ?"
    import sqlite3

    conn = sqlite3.connect(db_path)
    conn.execute(conn_sql, ("Curator edited short answer.", "antimicrobial-resistance"))
    conn.commit()
    conn.close()

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    with app.app_context():
        from app.db import init_db

        init_db()
    kept = query(
        db_path,
        "SELECT short_answer FROM problems WHERE slug = 'antimicrobial-resistance'",
    )[0][0]
    assert kept == "Curator edited short answer."


def test_short_answer_seed_runs_after_copy_markers(db_path):
    source = (ROOT / "app" / "db.py").read_text(encoding="utf-8")
    for fn in ("_init_sqlite", "_init_postgres"):
        start = source.index(f"def {fn}")
        end = source.index("\ndef ", start + 1)
        body = source[start:end]
        copy_at = body.index("apply_copy_plain_language")
        seed_at = body.index("seed_short_answers")
        assert copy_at < seed_at, fn

    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    markers = {
        row[0]
        for row in query(
            db_path,
            "SELECT key FROM schema_meta WHERE key LIKE 'copy_plain_language%' "
            "OR key = ?",
            (SHORT_ANSWER_SEED_KEY,),
        )
    }
    assert "copy_plain_language_b3v4" in markers
    assert SHORT_ANSWER_SEED_KEY in markers


def test_short_answers_match_live_catalog_text(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    rows = load_short_answer_rows()
    assert len(rows) == 95
    problems = {
        row["slug"]: row
        for row in query(db_path, "SELECT id, slug, description, short_answer FROM problems")
    }
    for row in rows:
        problem = problems[row["slug"]]
        assert problem["short_answer"] == row["short_answer"]
        notes = query(
            db_path,
            "SELECT title, content FROM research_notes WHERE problem_id = ?",
            (problem["id"],),
        )
        blob = (problem["description"] or "") + "\n" + "\n".join(
            f"{note['title'] or ''}\n{note['content'] or ''}" for note in notes
        )
        protected = row["short_answer"]
        for abbr in (
            "U.S.", "U.K.", "St.", "Dr.", "vs.", "al.", "Sep.", "Oct.", "Dec.",
            "Jan.", "Feb.", "Mar.", "Apr.", "Jun.", "Jul.", "Aug.", "Nov.",
        ):
            protected = protected.replace(abbr, abbr.replace(".", "\0"))
        for sent in re.split(r"(?<=[.!?])\s+", protected):
            piece = sent.replace("\0", ".")
            core = piece.rstrip(".")
            assert core in blob or piece in blob, (row["slug"], core)


def test_empty_short_answer_hides_block(db_path):
    client = public_client(db_path)
    import sqlite3

    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE problems SET short_answer = NULL WHERE slug = 'antimicrobial-resistance'"
    )
    conn.commit()
    conn.close()
    html = client.get("/problems/antimicrobial-resistance").data.decode()
    assert 'class="short-answer"' not in html
    assert "Short answer" not in html
    assert "Last updated:" in html


def test_problem_page_shows_short_answer_and_last_updated(db_path):
    client = public_client(db_path)
    html = client.get("/problems/antimicrobial-resistance").data.decode()
    row = query(
        db_path,
        "SELECT short_answer, updated_at, created_at FROM problems WHERE slug = 'antimicrobial-resistance'",
    )[0]
    assert 'class="short-answer"' in html
    assert "Short answer" in html
    assert str(escape(row["short_answer"])) in html
    payload = extract_ld(html)[0]
    shown = format_visible_date(payload["dateModified"])
    assert f"Last updated: {shown}" in html
    assert payload["dateModified"][:10] == str(row["updated_at"])[:10]


def test_problem_jsonld_article_structure(db_path):
    client = public_client(db_path)
    html = client.get("/problems/antimicrobial-resistance").data.decode()
    assert html.count('type="application/ld+json"') == 1
    payload = extract_ld(html)[0]
    assert payload["@context"] == "https://schema.org"
    assert payload["@type"] == "Article"
    for key in ("headline", "name", "description", "url", "dateModified", "publisher"):
        assert key in payload, key
    assert payload["headline"] == "Antimicrobial resistance"
    assert payload["name"] == payload["headline"]
    row = query(
        db_path,
        "SELECT description, created_at, updated_at FROM problems WHERE slug = 'antimicrobial-resistance'",
    )[0]
    assert payload["description"] == re.sub(r"\s+", " ", row["description"]).strip()
    assert_absolute(payload["url"])
    assert payload["url"] == f"{BASE}/problems/antimicrobial-resistance"
    assert ISO_RE.match(payload["dateModified"])
    if row["created_at"]:
        assert ISO_RE.match(payload["datePublished"])
    publisher = payload["publisher"]
    assert publisher["@type"] == "Organization"
    assert publisher["name"] == "Human Progress Lab"
    assert_absolute(publisher["url"])
    assert payload["citation"]
    for cite in payload["citation"]:
        assert cite["@type"] == "CreativeWork"
        assert cite.get("name")
        assert_absolute(cite["url"])
    if payload.get("mentions"):
        for org in payload["mentions"]:
            assert org["@type"] == "Organization"
            assert org["name"]
            if org.get("url"):
                assert_absolute(org["url"])
        assert payload["about"] == payload["mentions"]


def test_homepage_jsonld_organization_and_website(db_path):
    html = public_client(db_path).get("/").data.decode()
    payload = extract_ld(html)[0]
    assert payload["@context"] == "https://schema.org"
    types = {item["@type"]: item for item in payload["@graph"]}
    org = types["Organization"]
    site = types["WebSite"]
    assert org["name"] == "Human Progress Lab"
    assert_absolute(org["url"])
    assert site["name"] == "Human Progress Lab"
    assert_absolute(site["url"])
    action = site["potentialAction"]
    assert action["@type"] == "SearchAction"
    assert "{search_term_string}" in action["target"]
    assert action["target"].startswith(BASE)


def test_jsonld_escapes_script_breakers(db_path):
    client = public_client(db_path)
    import sqlite3

    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE problems SET title = ?, description = ? WHERE slug = 'antimicrobial-resistance'",
        ('Break </script><script>alert(1)</script>', 'Desc </script> still here.'),
    )
    conn.commit()
    conn.close()
    html = client.get("/problems/antimicrobial-resistance").data.decode()
    block = LD_RE.search(html).group(1)
    assert "</script>" not in block
    assert "<" not in block
    payload = json.loads(block)
    assert payload["headline"] == "Break </script><script>alert(1)</script>"
    assert "<script>alert(1)</script>" not in html.split('application/ld+json">', 1)[1].split("</script>", 1)[0]


def test_csp_unchanged_with_jsonld(db_path):
    client = public_client(db_path)
    home = client.get("/")
    problem = client.get("/problems/antimicrobial-resistance")
    llms = client.get("/llms.txt")
    assert home.headers["Content-Security-Policy"] == BASELINE_CSP
    assert problem.headers["Content-Security-Policy"] == BASELINE_CSP
    assert llms.headers["Content-Security-Policy"] == BASELINE_CSP
    assert "unsafe-inline" not in home.headers["Content-Security-Policy"].split("script-src")[1].split(";")[0]


def test_llms_txt_lists_catalog_from_database(db_path):
    client = public_client(db_path)
    response = client.get("/llms.txt")
    assert response.status_code == 200
    assert response.headers["Content-Type"] == "text/plain; charset=utf-8"
    assert "public" in response.headers["Cache-Control"]
    body = response.data.decode()
    assert body.startswith("# Human Progress Lab\n")
    assert (
        "> Human Progress Lab is a public catalog of real human problems, from affordable "
        "housing and clean water to disease prevention and energy."
    ) in body
    assert "Aiming AI, science, and builders at real human problems" in body
    assert "This is a free, public catalog of 95 real human problems." in body
    for path in ("/", "/open-questions", "/about", "/privacy", "/suggest", "/partner"):
        assert f"]({BASE}{path})" in body
    rows = query(db_path, "SELECT slug, title, description FROM problems")
    assert len(rows) == 95
    for row in rows:
        assert f"]({BASE}/problems/{row['slug']})" in body
        assert row["title"] in body
    robots = client.get("/robots.txt").data.decode()
    assert "Allow: /" in robots
    assert "Disallow:" not in robots
    sitemap = client.get("/sitemap.xml").data.decode()
    assert f"{BASE}/llms.txt" not in sitemap


def test_curator_can_edit_short_answer(db_path):
    from conftest import ensure_signed_in

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    client = app.test_client()
    ensure_signed_in(client)
    problem = query(db_path, "SELECT * FROM problems WHERE slug = 'antimicrobial-resistance'")[0]
    response = client.post(
        f"/problems/{problem['id']}/edit",
        data={
            "title": problem["title"],
            "description": problem["description"],
            "domain": problem["domain"],
            "status": problem["status"],
            "priority": problem["priority"],
            "stage": problem["stage"],
            "progress": str(problem["progress"]),
            "short_answer": "Edited short answer for curator review.",
        },
    )
    assert response.status_code == 302
    saved = query(db_path, "SELECT short_answer FROM problems WHERE id = ?", (problem["id"],))[0][0]
    assert saved == "Edited short answer for curator review."
    html = client.get("/problems/antimicrobial-resistance").data.decode()
    assert "Edited short answer for curator review." in html
