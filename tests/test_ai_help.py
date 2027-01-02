"""Where AI can help: problem-page sections, index, nav, and header spacing."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from html import unescape

import pytest

from app import create_app
from app.ai_help import (
    AI_EXPANDED_EARLIER,
    DISPLAY_CUTS,
    INDEX_COPY,
    UNKNOWN_LICENSE_LABEL,
    dataset_access_note,
    dataset_license_label,
    load_section,
    summary_sources_for_section,
)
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
WASTING_SLUG = "reaching-children-with-severe-wasting-with-therapeutic-food"
LIVE_SLUGS = SHORT_TITLE_SLUGS + (DEMENTIA_SLUG,)
TB_SLUG = "finding-undiagnosed-tuberculosis-with-ai-reading-of-chest-x-rays"
COLD_SLUG = "preventing-post-harvest-losses-with-affordable-cold-storage-for-smallholder-farm"
SECTION_SLUGS = tuple(sorted(
    path.stem for path in DATA.glob("*.json") if path.name != "short_titles.json"
))
SECTION_FIXTURES = ROOT / "tests" / "fixtures" / "ai_help_sections"
INDEX_PLASMA = "plasma (the superheated gas inside fusion machines)"
OTHER_SLUG = "restoring-mobility-for-people-with-paralysis-using-wearable-robotic-exoskeletons"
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
            "005b6f7340d9452d7c3b5f6b57ae600af8d7b7f3afe2db421ec8c3399bcc8334",
        "cutting-road-traffic-deaths-in-low-and-middle-income-countries-with-ai-road-safety-audits.json":
            "00c3033273377f52023e9de7a7c32213c284de41899d8dd238596b80cce86f8d",
        "demonstrating-net-energy-fusion-power-for-clean-firm-electricity.json":
            "fe23ced58e2adb95e33fb2446671bc6b4935d4401f784acf680d39caed38df71",
        "eliminating-cervical-cancer-through-hpv-vaccination-and-screening.json":
            "261695b9ad7e60e3fcbe761b8f547bca5cac0c4b2fc3590d2a8aedca2fedd115",
        "screening-for-dementia-early-and-cheaply.json":
            "a54416ea42a6db20eaef47eb333903ca587b723150165518d64709c1d7dc6367",
        "reaching-children-with-severe-wasting-with-therapeutic-food.json":
            "559a72619bda821cefbae47260e7c629f0459d36f39f065f82f86269042ec36f",
        "treating-obesity-and-widening-access-to-glp-1-medicines.json":
            "4a4c42ff176f7151733122f88dc46b042433536cc89121ae7a6bd33dd67292ed",
        "making-personalized-mrna-cancer-vaccines-available-to-more-patients-worldwide.json":
            "a4d05de955bd54a6406c643446beccc5cd3e7290e964184343c3a1fc9fe56028",
        "ledger.yml":
            "a904f03113779fd5ceba635f7098f8b14606fb1fc17726af3460d8e90456f058",
        "antimicrobial-resistance.json":
            "dab7a158b897230929be3ea9d036a88e91dae7b1fca84bb7994d7ff81167f289",
        "breeding-climate-and-stress-tolerant-staple-crops-with-genome-editing.json":
            "63a47436bbd00b5b13020502b96645608cc7fa210471d8db8775bdce302d4e5c",
        "carbon-dioxide-removal-at-scale.json":
            "879dd640fe54af63780adaa8c9cd68363e826f693114ac6abde6adecea6a3a20",
        "detecting-sepsis-early-enough-to-treat-it-in-hospitals.json":
            "207673fc18c353cfe3fd3aa92462501572e6ec347afad53eceb5aa3dc8fe927c",
        "diagnosing-crop-pests-and-diseases-for-smallholder-farmers-with-smartphone-ai.json":
            "a6fa81c0271cae41c2c323441deab3a9f4a7a29bbc26586dc66094f43904cc55",
        "discovering-new-medicines-faster-with-ai-driven-drug-design.json":
            "6b74a1b046180618f159b6f165c1eaffe4acd7d5ad338ffd3326faffc185d627",
        "finding-many-cancers-early-with-a-single-blood-test.json":
            "648840264a61079ec85ab48169b5bf3914945f46e7b6b11d13f906c1b67d82c2",
        "finding-undiagnosed-tuberculosis-with-ai-reading-of-chest-x-rays.json":
            "554a2aa6da50414a629864db834065ce2759765ee575d39b1cfbec0620c3bd97",
        "foundational-learning-in-low-income-countries.json":
            "ba19cb6911624f97247cd775817616abb427a7dd505164f2080d9cf15afdb65c",
        "giving-rural-pregnant-women-access-to-ultrasound-with-ai-assisted-portable-devic.json":
            "ae504dc8c4c78e08846cea6c4d1fb7e0bc88e2344d1daecd038b61117e2ff028",
        "helping-smallholder-farmers-use-the-right-fertilizer-with-fast-low-cost-soil-tes.json":
            "a86e506a1ffa54883bfe30e7eb73c29e9500c55c58fd150ab7e86c58eb85d1cf",
        "long-duration-energy-storage.json":
            "dcb9bb9117095c1a765eb56f9e4d30d1cc1eef5c048b23fec7af8fd54af40e8d",
        "making-animal-free-dairy-proteins-at-scale-through-precision-fermentation.json":
            "e852c4a2ae3da0ac791f80c08004c7ad43302960d24280af49008af021f490a7",
        "making-clean-firm-power-widely-available-with-enhanced-geothermal-systems.json":
            "db8936989a875fb3306ea7a9c0776ccf726fe5c9ab050d245292990aaad61d5f",
        "pandemic-early-detection-and-rapid-response.json":
            "a7de42db4456c249cac091e636ea16dea3758e657230c5cc274be4158f5158c7",
        "preventing-post-harvest-losses-with-affordable-cold-storage-for-smallholder-farm.json":
            "708615520378426daefb47de2fed5c4819776588053925d09bff590eab089cdc",
        "raising-solar-panel-efficiency-with-perovskite-silicon-tandem-cells.json":
            "044bdcd4356453586072a505ca20dd78c329a5f327586439631e45b5e46f2c36",
        "reducing-dependence-on-lithium-with-sodium-ion-batteries.json":
            "5cfbc72f4bc1e2fb025c5b6de04a5e88d1880d6f60012b4d3eb10b6fec983347",
        "safe-drinking-water-and-sanitation-access.json":
            "f3bce60083c874601963b6798289e3618adac3ea7b1140ffc62412318b2b5fdc",
        "screening-people-with-diabetes-for-eye-disease-in-primary-care-with-autonomous-a.json":
            "4d7fdf51cb4c60a35583091cf8a57f7fa5ead76eac0c63bbdb8a9bdad8b7936d",
        "automating-harvest-of-delicate-fruits-and-vegetables-amid-farm-labor-shortages.json":
            "44ffb1b8e3818bba02f17cf3815dd19312ae02921031a9ec52d418b6ec8a2b7e",
        "building-advanced-nuclear-reactors-that-are-cheaper-and-safer-to-deploy.json":
            "e1f2641245aa700b1c5ae1995cd96ff61bc6195e8229fc9cfce9f5e1f50366dd",
        "cutting-methane-emissions-from-cattle-with-feed-additives.json":
            "8b20f13e8c5b21d15308819565e7e61bcfca880bcea33e801100b1a69768e945",
        "destroying-pfas-forever-chemicals-in-water-and-waste.json":
            "0b41ae154d1eb490ebcd4283335b577e0002edf4ca2f835e0540e9917625663a",
        "detecting-methane-super-emitters-from-space-so-leaks-can-be-fixed.json":
            "28c9e9842f34d079fb93559ceb55e122715e43feb5f7e47955d9ba9e7700b787",
        "detecting-wildfires-early-enough-to-stop-them-from-spreading.json":
            "5c3d7c73a54ba1843d2064920e89dbdd30e0cd75a844c5bd47a80acbaee8c00a",
        "discovering-useful-new-materials-faster-with-ai-and-autonomous-labs.json":
            "8a469c9be5d0a6a13b6ac50d2420e1c8771de181de1d5b74d24bfe0d6e402f4c",
        "finding-and-fixing-hidden-leaks-in-urban-water-networks.json":
            "eb2e6be8a7d74587e8fd7a2cb978e5c63405b16e71b9444401e736deea25be21",
        "giving-communities-earlier-warnings-of-floods-and-extreme-weather-with-ai-foreca.json":
            "6d7905d690bf4581dcb38dc18e431ff5015ad77ba1021e34b4060670118bfcad",
        "giving-rain-fed-smallholder-farmers-affordable-irrigation.json":
            "9bfdb0f1fddaf8e89f6ce2c4f327db0606d83c0df230842324db709acdb3723c",
        "making-steel-without-coal-using-green-hydrogen.json":
            "ed93aa8e1068270801156f23ade00b996bb3d83bead4789cf20ad8ffe8ee1bb1",
        "producing-low-carbon-cement-and-concrete-at-commercial-scale.json":
            "80b356245b65e5c838a8aba050ce5d5564640c354779f0df22eeac968f70aafd",
        "producing-low-emissions-hydrogen-cheaply-enough-to-decarbonize-industry.json":
            "71b1a477bcd7d81abfa167071594ff462b8872397f5205d908a475bff27bbd21",
        "producing-nitrogen-fertilizer-with-low-carbon-ammonia.json":
            "5b330c1a3848472e704ed3f0c3e6b52a1fb16c37758717f74568265c3e516bea",
        "recovering-critical-battery-minerals-through-large-scale-battery-recycling.json":
            "953a7d1bb3396bde9ac0e1d35d02ab4df30108c8556955ca33af0b7a3b26b530",
        "recycling-hard-to-recycle-pet-plastics-with-engineered-enzymes.json":
            "10036e96ad703bebfc744e4d0eed3d58f35e05d3485044012adb9ee8385f209a",
        "recycling-treated-wastewater-into-safe-drinking-water.json":
            "bc9ac28707b30b27a455ef03b71f9895406f30ca68e89822e4b2c138b1c37123",
        "removing-arsenic-from-drinking-water-with-low-cost-rural-treatment.json":
            "7b3f9018ad6521bf6eb3059fed3184d08e4fc2e24c7c99dbfe756faf21d2a39e",
        "removing-weeds-without-herbicides-or-hand-labor-using-ai-laser-weeding-robots.json":
            "37185f16e1d6b0aa060e645b7796cc486716772d7a2774efd27d0a0a217ab352",
        "warning-vulnerable-people-about-dangerous-heat-before-it-strikes.json":
            "af0a1acc9a52969bd9e9052c1317dd86e336650acb71cd75145e65ed3c72932b",
    }
    for name, digest in expected.items():
        data = (DATA / name).read_bytes()
        assert hashlib.sha256(data).hexdigest() == digest, name


def test_ledger_is_kept_with_the_data():
    ledger = (DATA / "ledger.yml").read_text(encoding="utf-8")
    assert "ledger: hpl-ai-sections-samples" in ledger
    assert "cerv-ave-africa" in ledger
    assert DEMENTIA_SLUG in ledger
    assert WASTING_SLUG in ledger
    assert "B3-001" in ledger
    assert "B1-001" in ledger
    assert "B2-001" in ledger
    assert "B1-067" in ledger
    assert "B2-062" in ledger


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
        if slug in SECTION_SLUGS:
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
    assert "frontotemporal dementia" in text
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
    for slug in SECTION_SLUGS:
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
    education = client.get("/ai-opportunities?domain=Education").get_data(as_text=True)
    assert "foundational-learning-in-low-income-countries" in education
    assert "No tasks match these filters." not in education
    index = client.get("/ai-opportunities").get_data(as_text=True)
    assert "domain=Education" in index
    assert ">Clear filters<" not in index
    assert "Open AI tasks for builders" in index
    assert "Real problems where AI could help, each with a public dataset to start from. Each task opens on its problem page. You only need an account to share results." in index
    assert "Pick a task that fits your skills. Open it to read the problem and its dataset. Share what you find as a short note with sources. Reviewed notes are credited to you." in index
    assert 'content="Open AI tasks with public datasets, drawn from real human problems on Human Progress Lab."' in index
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
        "reaching-children-with-severe-wasting-with-therapeutic-food.json",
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


def _ai_help_section(html: str) -> str:
    start = html.index('<section class="ai-help')
    end = html.index("</section>", start) + len("</section>")
    return html[start:end]


def test_existing_ai_help_sections_keep_the_same_limits_text(db_path):
    client = _seeded(db_path).test_client()
    for slug in LIVE_SLUGS:
        html = client.get(f"/problems/{slug}").get_data(as_text=True)
        raw = json.loads((DATA / f"{slug}.json").read_text(encoding="utf-8"))
        section = load_section(slug)
        assert section["limits"] == DISPLAY_CUTS[slug]["limits"]
        assert " ".join(section["limits"]) == raw["where_ai_wont_help"]["text"]
        page = unescape(html)
        for sentence in section["limits"]:
            assert sentence in page


def test_wasting_page_shows_where_ai_wont_help_text(db_path):
    raw = json.loads((DATA / f"{WASTING_SLUG}.json").read_text(encoding="utf-8"))
    text = raw["where_ai_wont_help"]["text"]
    section = load_section(WASTING_SLUG)
    assert section is not None
    assert section["limits"]
    assert " ".join(section["limits"]) == text
    client = _seeded(db_path).test_client()
    html = client.get(f"/problems/{WASTING_SLUG}").get_data(as_text=True)
    page = unescape(html)
    assert 'id="ai-help"' in html
    assert 'id="ai-limits"' in html
    limits = unescape(html.split('id="ai-limits"', 1)[1].split("</div>", 1)[0])
    assert "<li>" in limits
    for sentence in section["limits"]:
        assert sentence in page
        assert f"<li>{sentence}</li>" in limits
    assert "UNICEF says there is not enough funded demand for therapeutic food" in page
    assert "finding more children does not pay for their food" in page


def test_limits_fall_back_to_display_cuts_when_json_text_is_missing():
    from app.ai_help import limits_for_section

    slug = LIVE_SLUGS[0]
    raw = json.loads((DATA / f"{slug}.json").read_text(encoding="utf-8"))
    stripped = dict(raw)
    stripped["where_ai_wont_help"] = {"source_ids": raw["where_ai_wont_help"]["source_ids"]}
    assert limits_for_section(stripped, slug) == DISPLAY_CUTS[slug]["limits"]
    assert limits_for_section(raw, slug) == DISPLAY_CUTS[slug]["limits"]


@pytest.mark.parametrize("slug", SECTION_SLUGS)
def test_every_section_page_shows_where_ai_wont_help_text(db_path, slug):
    raw = json.loads((DATA / f"{slug}.json").read_text(encoding="utf-8"))
    text = raw["where_ai_wont_help"]["text"]
    section = load_section(slug)
    assert section is not None
    assert section["limits"]
    assert " ".join(section["limits"]) == text
    client = _seeded(db_path).test_client()
    html = client.get(f"/problems/{slug}").get_data(as_text=True)
    page = unescape(html)
    assert 'id="ai-limits"' in html
    limits = unescape(html.split('id="ai-limits"', 1)[1].split("</div>", 1)[0])
    for sentence in section["limits"]:
        assert sentence in page
        assert f"<li>{sentence}</li>" in limits


def test_empty_builder_datasets_render_without_an_empty_heading(db_path):
    section = load_section(TB_SLUG)
    assert section is not None
    assert section["datasets"] == []
    assert section["builder_tasks"]
    client = _seeded(db_path).test_client()
    html = client.get(f"/problems/{TB_SLUG}").get_data(as_text=True)
    builders = html.split('id="ai-builders"', 1)[1].split('id="ai-limits"', 1)[0]
    assert "Datasets" not in builders
    assert "No public dataset linked yet" not in builders
    assert 'class="ai-datasets"' not in builders
    index = client.get("/ai-opportunities").get_data(as_text=True)
    # The TB rows are the only index tasks with no datasets.
    tb_rows = [
        chunk for chunk in index.split('<li class="ai-index-row">')
        if TB_SLUG in chunk
    ]
    assert tb_rows
    for row in tb_rows:
        assert "Datasets" not in row
        assert "No public dataset linked yet" not in row
        assert 'class="ai-datasets"' not in row


def test_skill_needed_row_is_hidden_when_a_task_has_no_skills(db_path):
    tb = load_section(TB_SLUG)
    assert tb is not None
    assert tb["builder_tasks"]
    assert all(not task["skills"] for task in tb["builder_tasks"])
    client = _seeded(db_path).test_client()
    html = client.get(f"/problems/{TB_SLUG}").get_data(as_text=True)
    builders = html.split('id="ai-builders"', 1)[1].split('id="ai-limits"', 1)[0]
    assert "Skill needed" not in builders
    index = client.get("/ai-opportunities").get_data(as_text=True)
    tb_rows = [
        chunk for chunk in index.split('<li class="ai-index-row">')
        if TB_SLUG in chunk
    ]
    assert tb_rows
    for row in tb_rows:
        assert "Skill needed" not in row
    for slug in LIVE_SLUGS:
        section = load_section(slug)
        assert section is not None
        assert section["builder_tasks"]
        assert all(task["skills"] for task in section["builder_tasks"])
        page = client.get(f"/problems/{slug}").get_data(as_text=True)
        live_builders = page.split('id="ai-builders"', 1)[1].split('id="ai-limits"', 1)[0]
        assert live_builders.count("Skill needed") == len(section["builder_tasks"])
        for task in section["builder_tasks"]:
            assert ", ".join(task["skills"]) in unescape(live_builders)


def test_dataset_license_labels_cover_present_absent_long_and_unknown():
    assert dataset_license_label({"license": "CC BY 4.0"}) == "CC BY 4.0"
    assert dataset_license_label({}) == UNKNOWN_LICENSE_LABEL
    assert dataset_license_label({"license": None}) == UNKNOWN_LICENSE_LABEL
    assert dataset_license_label({"license": "   "}) == UNKNOWN_LICENSE_LABEL
    assert dataset_license_label({"license": "unknown"}) == UNKNOWN_LICENSE_LABEL
    assert dataset_license_label({"license": "License not confirmed"}) == UNKNOWN_LICENSE_LABEL
    long_license = (
        "Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International "
        "(CC BY-NC-SA 4.0)"
    )
    assert dataset_license_label({"license": long_license}) == long_license
    assert dataset_access_note({"access_notes": "Public spreadsheet download"}) == (
        "Public spreadsheet download"
    )
    assert dataset_access_note({"access_note": "Request access from WHO"}) == (
        "Request access from WHO"
    )
    assert dataset_access_note({}) == ""


def test_dataset_license_lines_render_on_problem_and_index_pages(db_path):
    client = _seeded(db_path).test_client()
    wasting = client.get(f"/problems/{WASTING_SLUG}").get_data(as_text=True)
    wasting_text = unescape(wasting)
    assert "CC BY" in wasting_text
    assert "Free public spreadsheet of monthly treatment records by province and district, January 2020 to October 2022." in wasting_text
    assert 'class="ai-dataset-meta"' in wasting
    cervical = unescape(
        client.get(
            "/problems/eliminating-cervical-cancer-through-hpv-vaccination-and-screening"
        ).get_data(as_text=True)
    )
    assert UNKNOWN_LICENSE_LABEL in cervical
    assert "license not confirmed" not in cervical
    long_license = ""
    long_slug = ""
    for slug in SECTION_SLUGS:
        raw = json.loads((DATA / f"{slug}.json").read_text(encoding="utf-8"))
        for dataset in (raw.get("open_for_builders") or {}).get("datasets") or []:
            license_text = dataset.get("license") or ""
            if len(license_text) > len(long_license):
                long_license = license_text
                long_slug = slug
    assert len(long_license) > 40
    page = unescape(client.get(f"/problems/{long_slug}").get_data(as_text=True))
    assert long_license in page
    index = unescape(client.get("/ai-opportunities").get_data(as_text=True))
    assert "CC BY" in index
    assert UNKNOWN_LICENSE_LABEL in index
    missing_note = client.get(f"/problems/{WASTING_SLUG}").get_data(as_text=True)
    assert "· </p>" not in missing_note


def test_already_working_summary_shows_only_when_the_list_is_empty(db_path):
    client = _seeded(db_path).test_client()
    wasting_raw = json.loads((DATA / f"{WASTING_SLUG}.json").read_text(encoding="utf-8"))
    wasting = load_section(WASTING_SLUG)
    assert wasting["already_working"]
    assert wasting["already_working_summary"] == wasting_raw["already_working_summary"]
    assert wasting["summary_sources"] == []
    wasting_html = client.get(f"/problems/{WASTING_SLUG}").get_data(as_text=True)
    assert wasting_raw["already_working_summary"] not in unescape(wasting_html)
    assert 'class="ai-summary-text"' not in wasting_html
    assert "5 sourced uses" in wasting_html

    cold_raw = json.loads((DATA / f"{COLD_SLUG}.json").read_text(encoding="utf-8"))
    cold = load_section(COLD_SLUG)
    assert cold["already_working"] == []
    assert cold["already_working_summary"] == cold_raw["already_working_summary"]
    assert [source["id"] for source in cold["summary_sources"]] == (
        cold_raw["already_working_summary_source_ids"]
    )
    cold_html = client.get(f"/problems/{COLD_SLUG}").get_data(as_text=True)
    cold_text = unescape(cold_html)
    assert cold_raw["already_working_summary"] in cold_text
    assert 'class="ai-summary-text"' in cold_html
    assert "None listed yet" not in cold_html.split('id="ai-working"', 1)[1].split(
        'id="ai-builders"', 1
    )[0]
    assert 'href="#ai-source-1"' in cold_html
    assert 'id="ai-source-1"' in cold_html
    assert 'href="#ai-source-2"' in cold_html

    unresolved = dict(cold_raw)
    unresolved["already_working_summary_source_ids"] = ["missing-source"]
    assert summary_sources_for_section(unresolved) == []
    absent = dict(cold_raw)
    absent.pop("already_working_summary_source_ids")
    assert summary_sources_for_section(absent) == []


def test_new_section_builder_tasks_are_listed_on_the_index(db_path):
    client = _seeded(db_path).test_client()
    html = client.get("/ai-opportunities").get_data(as_text=True)
    text = unescape(html)
    new_slugs = [slug for slug in SECTION_SLUGS if slug not in LIVE_SLUGS]
    assert WASTING_SLUG in new_slugs
    assert len(new_slugs) == 43
    for slug in new_slugs:
        section = load_section(slug)
        assert section and section["builder_tasks"], slug
        for task in section["builder_tasks"]:
            assert task["title"] in text, task["id"]
            assert f"/problems/{slug}?ai_task={task['id']}#ai-task-{task['id']}" in html


def test_pandemic_evescape_dataset_links_to_the_github_repo(db_path):
    slug = "pandemic-early-detection-and-rapid-response"
    raw = json.loads((DATA / f"{slug}.json").read_text(encoding="utf-8"))
    urls = [dataset.get("url") or "" for dataset in raw["open_for_builders"]["datasets"]]
    assert "https://github.com/OATML-Markslab/EVEscape" in urls
    assert all("evescape.org" not in url for url in urls)
    client = _seeded(db_path).test_client()
    page = client.get(f"/problems/{slug}").get_data(as_text=True)
    index = client.get("/ai-opportunities").get_data(as_text=True)
    assert "evescape.org" not in page
    assert "evescape.org" not in index
    assert "https://github.com/OATML-Markslab/EVEscape" in page
    assert "https://github.com/OATML-Markslab/EVEscape" in index
    assert "MIT" in unescape(page)
