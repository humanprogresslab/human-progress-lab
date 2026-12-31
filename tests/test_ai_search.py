"""JSON-LD, /llms.txt, and the existing Updated date."""
from __future__ import annotations

import json
import re
from datetime import datetime

from app import create_app
from app.config import TestConfig
from conftest import query

BASE = "https://human-progress-lab.vercel.app"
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


def test_problem_page_keeps_a_single_updated_date(db_path):
    client = public_client(db_path)
    html = client.get("/problems/antimicrobial-resistance").data.decode()
    payload = extract_ld(html)[0]
    shown = format_visible_date(payload["dateModified"])
    assert "Last updated:" not in html
    assert 'class="last-updated"' not in html
    breadcrumb = re.search(
        r'<span>Updated ([A-Z][a-z]{2} \d{1,2}, \d{4}) · <a href="[^"]*#catalog">Back to catalog</a></span>',
        html,
    )
    assert breadcrumb, "missing the existing Updated line"
    assert breadcrumb.group(1) == shown
    assert html.count('Back to catalog</a></span>') == 1
    assert 'class="short-answer"' not in html
    assert "Short answer" not in html


def test_jsonld_citation_doi_strips_known_trailing_suffix(db_path):
    client = public_client(db_path)
    html = client.get(
        "/problems/removing-arsenic-from-drinking-water-with-low-cost-rural-treatment"
    ).data.decode()
    payload = extract_ld(html)[0]
    identifiers = [cite.get("identifier") for cite in payload["citation"] if cite.get("identifier")]
    assert "10.3389/fenvs.2015.00030" in identifiers
    assert "10.3389/fenvs.2015.00030/full" not in identifiers
    for ident in identifiers:
        assert not ident.lower().endswith(("/full", "/abstract", "/pdf", "/epdf", "/meta"))


def test_jsonld_organization_name_is_not_the_note_headline(db_path):
    client = public_client(db_path)
    slug = "screening-synthetic-dna-orders-to-prevent-the-misuse-of-dangerous-pathogens"
    html = client.get(f"/problems/{slug}").data.decode()
    payload = extract_ld(html)[0]
    names = [org["name"] for org in payload.get("mentions") or []]
    assert "IBBIS" in names
    assert "Free, open-source screening tools lower the cost of checking orders" not in names
    rows = query(
        db_path,
        "SELECT n.title, n.author FROM research_notes n "
        "JOIN problems p ON p.id = n.problem_id "
        "WHERE p.slug = ? AND n.note_type = 'Organization'",
        (slug,),
    )
    headlines = {row["title"] for row in rows if row["title"] != row["author"]}
    for name in names:
        assert name not in headlines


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


def test_cervical_jsonld_and_llms_use_catalog_baseline(db_path):
    client = public_client(db_path)
    slug = "eliminating-cervical-cancer-through-hpv-vaccination-and-screening"
    phrase = "compared with 23.1 deaths expected without vaccination, based on past death rates"
    html = client.get(f"/problems/{slug}").data.decode()
    payload = extract_ld(html)[0]
    description = payload["description"]
    assert phrase in description
    assert "2000–2014" not in description
    assert "2000-2014" not in description
    llms = client.get("/llms.txt").data.decode()
    line = next(item for item in llms.splitlines() if f"/problems/{slug}" in item)
    assert phrase in line
    assert "2000–2014" not in line
    assert "2000-2014" not in line
    assert "2000–2014" not in llms
    assert "2000-2014" not in llms
