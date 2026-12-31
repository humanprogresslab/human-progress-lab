"""Where AI can help: problem-page sections, index, nav, and header spacing."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from html import unescape

from app import create_app
from app.ai_help import AI_EXPANDED_EARLIER, DISPLAY_CUTS, INDEX_COPY, load_section
from app.config import TestConfig
from conftest import query

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "ai_help"
CSS = (ROOT / "app" / "static" / "style.css").read_text(encoding="utf-8")

SHORT_TITLE_SLUGS = (
    "eliminating-cervical-cancer-through-hpv-vaccination-and-screening",
    "demonstrating-net-energy-fusion-power-for-clean-firm-electricity",
    "cutting-fresh-food-waste-in-grocery-supply-chains-with-ai-forecasting",
    "cutting-road-traffic-deaths-in-low-and-middle-income-countries-with-ai-road-safety-audits",
)
DEMENTIA_SLUG = "screening-for-dementia-early-and-cheaply"
LIVE_SLUGS = SHORT_TITLE_SLUGS + (DEMENTIA_SLUG,)
INDEX_PLASMA = "plasma (the superheated gas inside fusion machines)"
OTHER_SLUG = "antimicrobial-resistance"
BASELINE_CSP = (
    "default-src 'self'; img-src 'self' data: https:; "
    "frame-src https://www.youtube-nocookie.com https://*.substack.com; "
    "style-src 'self' 'unsafe-inline'; script-src 'self'; font-src 'self'; "
    "object-src 'none'; form-action 'self' https://humanprogresslab.substack.com; frame-ancestors 'none'; base-uri 'self'"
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
            "50e80b37a5b9cff7c08090bc64cbfe5e9aa6ad73541538a0fe506eebe07eb8bd",
        "cutting-road-traffic-deaths-in-low-and-middle-income-countries-with-ai-road-safety-audits.json":
            "00c3033273377f52023e9de7a7c32213c284de41899d8dd238596b80cce86f8d",
        "demonstrating-net-energy-fusion-power-for-clean-firm-electricity.json":
            "fe23ced58e2adb95e33fb2446671bc6b4935d4401f784acf680d39caed38df71",
        "eliminating-cervical-cancer-through-hpv-vaccination-and-screening.json":
            "37fc06eed5c77648780e9889608cdc770b41d19855c53857f885fafebd3b0f5d",
        "screening-for-dementia-early-and-cheaply.json":
            "1d0d745050dced50cb4c1ee84f5af3d7c5d0b81cf8bb89215f761c59adfb9b79",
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


def test_section_renders_on_the_live_pages(db_path):
    client = _seeded(db_path).test_client()
    for slug in LIVE_SLUGS:
        html = client.get(f"/problems/{slug}").get_data(as_text=True)
        text = unescape(html)
        assert 'id="ai-help"' in html, slug
        assert "Where AI can help" in html, slug
        assert "Where AI is used or tested" in html, slug
        assert "Open for builders" in html, slug
        assert "Where AI won't help" in html, slug
        assert "Our summary of the sources listed below." in html, slug
        if slug in AI_EXPANDED_EARLIER:
            assert "What AI already does on this problem, what builders can take on, and where AI won't help." in html, slug
            assert "What artificial intelligence (AI) already does" not in html, slug
        else:
            assert "What artificial intelligence (AI) already does on this problem, what builders can take on, and where AI won't help." in html, slug
        assert "Already working" not in html, slug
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


def test_dementia_section_renders_now_that_the_page_exists(db_path):
    assert (DATA / f"{DEMENTIA_SLUG}.json").is_file()
    section = load_section(DEMENTIA_SLUG)
    assert section is not None
    assert section["builder_tasks"]
    client = _seeded(db_path).test_client()
    page = client.get(f"/problems/{DEMENTIA_SLUG}")
    assert page.status_code == 200
    html = page.get_data(as_text=True)
    text = unescape(html)
    assert 'id="ai-help"' in html
    assert "Where AI can help" in html
    assert "EEG recordings from people with dementia and healthy subjects (OpenNeuro)" in text
    assert "A retrospective study of past data from three hospitals tested the model." in text
    assert "It scored 0.927, 0.805 and 0.920 at telling healthy people from people with dementia at the first, second and third hospitals" in text
    assert "weighted both groups equally" not in text
    index = client.get("/ai-opportunities").get_data(as_text=True)
    assert f"/problems/{DEMENTIA_SLUG}" in index
    index_text = unescape(index)
    for task in section["builder_tasks"]:
        task = {**task, **INDEX_COPY.get(task["id"], {})}
        assert task["title"] in index_text


def test_index_lists_only_real_tasks_with_working_links(db_path):
    client = _seeded(db_path).test_client()
    html = client.get("/ai-opportunities").get_data(as_text=True)
    text = unescape(html)
    assert "<h1>AI opportunities</h1>" in html
    expected = []
    for slug in LIVE_SLUGS:
        section = load_section(slug)
        for task in section["builder_tasks"]:
            task = {**task, **INDEX_COPY.get(task["id"], {})}
            expected.append((slug, task))
            glossed_title = task["title"].replace("plasma", INDEX_PLASMA, 1)
            glossed_short = task["short_title"].replace("plasma", INDEX_PLASMA, 1)
            assert task["title"] in text or glossed_title in text
            assert task["short_title"] in text or glossed_short in text
            task_href = f"/problems/{slug}?ai_task={task['id']}#ai-task-{task['id']}"
            problem_href = f"/problems/{slug}#ai-builders"
            assert task_href in html
            assert problem_href in html
            task_page = client.get(f"/problems/{slug}")
            assert task_page.status_code == 200
            assert f'id="ai-task-{task["id"]}"' in task_page.get_data(as_text=True)
    assert html.count("Take this task →") == len(expected)
    assert DEMENTIA_SLUG in html
    assert "Example content" not in html
    assert INDEX_PLASMA in text
    assert text.count(INDEX_PLASMA) == 1
    fusion = client.get(
        "/problems/demonstrating-net-energy-fusion-power-for-clean-firm-electricity"
    ).get_data(as_text=True)
    assert INDEX_PLASMA not in unescape(fusion)
    assert "Predict plasma failures from sensor data" in unescape(fusion)
    health = client.get("/ai-opportunities?domain=Health").get_data(as_text=True)
    assert "cervical-clinic-phones" in health or "Test whether AI reading of cervix photos" in health
    assert "fusion-disruption-models" not in health
    empty = client.get("/ai-opportunities?domain=Education").get_data(as_text=True)
    assert "No tasks match these filters." in empty
    assert "Clear filters" in empty
    index = client.get("/ai-opportunities").get_data(as_text=True)
    assert "domain=Education" not in index
    assert ">Clear filters<" not in index
    assert "Open AI tasks for builders" in index
    assert "Real problems where AI could help, each with a public dataset to start from. Each task opens on its problem page. You only need an account to share results." in index
    assert "Pick a task that fits your skills. Open it to read the problem and its dataset. Share what you find as a short note with sources. Reviewed notes are credited to you." in index
    assert 'content="Open AI tasks with public datasets, drawn from real human problems on Human Progress Lab."' in index
    assert "Skills these tasks need" in index
    assert "Machine learning: models that learn patterns from data." in index
    assert "Data analysis: cleaning, joining and testing data." in index
    assert "Computer vision: AI that reads images or video." in index
    assert "Language models: AI that reads and writes text." in index
    filtered = client.get("/ai-opportunities?skill=Computer%20vision").get_data(as_text=True)
    assert "Clear filters" in filtered
    mobile = client.get("/ai-opportunities?dataset=linked").get_data(as_text=True)
    assert "Dataset linked" in mobile.split('class="ai-filters-mobile"', 1)[1].split("</summary>", 1)[0]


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
    assert 'class="sr-only">artificial intelligence (AI)' not in html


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
    assert f'href="/problems/{slug}?ai_task={task_id}#new-thread"' in html
    assert "More health tasks →" in html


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


def test_short_titles_follow_problem_order_and_keep_research_sentences():
    titles = json.loads((DATA / "short_titles.json").read_text(encoding="utf-8"))
    mapped = 0
    for slug in SHORT_TITLE_SLUGS:
        section = load_section(slug)
        raw = json.loads((DATA / f"{slug}.json").read_text(encoding="utf-8"))
        uses = [item for item in raw["already_working"] if item.get("evidence_label") != "Early idea"]
        assert titles[slug]["uses"] == [item["short_title"] for item in section["already_working"]]
        assert titles[slug]["tasks"] == [task["short_title"] for task in section["builder_tasks"]]
        assert len(titles[slug]["uses"]) == len(uses)
        assert len(titles[slug]["tasks"]) == len(raw["open_for_builders"]["tasks"])
        for item, source in zip(section["already_working"], uses):
            assert item["title"] == source["what"]
            assert len(item["short_title"]) <= 90
            mapped += 1
        for task, source in zip(section["builder_tasks"], raw["open_for_builders"]["tasks"]):
            assert task["title"] == source
            assert len(task["short_title"]) <= 90
            assert task["prefill_title"] == f"Task: {task['short_title']}"
            assert len(task["prefill_title"]) <= 200
            mapped += 1
    assert mapped == 18
    dementia = load_section(DEMENTIA_SLUG)
    assert titles[DEMENTIA_SLUG]["tasks"] == [
        task["short_title"] for task in dementia["builder_tasks"]
    ]
    assert len(dementia["builder_tasks"]) == 2
    for task in dementia["builder_tasks"]:
        assert len(task["short_title"]) <= 90
    cervical_tasks = titles[
        "eliminating-cervical-cancer-through-hpv-vaccination-and-screening"
    ]["tasks"]
    assert cervical_tasks[1] == (
        "Build tools that help health workers explain positive results and track follow-up care."
    )
    for name in (
        "cutting-fresh-food-waste-in-grocery-supply-chains-with-ai-forecasting.json",
        "cutting-road-traffic-deaths-in-low-and-middle-income-countries-with-ai-road-safety-audits.json",
        "demonstrating-net-energy-fusion-power-for-clean-firm-electricity.json",
        "eliminating-cervical-cancer-through-hpv-vaccination-and-screening.json",
        "screening-for-dementia-early-and-cheaply.json",
        "ledger.yml",
    ):
        assert (DATA / name).is_file()


def test_every_task_prefill_is_short_enough_and_submits(db_path):
    from conftest import ensure_signed_in

    client = _seeded(db_path).test_client()
    ensure_signed_in(client, handle="builder")
    seen = []
    for slug in LIVE_SLUGS:
        problem_id = query(db_path, "SELECT id FROM problems WHERE slug = ?", (slug,))[0]["id"]
        for task in load_section(slug)["builder_tasks"]:
            html = unescape(
                client.get(f"/problems/{slug}?ai_task={task['id']}#new-thread").get_data(as_text=True)
            )
            prefill = task["prefill_title"]
            assert f'value="{prefill}"' in html
            assert len(prefill) <= 200
            seen.append((task["id"], len(prefill)))
            posted = client.post(
                f"/problems/{problem_id}/threads",
                data={
                    "thread_type": "progress_update",
                    "title": prefill,
                    "body": "Looked at the linked dataset and noted what a first check still needs.",
                    "source_url": "https://example.com/ai-task-note",
                },
            )
            assert posted.status_code == 302, task["id"]
            saved = query(
                db_path,
                "SELECT title FROM threads WHERE title = ? ORDER BY id DESC LIMIT 1",
                (prefill,),
            )
            assert saved and saved[0]["title"] == prefill
    assert len(seen) == 11


def test_index_dementia_task_stands_alone(db_path):
    client = _seeded(db_path).test_client()
    index = unescape(client.get("/ai-opportunities").get_data(as_text=True))
    assert "Test AI dementia screening in more countries and groups." in index
    assert "these studies covered" not in index
    page = unescape(client.get(f"/problems/{DEMENTIA_SLUG}").get_data(as_text=True))
    assert "Test AI dementia screening in more countries and groups than these studies covered." in page
