"""Who's investing block: allowlist, states, freshness, and unchanged pages."""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import sys
from datetime import date
from pathlib import Path

from app import create_app
from app.config import TestConfig
from app.whos_investing import (
    ALLOWLIST,
    DATA_SHA256,
    funding_cutoff,
    section_for_slug,
)

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "whos_investing" / "pilot.json"
GLP1 = "treating-obesity-and-widening-access-to-glp-1-medicines"
ELDER = "supporting-overstretched-elder-care-workers-with-care-robots"
CANCER = "finding-many-cancers-early-with-a-single-blood-test"
# SHA-256 of CSRF-normalized HTML captured from main before this block landed.
# Community thread clocks are replaced with TIME so the digest stays stable.
OTHER_PAGES = {
    CANCER: "504d26fde631f6a0ebf4d418e5004979c540f9815dd3db9d2e37ac0c897d4c2a",
    "eliminating-cervical-cancer-through-hpv-vaccination-and-screening":
        "7a97d9bc4d5df5c6e3e6602b019f3852d6195c987f93d8fdf484125c781a352b",
    "finding-undiagnosed-tuberculosis-with-ai-reading-of-chest-x-rays":
        "eaec2c5d50a451463154271d572423fe34cab8b70dcf43f4401538bea94bf5a5",
    "safe-drinking-water-and-sanitation-access":
        "e6a6d4970a5390c1b0c95cd26a58000bd0027e9abf7b71b121aab13619f41a99",
}
CSRF = re.compile(r'(name="csrf_token" value=")[^"]+(")')
ART_STAMP = re.compile(r"Jan 2, 2027, \d{1,2}:\d{2} [AP]M ART")
CHECKED_ON = date(2027, 1, 2)


def _seeded(db_path, **overrides):
    values = {"SEED_SAMPLE_DATA": True}
    values.update(overrides)
    return create_app(TestConfig, DATABASE=str(db_path), **values)


def _html(client, slug):
    response = client.get(f"/problems/{slug}")
    assert response.status_code == 200
    return response.get_data(as_text=True)


def _normalized(html):
    html = CSRF.sub(r"\1CSRF\2", html)
    return ART_STAMP.sub("Jan 2, 2027, TIME ART", html)


def _pilot():
    return json.loads(DATA.read_text(encoding="utf-8"))


def _write_payload(path, payload):
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def _page(payload, slug):
    return next(page for page in payload["pages"] if page["page_slug"] == slug)


def test_pilot_json_is_byte_exact():
    digest = hashlib.sha256(DATA.read_bytes()).hexdigest()
    assert digest == DATA_SHA256
    assert digest == "b71eef063c2304a8dcdb5b0608db1889f61c3fa685e55fe2e262d87b3b79ac13"


def test_allowlist_is_glp1_and_elder_care_only():
    payload = _pilot()
    slugs = {page["page_slug"] for page in payload["pages"]}
    assert GLP1 in slugs and ELDER in slugs and CANCER in slugs
    assert ALLOWLIST == {GLP1, ELDER}
    assert section_for_slug(CANCER) is None
    assert section_for_slug(GLP1) is not None
    assert section_for_slug(ELDER) is not None


def test_full_state_on_glp1_and_elder_care_pages(db_path):
    client = _seeded(db_path).test_client()
    for slug, company, amount in (
        (GLP1, "Novo Nordisk", "$288,221"),
        (ELDER, "Toyota Motor Corporation", "$1,011,827"),
    ):
        html = _html(client, slug)
        assert 'id="whos-investing"' in html
        assert "Who's investing" in html
        assert "Facts only, not investment advice." in html
        assert "Public companies" in html
        assert "Recent funding rounds and grants" in html
        assert company in html
        assert amount in html
        assert "A selection of public companies and recent funding related to this problem." in html
        assert html.index("Who's investing") < html.index("Top bottlenecks")
        assert 'href="https://finance.yahoo.com' not in html
        assert "NYSE:" in html or "HKEX:" in html
        block = html.split('id="whos-investing"', 1)[1].split('id="bottleneck"', 1)[0]
        assert "<a " not in block.split("wi-ticker", 1)[1].split("</span>", 1)[0]
        assert "price" not in block.lower()


def test_glp1_block_sits_between_existing_work_and_bottlenecks(db_path):
    html = _html(_seeded(db_path).test_client(), GLP1)
    existing = html.index(">Existing work</h2>")
    investing = html.index('id="whos-investing"')
    bottlenecks = html.index('id="bottleneck"')
    later_notes = html.index('id="existing-work"')
    assert existing < investing < bottlenecks < later_notes


def test_elder_care_block_starts_main_column_when_existing_work_is_absent(db_path):
    html = _html(_seeded(db_path).test_client(), ELDER)
    main = html.split('<div class="main">', 1)[1]
    assert 'id="whos-investing"' in main
    assert main.index('id="whos-investing"') < main.index('id="bottleneck"')
    assert ">Existing work</h2>" not in html.split('id="bottleneck"', 1)[0]


