"""Where AI can help: problem-page sections, index, nav, and header spacing."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from html import unescape

from app import create_app
from app.ai_help import DISPLAY_CUTS, load_section
from app.config import TestConfig
from conftest import query

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "ai_help"
CSS = (ROOT / "app" / "static" / "style.css").read_text(encoding="utf-8")

LIVE_SLUGS = (
    "eliminating-cervical-cancer-through-hpv-vaccination-and-screening",
    "demonstrating-net-energy-fusion-power-for-clean-firm-electricity",
    "cutting-fresh-food-waste-in-grocery-supply-chains-with-ai-forecasting",
    "cutting-road-traffic-deaths-in-low-and-middle-income-countries-with-ai-road-safety-audits",
)
DEMENTIA_SLUG = "screening-for-dementia-early-and-cheaply"
OTHER_SLUG = "antimicrobial-resistance"
BASELINE_CSP = (
    "default-src 'self'; img-src 'self' data: https:; "
    "frame-src https://www.youtube-nocookie.com https://*.substack.com; "
    "style-src 'self' 'unsafe-inline'; script-src 'self'; font-src 'self'; "
    "object-src 'none'; form-action 'self'; frame-ancestors 'none'; base-uri 'self'"
)


def _seeded(db_path, **overrides):
    values = {"SEED_SAMPLE_DATA": True}
    values.update(overrides)
    return create_app(TestConfig, DATABASE=str(db_path), **values)


def test_display_cuts_are_whole_research_sentences():
    for slug, cuts in DISPLAY_CUTS.items():
        raw = json.loads((DATA / f"{slug}.json").read_text(encoding="utf-8"))
        working = raw["already_working"]
        assert len(cuts["results"]) == len(working)
        for item, sentences in zip(working, cuts["results"]):
            assert 1 <= len(sentences) <= 2
            for sentence in sentences:
                assert sentence in item["result"]
        for sentence in cuts["limits"]:
            assert sentence in raw["where_ai_wont_help"]["text"]
        section = load_section(slug)
        assert section is not None
        for item in section["already_working"]:
            assert item["evidence_label"] != "Early idea"
        if slug.endswith("ai-road-safety-audits"):
            assert section["early_ideas"] == []
            assert any("AiRAP" in task["title"] for task in section["builder_tasks"])


def test_research_files_match_the_revised_hashes():
    expected = {
        "cutting-fresh-food-waste-in-grocery-supply-chains-with-ai-forecasting.json":
            "dab3c6fdb8f0edcf3a6e26ab87d29243d7ef98ee7478da476afbf297b2afc75d",
        "cutting-road-traffic-deaths-in-low-and-middle-income-countries-with-ai-road-safety-audits.json":
            "cdc389db6a6b1a00b5c5fa9670bf694b996acbff5ba66eab5266d11513b71066",
        "demonstrating-net-energy-fusion-power-for-clean-firm-electricity.json":
            "bdce7be1e5d3b5befcd461158e066c6d34e97de94fdf6b790ea5b2b7743720a9",
        "eliminating-cervical-cancer-through-hpv-vaccination-and-screening.json":
            "4cba03d11a8f15ffec052de58ef3c5d03b5043ff560ebba54c88b391a2ce360e",
        "screening-for-dementia-early-and-cheaply.json":
            "55d05f7565f207773d9cdbb5d59daaf0ae838729edcd37b525f0ab0e1f6a5c16",
        "ledger.yml":
            "c4ee4e56d9a40c828a07eb7ed558b2284e2243c232daa1214b585688ecb1d017",
    }
    for name, digest in expected.items():
        data = (DATA / name).read_bytes()
        assert hashlib.sha256(data).hexdigest() == digest, name


def test_ledger_is_kept_with_the_data():
    ledger = (DATA / "ledger.yml").read_text(encoding="utf-8")
    assert "ledger: hpl-ai-sections-samples" in ledger
    assert "cerv-ave-africa" in ledger
    assert DEMENTIA_SLUG in ledger


def test_section_renders_on_the_four_existing_pages(db_path):
    client = _seeded(db_path).test_client()
    for slug in LIVE_SLUGS:
        html = client.get(f"/problems/{slug}").get_data(as_text=True)
        text = unescape(html)
        assert 'id="ai-help"' in html, slug
        assert "Where AI can help" in html, slug
        assert "Already working" in html, slug
        assert "Open for builders" in html, slug
        assert "Where AI won't help" in html, slug
        assert "Human Progress Lab analysis, sourced below." in html, slug
        section = load_section(slug)
        for item in section["already_working"]:
            assert item["title"] in text
            assert item["result"] in text
            for source in item["sources"]:
                assert source["doi_or_url"] in html or source["url"] in html
        for task in section["builder_tasks"]:
            assert task["title"] in text
            assert f'id="ai-task-{task["id"]}"' in html
        bottleneck_at = html.index("Top bottlenecks")
        ai_at = html.index("Where AI can help")
        questions_at = html.index("Open questions on this problem")
        assert bottleneck_at < ai_at < questions_at


def test_road_safety_airap_pilot_is_a_builder_task(db_path):
    client = _seeded(db_path).test_client()
    html = client.get(
        "/problems/cutting-road-traffic-deaths-in-low-and-middle-income-countries-with-ai-road-safety-audits"
    ).get_data(as_text=True)
    working = html.split('id="ai-working"', 1)[1].split('id="ai-builders"', 1)[0]
    builders = html.split('id="ai-builders"', 1)[1].split('id="ai-limits"', 1)[0]
    assert "Early idea" not in working
    assert "AiRAP" not in working
    assert "AiRAP" in builders
    assert 'id="ai-task-road-data-capture"' in builders
    assert "3 tasks" in builders


def test_other_pages_show_no_section_and_no_empty_state(db_path):
    client = _seeded(db_path).test_client()
    html = client.get(f"/problems/{OTHER_SLUG}").get_data(as_text=True)
    assert "Where AI can help" not in html
    assert 'id="ai-help"' not in html
    assert "No sourced AI use is listed" not in html
    assert "nothing proven yet" not in html.lower()
    slugs = [row["slug"] for row in query(db_path, "SELECT slug FROM problems")]
    for slug in slugs:
        if slug in LIVE_SLUGS:
            continue
        page = client.get(f"/problems/{slug}").get_data(as_text=True)
        assert 'id="ai-help"' not in page, slug
        assert "Where AI can help" not in page, slug


def test_dementia_section_is_stored_by_slug_and_hidden_until_the_page_exists(db_path):
    assert (DATA / f"{DEMENTIA_SLUG}.json").is_file()
    section = load_section(DEMENTIA_SLUG)
    assert section is not None
    assert section["builder_tasks"]
    client = _seeded(db_path).test_client()
    missing = client.get(f"/problems/{DEMENTIA_SLUG}")
    assert missing.status_code == 404
    index = client.get("/ai-opportunities").get_data(as_text=True)
    assert DEMENTIA_SLUG not in index
    assert f"/problems/{DEMENTIA_SLUG}" not in index
    index_text = unescape(index)
    for task in section["builder_tasks"]:
        assert task["title"] not in index_text


def test_index_lists_only_real_tasks_with_working_links(db_path):
    client = _seeded(db_path).test_client()
    html = client.get("/ai-opportunities").get_data(as_text=True)
    text = unescape(html)
    assert "<h1>AI opportunities</h1>" in html
    expected = []
    for slug in LIVE_SLUGS:
        section = load_section(slug)
        for task in section["builder_tasks"]:
            expected.append((slug, task))
            assert task["title"] in text
            task_href = f"/problems/{slug}?ai_task={task['id']}#ai-task-{task['id']}"
            problem_href = f"/problems/{slug}#ai-builders"
            assert task_href in html
            assert problem_href in html
            task_page = client.get(f"/problems/{slug}")
            assert task_page.status_code == 200
            assert f'id="ai-task-{task["id"]}"' in task_page.get_data(as_text=True)
    assert html.count("Take this task →") == len(expected)
    assert DEMENTIA_SLUG not in html
    assert "Example content" not in html
    health = client.get("/ai-opportunities?domain=Health").get_data(as_text=True)
    assert "cervical-clinic-phones" in health or "Test whether AI reading of cervix photos" in health
    assert "fusion-disruption-models" not in health
    empty = client.get("/ai-opportunities?domain=Education").get_data(as_text=True)
    assert "No tasks match these filters." in empty
    assert "Clear filters" in empty


def test_nav_item_is_present(db_path):
    client = _seeded(db_path).test_client()
    html = client.get("/").get_data(as_text=True)
    header = html.split("<header", 1)[1].split("</header>", 1)[0]
    footer = html.split("<footer", 1)[1]
    assert header.index("Open questions") < header.index("AI opportunities") < header.index(">About</a>")
    assert 'href="/ai-opportunities"' in header
    assert "AI opportunities" in footer
    mobile = html.split('aria-label="Mobile"', 1)[1].split("</nav>", 1)[0]
    assert "AI opportunities" in mobile


def test_no_example_content_anywhere(db_path):
    client = _seeded(db_path).test_client()
    paths = ["/", "/ai-opportunities", "/open-questions", "/about"]
    paths += [f"/problems/{slug}" for slug in LIVE_SLUGS]
    paths.append(f"/problems/{OTHER_SLUG}")
    for path in paths:
        html = client.get(path).get_data(as_text=True)
        assert "Example content" not in html, path
        assert "EXAMPLE CONTENT" not in html, path


def test_header_kicker_spacing_rule_exists():
    assert ".page-head .kicker { margin-bottom: 12px; line-height: 1.3; }" in CSS


def test_take_this_task_does_not_require_an_account(db_path):
    client = _seeded(db_path).test_client()
    slug = LIVE_SLUGS[0]
    task_id = load_section(slug)["builder_tasks"][0]["id"]
    page = client.get(f"/problems/{slug}")
    assert page.status_code == 200
    html = page.get_data(as_text=True)
    assert f'id="ai-task-{task_id}"' in html
    assert "Take this task" in html
    note = client.get(f"/problems/{slug}?ai_task={task_id}#new-thread")
    assert note.status_code == 200
    note_html = note.get_data(as_text=True)
    assert "Create an account so your note is credited to you." in note_html


def test_csp_unchanged_on_ai_pages(db_path):
    client = _seeded(db_path).test_client()
    home = client.get("/").headers["Content-Security-Policy"]
    assert home == BASELINE_CSP
    assert client.get("/ai-opportunities").headers["Content-Security-Policy"] == BASELINE_CSP
    for slug in LIVE_SLUGS:
        assert client.get(f"/problems/{slug}").headers["Content-Security-Policy"] == BASELINE_CSP


def test_init_db_stays_idempotent_with_ai_help_files(db_path):
    app = _seeded(db_path)
    with app.app_context():
        from app.db import init_db

        first = init_db()
        second = init_db()
    assert first is not None
    assert second is not None
    client = app.test_client()
    assert client.get("/ai-opportunities").status_code == 200