def test_cancer_page_does_not_show_unused_pilot_entry(db_path):
    html = _html(_seeded(db_path).test_client(), CANCER)
    assert 'id="whos-investing"' not in html
    assert "Who's investing" not in html
    assert "Moderna" not in html
    assert "whos-investing.css" not in html


def test_funding_only_state_hides_companies(db_path, tmp_path):
    payload = _pilot()
    page = _page(payload, GLP1)
    page["companies"] = []
    page["funding"] = page["funding"][:1]
    path = _write_payload(tmp_path / "funding-only.json", payload)
    html = _html(_seeded(db_path, WHOS_INVESTING_PATH=str(path)).test_client(), GLP1)
    assert "A selection of recent funding rounds and grants related to this problem." in html
    assert "Recent funding rounds and grants" in html
    assert "Public companies" not in html.split('id="whos-investing"', 1)[1].split('id="bottleneck"', 1)[0]
    assert "Facts only, not investment advice." in html
    assert "$288,221" in html


def test_companies_only_state_hides_funding(db_path, tmp_path):
    payload = _pilot()
    page = _page(payload, GLP1)
    page["companies"] = page["companies"][:2]
    page["funding"] = []
    path = _write_payload(tmp_path / "companies-only.json", payload)
    html = _html(_seeded(db_path, WHOS_INVESTING_PATH=str(path)).test_client(), GLP1)
    block = html.split('id="whos-investing"', 1)[1].split('id="bottleneck"', 1)[0]
    assert "A selection of public companies working on this problem." in html
    assert "Public companies" in block
    assert "Recent funding rounds and grants" not in block
    assert "Novo Nordisk" in block
    assert "Eli Lilly" in block
    assert "Facts only, not investment advice." in block


def test_hidden_state_renders_nothing(db_path, tmp_path):
    payload = _pilot()
    page = _page(payload, GLP1)
    page["companies"] = []
    page["funding"] = []
    path = _write_payload(tmp_path / "hidden.json", payload)
    html = _html(_seeded(db_path, WHOS_INVESTING_PATH=str(path)).test_client(), GLP1)
    assert 'id="whos-investing"' not in html
    assert "Who's investing" not in html
    assert "Facts only, not investment advice." not in html
    assert "whos-investing.css" not in html
    existing = html.index(">Existing work</h2>")
    bottlenecks = html.index('id="bottleneck"')
    between = html[existing:bottlenecks]
    assert "whos-investing" not in between


def test_long_content_state_keeps_full_text(db_path, tmp_path):
    payload = _pilot()
    page = _page(payload, GLP1)
    long_word = "supercalifragilistic" * 12
    page["companies"] = [{
        "name": "Example Devices " + long_word,
        "ticker": "LONG",
        "exchange": "NYSE",
        "description": "This company publishes a long sourced description that should wrap in full without an ellipsis or collapsed row.",
        "sources": [{
            "title": "Example Devices: a very long source title used to check wrapping of the citation label",
            "url": "https://example.com/long-source",
            "type": "company_website",
        }],
    }]
    page["funding"] = [{
        "recipient": "Example Lab " + long_word,
        "type": "grant",
        "amount": "$12 million",
        "date": "2026-06-01",
        "date_type": "announcement",
        "funders": "Example Foundation with a long funder name that should wrap onto another line",
        "description": "A long funding description that stays fully visible so readers can see what the money supports.",
        "sources": [{
            "title": "Example Foundation announces support",
            "url": "https://example.com/grant",
            "type": "company_press_release",
        }],
    }]
    path = _write_payload(tmp_path / "long.json", payload)
    html = _html(_seeded(db_path, WHOS_INVESTING_PATH=str(path)).test_client(), GLP1)
    block = html.split('id="whos-investing"', 1)[1].split('id="bottleneck"', 1)[0]
    assert long_word in block
    assert "without an ellipsis" in block
    assert "…" not in block
    assert "Public companies" in block
    assert "Recent funding rounds and grants" in block


def test_stale_funding_is_dropped_from_checked_on_not_today(db_path, tmp_path):
    payload = _pilot()
    page = _page(payload, GLP1)
    page["companies"] = []
    page["funding"] = [
        {
            "recipient": "Fresh Lab",
            "type": "grant",
            "amount": "$10 million",
            "date": "2025-01-02",
            "date_type": "announcement",
            "sources": [{
                "title": "Fresh Lab grant",
                "url": "https://example.com/fresh",
                "type": "company_press_release",
            }],
        },
        {
            "recipient": "Stale Lab",
            "type": "grant",
            "amount": "$9 million",
            "date": "2025-01-01",
            "date_type": "announcement",
            "sources": [{
                "title": "Stale Lab grant",
                "url": "https://example.com/stale",
                "type": "company_press_release",
            }],
        },
    ]
    path = _write_payload(tmp_path / "stale.json", payload)
    html = _html(_seeded(db_path, WHOS_INVESTING_PATH=str(path)).test_client(), GLP1)
    block = html.split('id="whos-investing"', 1)[1].split('id="bottleneck"', 1)[0]
    assert "Fresh Lab" in block
    assert "$10 million" in block
    assert "Stale Lab" not in block
    assert "$9 million" not in block
    assert funding_cutoff(CHECKED_ON) == date(2025, 1, 2)


def test_default_cutoff_uses_checked_on_when_it_differs_from_today(tmp_path):
    payload = _pilot()
    payload["checked_on"] = "2026-06-01"
    page = _page(payload, GLP1)
    page["companies"] = []
    page["funding"] = [
        {
            "recipient": "Checked-on Fresh Lab",
            "type": "grant",
            "amount": "$10 million",
            "date": "2024-06-01",
            "date_type": "announcement",
            "sources": [{
                "title": "Checked-on Fresh Lab grant",
                "url": "https://example.com/checked-on-fresh",
                "type": "company_press_release",
            }],
        },
        {
            "recipient": "Checked-on Stale Lab",
            "type": "grant",
            "amount": "$9 million",
            "date": "2024-05-31",
            "date_type": "announcement",
            "sources": [{
                "title": "Checked-on Stale Lab grant",
                "url": "https://example.com/checked-on-stale",
                "type": "company_press_release",
            }],
        },
    ]
    path = _write_payload(tmp_path / "checked-on.json", payload)
    section = section_for_slug(GLP1, path=path)
    assert section is not None
    recipients = [row["parties"][0]["value"] for row in section["funding"]]
    assert recipients == ["Checked-on Fresh Lab"]
    assert funding_cutoff(date(2026, 6, 1)) == date(2024, 6, 1)


def test_injectable_as_of_can_drop_all_funding(tmp_path):
    payload = _pilot()
    path = _write_payload(tmp_path / "pilot.json", payload)
    kept = section_for_slug(GLP1, as_of=date(2027, 1, 2), path=path)
    dropped = section_for_slug(GLP1, as_of=date(2029, 1, 2), path=path)
    assert kept is not None and len(kept["funding"]) == 3
    assert dropped is not None
    assert dropped["funding"] == []
    assert dropped["companies"]
    assert dropped["intro"] == "A selection of public companies working on this problem."


def test_tickers_are_plain_text_and_source_links_are_external(db_path):
    html = _html(_seeded(db_path).test_client(), ELDER)
    block = html.split('id="whos-investing"', 1)[1].split('id="bottleneck"', 1)[0]
    assert "HKEX:" in block
    assert "9880" in block
    assert "TSE:" in block
    assert "7779" in block
    assert 'class="wi-ticker"' in block
    assert "<a " not in "".join(
        part.split("</span>", 1)[0] for part in block.split('class="wi-ticker"')[1:]
    )
    assert 'target="_blank"' in block
    assert 'rel="noopener noreferrer"' in block
    assert "opens in a new tab" in block
    assert "Stock exchange and ticker:" in block
    assert "listing" not in block.lower()
    assert "sec.gov/files/company_tickers_exchange.json" not in block


def _page_fingerprint(html):
    related = re.findall(r'<h4><a href="/problems/[^"]+">([^<]+)</a></h4>', html)
    og = re.search(r'property="og:image" content="([^"]+)"', html)
    canonical = re.search(r'rel="canonical" href="([^"]+)"', html)
    updated = re.findall(r"Updated [^<]+", html)
    return {
        "python": sys.version.split()[0],
        "sqlite": sqlite3.sqlite_version,
        "og": og.group(1) if og else "",
        "canonical": canonical.group(1) if canonical else "",
        "updated": updated[:3],
        "related": related[:3],
        "style": 'href="/static/style.css">' in html,
        "extra_css": "whos-investing.css" in html,
    }


def test_other_problem_pages_keep_baseline_html(db_path):
    client = _seeded(db_path).test_client()
    for slug, digest in OTHER_PAGES.items():
        html = _normalized(_html(client, slug))
        actual = hashlib.sha256(html.encode("utf-8")).hexdigest()
        assert actual == digest, (
            f"{slug} hash {actual} != {digest}; {_page_fingerprint(html)}"
        )
        assert 'id="whos-investing"' not in html
        assert "whos-investing.css" not in html


def test_disclaimer_precedes_lists_and_empty_headings_are_absent(db_path):
    html = _html(_seeded(db_path).test_client(), GLP1)
    block = html.split('id="whos-investing"', 1)[1].split("</section>", 1)[0]
    assert block.index("Facts only, not investment advice.") < block.index("Public companies")
    assert "<h3" in block
    assert ">Public companies</h3>" in block
    assert ">Recent funding rounds and grants</h3>" in block
    assert "Committed capital" in block
    assert "Up to" in block
    assert "$100 million" in block
    assert "$287 million" in block
