"""World map pilot: vendored data, gap rule, page, cards, and entry links."""
from __future__ import annotations

import hashlib
import html as html_lib
import io
import json
from pathlib import Path

from PIL import Image

from app import create_app
from app.config import TestConfig
from app.map_cards import (
    LEFT_COLUMN_END,
    RIGHT_COLUMN_END,
    RIGHT_VALUE_X,
    _country_card_bundle,
    country_card_layout,
    country_card_value_boxes,
    gap_card_layout,
    render_country_card,
    render_gap_card,
)
from app.map_data import (
    DATA,
    classify,
    country_values,
    format_burden,
    format_coverage,
    gap_countries,
    problem_rows,
)
from app.map_geo import fitted_map_size
from app.world_map import sorted_table_rows
from conftest import query

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))
REQUIRED_META = ("source_name", "indicator_code", "year", "url", "access_date", "license_note")
DATA_FILES = (
    "cervical_deaths.json",
    "cervical_screening.json",
    "hpv_coverage.json",
    "tb_incidence.json",
    "tb_detection.json",
    "water_safely_managed.json",
    "population.json",
)


def _seeded(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    return app


def test_vendored_files_match_manifest_hashes():
    for name, expected in MANIFEST["files"].items():
        digest = hashlib.sha256((DATA / name).read_bytes()).hexdigest()
        assert digest == expected, name


def test_data_files_carry_source_metadata_and_published_who_values():
    for name in DATA_FILES:
        payload = json.loads((DATA / name).read_text(encoding="utf-8"))
        for key in REQUIRED_META:
            assert payload.get(key), (name, key)
        assert payload["access_date"] == "31 December 2026"
    deaths = json.loads((DATA / "cervical_deaths.json").read_text(encoding="utf-8"))
    assert deaths["values"]["NGA"] == 22.5367155592056
    assert deaths["published"]["NGA"] == 22.5
    assert deaths["published"]["ZMB"] == 79.2
    assert deaths["published"]["UZB"] == 13.0
    screen = json.loads((DATA / "cervical_screening.json").read_text(encoding="utf-8"))
    assert screen["values"]["NGA"]["v"] == 13.0
    assert screen["values"]["ZMB"]["v"] == 27.0
    hpv = json.loads((DATA / "hpv_coverage.json").read_text(encoding="utf-8"))
    assert hpv["values"]["NGA"]["display"] == "60"


def test_gap_rule_uses_published_values_and_class_breaks():
    nigeria = classify("cervical", country_values("cervical", "NGA"))
    zambia = classify("cervical", country_values("cervical", "ZMB"))
    uzbekistan = classify("cervical", country_values("cervical", "UZB"))
    assert nigeria["gap"] is True
    assert zambia["gap"] is False
    assert uzbekistan["gap"] is True
    assert format_burden("cervical", country_values("cervical", "NGA")["burden"]) == "22.5"
    assert format_coverage("cervical", country_values("cervical", "NGA")["coverage"]) == "13%"
    assert format_burden("water", country_values("water", "NGA")["burden"]) == "163.1 million"
    assert format_burden("water", 0) == "0"
    assert format_burden("water", 0.002348859180268688) == "2,349"
    cervical = gap_countries("cervical")
    tb = gap_countries("tb")
    water = gap_countries("water")
    assert len(cervical) == 39
    assert len(tb) == 34
    assert len(water) == 35
    assert "Nigeria" in cervical
    assert "Uzbekistan" in cervical
    assert "Zambia" not in cervical
    assert format_coverage("tb", 140) == "100%+"


def test_map_page_opens_on_the_gap_and_renders_all_views(db_path):
    client = _seeded(db_path).test_client()
    home = client.get("/map")
    assert home.status_code == 200
    html = home.get_data(as_text=True)
    assert "Where the gap is" in html
    assert 'aria-pressed="true"' in html
    assert ">The gap</a>" in html
    assert html.index(">The gap</a>") < html.index(">Burden</a>") < html.index(">Coverage</a>")
    assert "Human Progress Lab analysis" in html
    assert "A country is in the gap with 13 or more deaths per 100,000 women and under 20% of women screened." in html
    assert "Zambia has 79.2 deaths per 100,000 women and 27% screening, so it is not in the gap." in html
    assert "WHO derived these cancer death estimates partly from GLOBOCAN" in html
    assert "WHO does not endorse this map or its analysis." in html
    assert "Source: World Health Organization. Global Health Estimates 2023." in html
    assert "View as table" in html
    assert "Nigeria" in html
    assert "22.5" in html
    for view in ("gap", "burden", "coverage"):
        page = client.get("/map", query_string={"problem": "cervical-cancer", "view": view})
        assert page.status_code == 200
        assert b"<svg" in page.data
    for alias, canonical in (("cervical", "cervical-cancer"), ("tb", "tuberculosis"), ("water", "safe-water")):
        page = client.get("/map", query_string={"problem": alias})
        assert page.status_code == 200
        assert canonical.encode() in page.data or alias.encode() in page.data


def test_country_panel_table_and_share_flow(db_path):
    client = _seeded(db_path).test_client()
    html = client.get("/map", query_string={"problem": "cervical-cancer", "country": "NGA"}).get_data(as_text=True)
    assert "Nigeria" in html
    assert "22.5" in html
    assert "13%" in html
    assert "60%" in html
    assert "Share the numbers for Nigeria" in html
    assert "See the problem page" in html
    assert "Working on this in Nigeria? Add your work" in html
    assert "/problems/eliminating-cervical-cancer-through-hpv-vaccination-and-screening" in html
    assert "#new-thread" in html
    assert "You’ll see what to include first. Sign in only when you submit. A reviewer checks your note before publishing it." in html
    assert "publishes under your display name" not in html
    assert 'id="share-dialog"' in html
    assert "Download image" in html
    assert "Copy link" in html
    assert "Share on X" in html
    assert "human-progress-lab-cervical-cancer-NGA.png" in html
    tb = client.get("/map", query_string={"problem": "tuberculosis", "country": "NGA"}).get_data(as_text=True)
    assert "Related problem" in tb
    assert "Case detection rate" in tb
    assert "share of estimated new TB cases that were found and reported, 2024" in tb
    assert ">TB</a>" in html
    assert "Tuberculosis (TB)." not in html
    assert "What these terms mean" in html
    assert "Darker means worse. Tap a country to see its numbers." in html
    assert 'class="map-page"' in html
    assert 'id="map-problem"' in html
    assert "More details" in html
    assert "age-standardized (adjusted for differences in age between countries)" in html
    assert "primary target cohort (the girls a country’s vaccine program mainly aims to reach, usually ages 9 to 14)" in html
    assert "Also reported" in html
    missing = client.get("/map", query_string={"country": "ESH"}).get_data(as_text=True)
    assert "No data reported for Western Sahara." in missing
    assert "Share Western Sahara" not in missing
    table = client.get("/map").get_data(as_text=True)
    assert "In the gap" in table
    assert "No data" in table


def test_share_cards_are_bw_pngs(db_path):
    client = _seeded(db_path).test_client()
    country = client.get("/map/card/cervical-cancer/NGA.png")
    assert country.status_code == 200
    assert country.mimetype == "image/png"
    image = Image.open(io.BytesIO(country.data))
    assert image.size == (1200, 675)
    assert image.mode == "RGB"
    colors = image.getcolors(maxcolors=500000)
    assert colors
    assert all(r == g == b for _, (r, g, b) in colors)
    gap = client.get("/map/card/cervical-cancer.png")
    gap_image = Image.open(io.BytesIO(gap.data))
    assert gap_image.size == (1200, 675)
    missing = client.get("/map/card/cervical-cancer/ESH.png")
    assert missing.status_code == 404
    unknown_gap = client.get("/map/card/not-a-problem.png")
    unknown_country = client.get("/map/card/not-a-problem/NGA.png")
    assert unknown_gap.status_code == 404
    assert unknown_country.status_code == 404
    _country_card_bundle.cache_clear()
    before = _country_card_bundle.cache_info()
    invalid = client.get("/map/card/cervical-cancer/ZZZ.png")
    junk = client.get("/map/card/cervical-cancer/not-a-code.png")
    assert invalid.status_code == 404
    assert junk.status_code == 404
    after = _country_card_bundle.cache_info()
    assert after.currsize == before.currsize
    assert after.misses == before.misses
    fallback = client.get("/map", query_string={"problem": "not-a-problem"})
    assert fallback.status_code == 200
    assert "Cervical cancer" in fallback.get_data(as_text=True)


def test_entry_links_and_no_runtime_fetches(db_path):
    client = _seeded(db_path).test_client()
    home = client.get("/").get_data(as_text=True)
    assert "Where the gap is: see the map →" in home
    assert 'href="/map"' in home
    cervical = client.get("/problems/eliminating-cervical-cancer-through-hpv-vaccination-and-screening").get_data(as_text=True)
    tb = client.get("/problems/finding-undiagnosed-tuberculosis-with-ai-reading-of-chest-x-rays").get_data(as_text=True)
    water = client.get("/problems/safe-drinking-water-and-sanitation-access").get_data(as_text=True)
    assert "See where the gap is on the map →" in cervical
    assert "/map?problem=cervical-cancer" in cervical
    assert "/map?problem=tuberculosis" in tb
    assert "/map?problem=safe-water" in water
    sitemap = client.get("/sitemap.xml").get_data(as_text=True)
    assert "/map" not in sitemap
    nav = client.get("/map").get_data(as_text=True)
    assert 'href="/map"' not in nav.split("<main", 1)[0]
    runtime = (ROOT / "app" / "static" / "map.js").read_text(encoding="utf-8")
    assert "fetch(url, { credentials: \"same-origin\"" in runtime
    assert "history.pushState" in runtime
    assert "cdn." not in runtime
    page = client.get("/map").get_data(as_text=True)
    assert "https://ghoapi" not in page
    assert "api.worldbank.org" not in page
    assert "cdn.who.int" not in page


def test_map_share_metadata_versions_cards_and_keeps_problem_canonical(db_path):
    client = _seeded(db_path).test_client()
    cervical = client.get("/map").get_data(as_text=True)
    assert 'rel="canonical" href="http://localhost/map"' in cervical or 'rel="canonical" href="https://human-progress-lab.com/map"' in cervical
    assert 'property="og:url"' in cervical
    og_image = cervical.split('property="og:image" content="', 1)[1].split('"', 1)[0]
    twitter_image = cervical.split('name="twitter:image" content="', 1)[1].split('"', 1)[0]
    assert og_image == twitter_image
    assert "/map/card/cervical-cancer.png?v=" in og_image
    version = og_image.rsplit("?v=", 1)[1]
    assert len(version) == 20
    tb = client.get("/map", query_string={"problem": "tuberculosis"}).get_data(as_text=True)
    water = client.get("/map", query_string={"problem": "safe-water"}).get_data(as_text=True)
    assert "problem=tuberculosis" in tb.split('rel="canonical"', 1)[1].split(">", 1)[0]
    assert "problem=safe-water" in water.split('rel="canonical"', 1)[1].split(">", 1)[0]
    assert "problem=tuberculosis" in tb.split('property="og:url"', 1)[1].split(">", 1)[0]
    assert "problem=safe-water" in water.split('property="og:url"', 1)[1].split(">", 1)[0]
    nigeria = client.get("/map", query_string={"problem": "cervical-cancer", "country": "NGA"}).get_data(as_text=True)
    assert "You’ll see what to include first. Sign in only when you submit. A reviewer checks your note before publishing it." in nigeria
    assert "publishes under your display name" not in nigeria


TERM_EXPLANATIONS = {
    "cervical-cancer": (
        ("Burden", "How much harm the problem causes in each country, such as deaths or new cases per 100,000 people, or the share of people affected."),
        ("Coverage", "How many of the people who need a key service, like screening, vaccines, treatment or safe water, actually get it."),
        ("Age-standardized", "Adjusted for differences in age, so countries with older or younger populations can be compared fairly."),
        ("Primary target cohort", "The girls a country’s vaccine program mainly aims to reach, usually ages 9 to 14, under its national schedule."),
    ),
    "tuberculosis": (
        ("Burden", "How much harm the problem causes in each country, such as deaths or new cases per 100,000 people, or the share of people affected."),
        ("Coverage", "How many of the people who need a key service, like screening, vaccines, treatment or safe water, actually get it."),
        ("Tuberculosis (TB) incidence", "The estimated number of new and returning TB cases in a year, per 100,000 people."),
        ("Case detection rate", "The TB cases reported to WHO in a year, as a share of the cases WHO estimates actually happened."),
    ),
    "safe-water": (
        ("Burden", "How much harm the problem causes in each country, such as deaths or new cases per 100,000 people, or the share of people affected."),
        ("Coverage", "How many of the people who need a key service, like screening, vaccines, treatment or safe water, actually get it."),
        ("Safely managed drinking water", "Water from a protected source at home that is there when needed and free from feces and harmful chemicals."),
    ),
}


def test_map_term_explanations_appear_once_per_problem(db_path):
    client = _seeded(db_path).test_client()
    for problem, items in TERM_EXPLANATIONS.items():
        html = client.get("/map", query_string={"problem": problem}).get_data(as_text=True)
        terms = html.split('class="terms"', 1)[1].split("</details>", 1)[0]
        methods = html.split('id="methods"', 1)[1]
        assert "<details class=\"terms\">" in html
        assert "What these terms mean" in html
        assert "Tuberculosis (TB)." not in html
        for label, sentence in items:
            assert f"<dt>{label}</dt>" in terms
            assert sentence in terms
            assert sentence not in methods
        with_country = client.get(
            "/map", query_string={"problem": problem, "country": "NGA"}
        ).get_data(as_text=True)
        for _label, sentence in items:
            assert sentence in with_country
    cervical = client.get("/map").get_data(as_text=True)
    cervical_country = client.get("/map", query_string={"country": "NGA"}).get_data(as_text=True)
    western = client.get("/map", query_string={"country": "ESH"}).get_data(as_text=True)
    assert "Human papillomavirus (HPV)" in cervical.split('id="methods"', 1)[1]
    assert "Human papillomavirus (HPV)" in western.split('id="methods"', 1)[1]
    assert "Human papillomavirus (HPV)" in cervical_country
    assert "HPV, in country panels only" in cervical_country.split('id="methods"', 1)[1]
    tb = client.get("/map", query_string={"problem": "tuberculosis"}).get_data(as_text=True)
    assert "Case detection is only as good as WHO’s incidence estimates, so it is less reliable where those are uncertain." in tb
    assert "WHO's" not in tb
    assert "country's" not in cervical
    assert tb.split('id="methods"', 1)[1].count("The estimated number of new and returning TB cases") == 0
    assert "Tuberculosis (TB) incidence: new and returning cases per 100,000 people, 2024" in client.get(
        "/map", query_string={"problem": "tuberculosis", "view": "burden"}
    ).get_data(as_text=True)
    water = client.get("/map", query_string={"problem": "safe-water", "country": "NGA"}).get_data(as_text=True)
    assert "million people, 2024. Safely managed drinking water: water from a protected source at home, there when needed, and free from feces and harmful chemicals." in water
    table = client.get("/map").get_data(as_text=True)
    assert "Gap countries first, sorted by burden." in table
    assert "Deaths are age-standardized (adjusted for differences in age between countries)." in table
    assert "“In the gap” is Human Progress Lab analysis." in table
    assert "Human Progress Lab analysis</span>" not in table.split("<table", 1)[1].split("</table>", 1)[0]
    assert 'class="country-list"' in table


def _boxes_overlap(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def test_gap_overview_card_footer_includes_who_endorsement(monkeypatch):
    from PIL import ImageDraw

    from app.map_cards import CARD_ENDORSEMENT, _gap_card_bundle

    drawn = []
    original = ImageDraw.ImageDraw.text

    def record(self, xy, text, *args, **kwargs):
        drawn.append(text)
        return original(self, xy, text, *args, **kwargs)

    monkeypatch.setattr(ImageDraw.ImageDraw, "text", record)
    render_gap_card.cache_clear()
    _gap_card_bundle.cache_clear()
    png = render_gap_card("cervical")
    assert png
    assert CARD_ENDORSEMENT in drawn
    assert CARD_ENDORSEMENT == "WHO does not endorse this analysis."


def test_country_share_card_footer_includes_who_endorsement(monkeypatch):
    from PIL import ImageDraw

    from app.map_cards import CARD_ENDORSEMENT, _country_card_bundle

    drawn = []
    original = ImageDraw.ImageDraw.text

    def record(self, xy, text, *args, **kwargs):
        drawn.append(text)
        return original(self, xy, text, *args, **kwargs)

    monkeypatch.setattr(ImageDraw.ImageDraw, "text", record)
    _country_card_bundle.cache_clear()
    png = render_country_card("cervical", "NGA")
    assert png
    assert CARD_ENDORSEMENT in drawn
    assert CARD_ENDORSEMENT == "WHO does not endorse this analysis."


def test_every_country_card_keeps_values_inside_their_columns():
    widest = {}
    for problem in ("cervical", "tb", "water"):
        max_width = 0
        rendered = 0
        for row in problem_rows(problem):
            if not row["iso3"] or not row["has_any"]:
                continue
            png = render_country_card(problem, row["iso3"])
            assert png, (problem, row["iso3"])
            image = Image.open(io.BytesIO(png))
            assert image.size == (1200, 675)
            layout = country_card_layout(problem, row["iso3"])
            boxes = country_card_value_boxes(problem, row["iso3"])
            left = boxes["left"]["bbox"]
            right = boxes["right"]["bbox"]
            assert left[0] >= 52
            assert left[2] <= LEFT_COLUMN_END
            assert left[2] - left[0] <= 520
            assert right[0] >= RIGHT_VALUE_X
            assert right[2] <= RIGHT_COLUMN_END
            assert right[2] - right[0] <= 520
            stacked = [left, right, *layout["labels"], *layout["sources"]]
            for upper, lower in zip(stacked, stacked[1:]):
                if upper[0] < 600 and lower[0] < 600 or upper[0] >= 600 and lower[0] >= 600:
                    assert upper[3] <= lower[1] or not _boxes_overlap(upper, lower)
            assert left[3] <= min(box[1] for box in layout["labels"] if box[0] < 600)
            assert right[3] <= min(box[1] for box in layout["labels"] if box[0] >= 600)
            assert max(box[3] for box in layout["labels"]) <= min(box[1] for box in layout["sources"])
            assert max(box[3] for box in layout["sources"]) <= layout["footer_y"]
            if problem == "water" and (boxes["left"]["unit"] or boxes["right"]["unit"]):
                unit_bottom = max(
                    boxes["left"]["bbox"][3] if boxes["left"]["unit"] else 0,
                    boxes["right"]["bbox"][3] if boxes["right"]["unit"] else 0,
                )
                label_top = min(box[1] for box in layout["labels"])
                assert label_top - unit_bottom >= 28, (row["iso3"], unit_bottom, label_top)
            max_width = max(max_width, left[2] - left[0], right[2] - right[0])
            rendered += 1
        assert rendered > 0
        widest[problem] = max_width
        gap_png = render_gap_card(problem)
        gap_image = Image.open(io.BytesIO(gap_png))
        assert gap_image.size == (1200, 675)
        gap_boxes = gap_card_layout(problem)["boxes"]
        for i, box in enumerate(gap_boxes):
            assert 0 <= box[0] < box[2] <= 1200
            assert 0 <= box[1] < box[3] <= 675
            for other in gap_boxes[i + 1 :]:
                assert not _boxes_overlap(box, other), (problem, box, other)
    assert widest["water"] <= 520


def test_map_share_hash_does_not_render_a_card(db_path, monkeypatch):
    client = _seeded(db_path).test_client()

    def boom(*_args, **_kwargs):
        raise AssertionError("share metadata must not render a card")

    monkeypatch.setattr("app.world_map.render_country_card", boom)
    monkeypatch.setattr("app.world_map.render_gap_card", boom)
    monkeypatch.setattr("app.map_cards.render_country_card", boom)
    monkeypatch.setattr("app.map_cards.render_gap_card", boom)
    page = client.get("/map", query_string={"problem": "cervical-cancer", "country": "NGA"})
    assert page.status_code == 200
    html = page.get_data(as_text=True)
    assert "/map/card/cervical-cancer/NGA.png?v=" in html
    assert 'data-card="/map/card/cervical-cancer/NGA.png?v=' in html


def test_map_country_links_have_one_tab_stop(db_path):
    client = _seeded(db_path).test_client()
    html = client.get("/map").get_data(as_text=True)
    svg = html.split("<svg", 1)[1].split("</svg>", 1)[0]
    assert 'tabindex="0"' not in svg
    assert 'role="button"' not in svg
    assert svg.count("<a href=") == svg.count('data-country="') - svg.count('data-country=""')
    runtime = (ROOT / "app" / "static" / "map.js").read_text(encoding="utf-8")
    assert "link.click" not in runtime
    assert svg.rstrip().endswith("</g>")
    assert 'class="selection-layer"' in svg
    assert svg.rfind('class="selection-layer"') > svg.rfind('class="countries"')
    selected = client.get("/map", query_string={"country": "NGA"}).get_data(as_text=True)
    selected_svg = selected.split("<svg", 1)[1].split("</svg>", 1)[0]
    overlay = selected_svg.split('class="selection-layer"', 1)[1]
    assert 'class="selection-outline"' in overlay
    assert 'data-country="' not in overlay
    css = (ROOT / "app" / "static" / "style.css").read_text(encoding="utf-8")
    assert "flex-direction: row; align-items: center" in css
    assert ".map svg .focus-outline-inner { stroke: #9E3F24;" in css


def test_map_country_prefill_on_problem_page(db_path):
    client = _seeded(db_path).test_client()
    html = client.get(
        "/problems/eliminating-cervical-cancer-through-hpv-vaccination-and-screening",
        query_string={"country": "Nigeria"},
    ).get_data(as_text=True)
    assert "Working on this in Nigeria" in html
    assert 'name="country" value="Nigeria"' in html
    assert "No account needed to write. Sign in only when you submit." in html


def _table_names(html):
    body = html.split('id="country-table"', 1)[1].split("</table>", 1)[0]
    names = []
    for chunk in body.split("<tr>")[2:]:
        cell = chunk.split("<th scope=\"row\">", 1)[1].split("</th>", 1)[0]
        raw = cell.split(">", 1)[-1].split("<", 1)[0] if "<a " in cell else cell
        names.append(html_lib.unescape(raw))
    return names


def test_map_table_sorts_by_view_and_keeps_every_country_in_html(db_path):
    client = _seeded(db_path).test_client()
    rows = problem_rows("cervical")
    total = len(rows)
    gap = client.get("/map").get_data(as_text=True)
    burden = client.get("/map", query_string={"view": "burden"}).get_data(as_text=True)
    coverage = client.get("/map", query_string={"view": "coverage"}).get_data(as_text=True)
    assert f"Show all countries ({total})" in gap
    assert 'aria-expanded="false"' in gap
    assert 'aria-controls="country-table country-list"' in gap
    assert gap.count('class="country-row"') == total
    assert gap.split('id="country-table"', 1)[1].split("</tbody>", 1)[0].count("<tr>") == total + 1
    assert "Gap countries first, sorted by burden." in gap
    assert "Sorted by burden, highest first." in burden
    assert "Sorted by coverage, lowest first." in coverage

    gap_names = _table_names(gap)
    expected_gap = [row["name"] for row in sorted_table_rows(rows, "gap")]
    assert gap_names == expected_gap
    assert all(row["gap"] for row in sorted_table_rows(rows, "gap")[:10])
    burdens = [row["v"]["burden"] for row in sorted_table_rows(rows, "gap") if row["gap"]]
    assert burdens == sorted(burdens, reverse=True)

    burden_vals = [row["v"]["burden"] for row in sorted_table_rows(rows, "burden") if row["v"]["burden"] is not None]
    assert burden_vals == sorted(burden_vals, reverse=True)
    coverage_vals = [row["v"]["coverage"] for row in sorted_table_rows(rows, "coverage") if row["v"]["coverage"] is not None]
    assert coverage_vals == sorted(coverage_vals)
    assert _table_names(coverage)[0] == sorted_table_rows(rows, "coverage")[0]["name"]

    runtime = (ROOT / "app" / "static" / "map.js").read_text(encoding="utf-8")
    assert "aria-expanded" in runtime
    assert "Show fewer" in runtime
    assert "is-collapsed" in runtime
    assert "rowLimit" in runtime
    assert "var preview = Number" not in runtime
    header = gap.split('id="country-table"', 1)[1].split("</thead>", 1)[0]
    assert "Deaths per 100,000 women (2023)" in header
    assert "age-standardized" not in header
    assert gap.split('id="table"', 1)[1].count("Source: World Health Organization. Global Health Estimates 2023.") == 1
    assert gap.split('class="map-foot"', 1)[1].split("</p>", 1)[0].count("Source:") == 0
    assert gap.index('id="table-expand"') < gap.index('id="country-table"')


def test_display_names_use_short_labels_and_sentence_articles():
    from app.map_data import display_name, prose_name

    examples = {
        "United States of America": ("United States", "the United States"),
        "United Kingdom": ("United Kingdom", "the United Kingdom"),
        "Dem. Rep. Congo": ("Democratic Republic of the Congo", "the Democratic Republic of the Congo"),
        "Philippines": ("Philippines", "the Philippines"),
        "Netherlands": ("Netherlands", "the Netherlands"),
        "Gambia": ("Gambia", "the Gambia"),
        "Central African Rep.": ("Central African Republic", "the Central African Republic"),
        "Czechia": ("Czech Republic", "the Czech Republic"),
        "Dominican Rep.": ("Dominican Republic", "the Dominican Republic"),
        "United Arab Emirates": ("United Arab Emirates", "the United Arab Emirates"),
        "Bahamas": ("Bahamas", "the Bahamas"),
        "Solomon Is.": ("Solomon Islands", "the Solomon Islands"),
        "Iran": ("Iran", "Iran"),
        "Russia": ("Russia", "Russia"),
        "Vietnam": ("Vietnam", "Vietnam"),
        "Tanzania": ("Tanzania", "Tanzania"),
        "Bolivia": ("Bolivia", "Bolivia"),
        "Laos": ("Laos", "Laos"),
        "Syria": ("Syria", "Syria"),
        "South Korea": ("South Korea", "South Korea"),
        "North Korea": ("North Korea", "North Korea"),
        "Moldova": ("Moldova", "Moldova"),
        "Venezuela": ("Venezuela", "Venezuela"),
        "Brunei": ("Brunei", "Brunei"),
        "Comoros": ("Comoros", "the Comoros"),
        "Maldives": ("Maldives", "the Maldives"),
        "Marshall Islands": ("Marshall Islands", "the Marshall Islands"),
        "Micronesia": ("Micronesia", "Micronesia"),
        "Micronesia (Federated States of)": ("Micronesia", "Micronesia"),
    }
    for atlas, (short, sentence) in examples.items():
        assert display_name(atlas) == short
        assert prose_name(short) == sentence
        assert prose_name(atlas) == sentence
    atlas = (ROOT / "data" / "map" / "countries-110m.json").read_text(encoding="utf-8")
    assert '"name":"United States of America"' in atlas
    assert '"name":"Czechia"' in atlas


def test_panel_and_share_copy_use_prose_country_names(db_path):
    client = _seeded(db_path).test_client()
    usa = client.get("/map", query_string={"country": "USA"}).get_data(as_text=True)
    assert ">United States</h2>" in usa
    assert "Working on this in the United States? Add your work" in usa
    assert "Share the numbers for the United States" in usa
    assert "United States’s" not in usa
    assert "United States's" not in usa
    assert "United States of America" not in usa
    uk = client.get("/map", query_string={"country": "GBR"}).get_data(as_text=True)
    assert "Working on this in the United Kingdom? Add your work" in uk
    congo = client.get("/map", query_string={"country": "COD"}).get_data(as_text=True)
    assert "Working on this in the Democratic Republic of the Congo? Add your work" in congo
    czech = client.get("/map", query_string={"country": "CZE"}).get_data(as_text=True)
    assert ">Czech Republic</h2>" in czech
    assert "Working on this in the Czech Republic? Add your work" in czech
    table = client.get("/map").get_data(as_text=True)
    table_html = table.split('id="country-table"', 1)[1].split("</table>", 1)[0]
    assert ">United States</a>" in table_html
    assert "United States of America" not in table_html
    assert ">Czech Republic</a>" in table_html


def test_share_cards_do_not_repeat_a_source_line(monkeypatch):
    from PIL import ImageDraw

    from app.map_cards import _country_card_bundle, _draw_country_card, _draw_gap_card, _gap_card_bundle

    drawn = []
    original = ImageDraw.ImageDraw.text

    def record(self, xy, text, *args, **kwargs):
        drawn.append(text)
        return original(self, xy, text, *args, **kwargs)

    monkeypatch.setattr(ImageDraw.ImageDraw, "text", record)
    render_gap_card.cache_clear()
    _gap_card_bundle.cache_clear()
    _country_card_bundle.cache_clear()

    def drawn_text():
        return " ".join(text for text in drawn if isinstance(text, str))

    from app.map_cards import card_source_lines
    from app.map_data import PROBLEMS

    for problem in ("cervical", "tb", "water"):
        sources = card_source_lines(PROBLEMS[problem])
        drawn.clear()
        png, _layout = _draw_gap_card(problem)
        assert png
        blob = drawn_text()
        for source in sources:
            assert blob.count(source) == 1, (problem, source, blob.count(source))
        for row in problem_rows(problem):
            if not row["iso3"] or not row["has_any"]:
                continue
            drawn.clear()
            png, _layout = _draw_country_card(problem, row["iso3"])
            assert png
            blob = drawn_text()
            expected = []
            if row["v"]["burden"] is not None:
                expected.append(PROBLEMS[problem]["src_b"])
            if row["v"]["coverage"] is not None:
                expected.append(PROBLEMS[problem]["src_c"])
            distinct = []
            for source in expected:
                if source not in distinct:
                    distinct.append(source)
            for source in distinct:
                assert blob.count(source) == 1, (problem, row["iso3"], source, blob.count(source))


def test_share_copy_and_posts_use_card_numbers(db_path):
    from app.map_data import prose_name
    from app.share import TWEET_TEXT_LIMIT
    from app.world_map import country_share_text, overview_share_text

    client = _seeded(db_path).test_client()
    usa_row = next(row for row in problem_rows("cervical") if row["iso3"] == "USA")
    nga_row = next(row for row in problem_rows("cervical") if row["iso3"] == "NGA")
    usa_text = country_share_text("cervical", usa_row)
    nga_text = country_share_text("cervical", nga_row)
    overview_text = overview_share_text("cervical")

    assert usa_text.startswith(format_burden("cervical", usa_row["v"]["burden"]) + " of every 100,000 women in the United States died of cervical cancer in 2023 (age-adjusted rate).")
    assert format_burden("cervical", usa_row["v"]["burden"]) in usa_text
    assert format_coverage("cervical", usa_row["v"]["coverage"]) in usa_text
    assert "women aged 30–49 had been screened in the past 5 years (2022)" in usa_text
    assert usa_text.endswith("See the Human Progress Lab map:")
    assert usa_text[0].isdigit()

    assert nga_text == (
        "22.5 of every 100,000 women in Nigeria died of cervical cancer in 2023 (age-adjusted rate). "
        "13% of women aged 30–49 had been screened in the past 5 years (2022). "
        "Source: WHO. See the Human Progress Lab map:"
    )

    assert overview_text == (
        "39 countries are in the gap for cervical cancer: 13 or more deaths per 100,000 women "
        "and under 20% of women screened. Source: WHO. See the Human Progress Lab map:"
    )

    usa = client.get("/map", query_string={"country": "USA"}).get_data(as_text=True)
    assert "Share the numbers for the United States" in usa
    assert 'data-post-text="' in usa
    assert usa_text in usa
    assert "United States’s" not in usa

    nga = client.get("/map", query_string={"problem": "cervical-cancer", "country": "NGA"}).get_data(as_text=True)
    assert "Share the numbers for Nigeria" in nga
    assert nga_text in nga

    overview = client.get("/map").get_data(as_text=True)
    assert overview_text.endswith("See the Human Progress Lab map:")
    assert overview_text not in overview
    assert overview_text[: -len(" See the Human Progress Lab map:")] in overview
    assert "See the Human Progress Lab map" not in overview.split("<body", 1)[0]

    for problem in ("cervical", "tb", "water"):
        text = overview_share_text(problem)
        assert not text[0].islower()
        assert len(text) <= TWEET_TEXT_LIMIT
        assert text.endswith("See the Human Progress Lab map:")
        for row in problem_rows(problem):
            if not row["has_any"]:
                continue
            post = country_share_text(problem, row)
            assert post[0].isdigit()
            if row["v"]["burden"] is not None:
                assert prose_name(row["name"]) in post
            assert "’s numbers" not in post
            assert len(post) + 1 + 23 <= 280
            burden = format_burden(problem, row["v"]["burden"])
            coverage = format_coverage(problem, row["v"]["coverage"])
            assert "No data" not in post
            assert "None" not in post
            if burden is not None:
                assert burden in post
            if coverage is not None:
                assert coverage in post

    css = (ROOT / "app" / "static" / "style.css").read_text(encoding="utf-8")
    assert '.map-panel h2[tabindex="-1"]:focus, .map-panel h2[tabindex="-1"]:focus-visible { outline: none; }' in css
    assert ".share-dialog-head { display: grid; grid-template-columns: 1fr auto;" in css


def test_share_posts_use_card_labels_years_and_skip_missing_metrics(db_path):
    from app.map_data import PROBLEMS
    from app.share import TWEET_TEXT_LIMIT
    from app.world_map import country_share_text, overview_share_text

    nga_cervical = next(row for row in problem_rows("cervical") if row["iso3"] == "NGA")
    usa_tb = next(row for row in problem_rows("tb") if row["iso3"] == "USA")
    nor_water = next(row for row in problem_rows("water") if row["iso3"] == "NOR")
    nga_water = next(row for row in problem_rows("water") if row["iso3"] == "NGA")

    cervical = country_share_text("cervical", nga_cervical)
    assert cervical == (
        "22.5 of every 100,000 women in Nigeria died of cervical cancer in 2023 (age-adjusted rate). "
        "13% of women aged 30–49 had been screened in the past 5 years (2022). "
        "Source: WHO. See the Human Progress Lab map:"
    )

    tb = country_share_text("tb", usa_tb)
    assert usa_tb["v"]["coverage"] is None
    assert tb == (
        "3.2 of every 100,000 people in the United States fell ill with TB in 2024. "
        "Source: World Bank, WHO. See the Human Progress Lab map:"
    )
    assert "found and reported" not in tb
    assert "No data" not in tb

    water = country_share_text("water", nor_water)
    assert water == (
        "52,241 people in Norway lacked safely managed drinking water in 2024. "
        "99% of people had it. Source: World Bank, WHO/UNICEF. See the Human Progress Lab map:"
    )
    assert "million" not in water

    water_millions = country_share_text("water", nga_water)
    assert "163.1 million people in Nigeria lacked safely managed drinking water in 2024." in water_millions

    usa_water = next(row for row in problem_rows("water") if row["iso3"] == "USA")
    assert country_share_text("water", usa_water) == (
        "8.3 million people in the United States lacked safely managed drinking water in 2024. "
        "98% of people had it. Source: World Bank, WHO/UNICEF. See the Human Progress Lab map:"
    )

    assert overview_share_text("tb") == (
        "34 countries are in the gap for tuberculosis: 75 or more new cases per 100,000 people "
        "and under 70% of cases found and reported. Source: World Bank, WHO. "
        "See the Human Progress Lab map:"
    )
    assert overview_share_text("water") == (
        "35 countries are in the gap for safe water: 4 million or more people without safely managed "
        "drinking water and coverage under 65%. Source: World Bank, WHO/UNICEF. "
        "See the Human Progress Lab map:"
    )

    for problem in ("cervical", "tb", "water"):
        meta = PROBLEMS[problem]
        for row in problem_rows(problem):
            if not row["has_any"]:
                continue
            post = country_share_text(problem, row)
            assert len(post) + 1 + 23 <= 280
            assert "No data" not in post
            assert "None" not in post
            burden = format_burden(problem, row["v"]["burden"])
            coverage = format_coverage(problem, row["v"]["coverage"])
            if burden is None:
                assert meta["burden_year"] not in post or coverage is not None
            else:
                assert burden in post
                assert meta["burden_year"] in post
            if coverage is None:
                assert "found and reported" not in post
                assert "screened in the past 5 years" not in post
                assert "of people had it" not in post
            else:
                assert coverage in post
                if problem != "water":
                    assert meta["coverage_year"] in post

    client = _seeded(db_path).test_client()
    html = client.get("/map", query_string={"problem": "cervical-cancer", "country": "NGA"}).get_data(as_text=True)
    assert 'class="share-dialog-head"' in html
    assert 'id="share-preview"' in html
    assert 'loading="eager"' in html


PREVIEW_SOURCE_END = {
    "cervical": "Source: WHO.",
    "tb": "Source: World Bank, WHO.",
    "water": "Source: World Bank, WHO/UNICEF.",
}
MAP_SHARE_CTA = "See the Human Progress Lab map"


def _meta_content(html, attr, name):
    marker = f'{attr}="{name}" content="'
    return html_lib.unescape(html.split(marker, 1)[1].split('"', 1)[0])


def _preview_descriptions(html):
    return (
        _meta_content(html, "name", "description"),
        _meta_content(html, "property", "og:description"),
        _meta_content(html, "name", "twitter:description"),
    )


def test_map_link_previews_end_with_the_source_and_x_share_keeps_the_map_line(db_path):
    from app.world_map import (
        country_preview_description,
        country_share_text,
        overview_preview_description,
        overview_share_text,
    )

    client = _seeded(db_path).test_client()
    pages = []
    for problem, param in (
        ("cervical", "cervical-cancer"),
        ("tb", "tuberculosis"),
        ("water", "safe-water"),
    ):
        pages.append((problem, None, {"problem": param}))
        pages.append((problem, None, {"problem": param, "view": "burden"}))
        pages.append((problem, None, {"problem": param, "view": "coverage"}))
        pages.append((problem, "NGA", {"problem": param, "country": "NGA"}))
        pages.append((problem, "NGA", {"problem": param, "view": "burden", "country": "NGA"}))

    for problem, iso3, query in pages:
        html = client.get("/map", query_string=query).get_data(as_text=True)
        descriptions = _preview_descriptions(html)
        assert descriptions[0] == descriptions[1] == descriptions[2]
        preview = descriptions[0]
        assert MAP_SHARE_CTA not in preview
        assert preview.endswith(PREVIEW_SOURCE_END[problem])
        if iso3:
            row = next(item for item in problem_rows(problem) if item["iso3"] == iso3)
            expected = country_preview_description(problem, row)
            share = country_share_text(problem, row)
            assert f'data-post-text="{share}"' in html
        else:
            expected = overview_preview_description(problem)
            share = overview_share_text(problem)
        assert preview == expected
        assert share.endswith("See the Human Progress Lab map:")
        assert MAP_SHARE_CTA in share
        assert share == f"{preview} See the Human Progress Lab map:"
        assert len(share) + 1 + 23 <= 280

    nga_tb = next(item for item in problem_rows("tb") if item["iso3"] == "NGA")
    nga_water = next(item for item in problem_rows("water") if item["iso3"] == "NGA")
    assert country_preview_description("cervical", next(item for item in problem_rows("cervical") if item["iso3"] == "NGA")) == (
        "22.5 of every 100,000 women in Nigeria died of cervical cancer in 2023 (age-adjusted rate). "
        "13% of women aged 30–49 had been screened in the past 5 years (2022). "
        "Source: WHO."
    )
    assert country_share_text("cervical", next(item for item in problem_rows("cervical") if item["iso3"] == "NGA")).endswith(
        "Source: WHO. See the Human Progress Lab map:"
    )
    assert overview_preview_description("cervical") == (
        "39 countries are in the gap for cervical cancer: 13 or more deaths per 100,000 women "
        "and under 20% of women screened. Source: WHO."
    )
    assert overview_preview_description("tb") == (
        "34 countries are in the gap for tuberculosis: 75 or more new cases per 100,000 people "
        "and under 70% of cases found and reported. Source: World Bank, WHO."
    )
    assert overview_preview_description("water") == (
        "35 countries are in the gap for safe water: 4 million or more people without safely managed "
        "drinking water and coverage under 65%. Source: World Bank, WHO/UNICEF."
    )
    assert country_preview_description("tb", nga_tb).endswith("Source: World Bank, WHO.")
    assert country_preview_description("water", nga_water).endswith("Source: World Bank, WHO/UNICEF.")
    assert MAP_SHARE_CTA not in country_preview_description("tb", nga_tb)
    assert MAP_SHARE_CTA not in country_preview_description("water", nga_water)

    for problem in ("cervical", "tb", "water"):
        overview = overview_preview_description(problem)
        assert MAP_SHARE_CTA not in overview
        assert overview.endswith(PREVIEW_SOURCE_END[problem])
        assert overview_share_text(problem).endswith("See the Human Progress Lab map:")
        for row in problem_rows(problem):
            if not row["has_any"]:
                continue
            preview = country_preview_description(problem, row)
            post = country_share_text(problem, row)
            assert MAP_SHARE_CTA not in preview
            assert preview.endswith(PREVIEW_SOURCE_END[problem])
            assert post == f"{preview} See the Human Progress Lab map:"
            assert post.endswith("See the Human Progress Lab map:")


def test_every_country_post_fits_x_with_a_tco_link():
    from app.world_map import country_share_text, overview_share_text

    link = "x" * 23
    longest = ("", 0)
    for problem in ("cervical", "tb", "water"):
        overview = overview_share_text(problem)
        assert "No data" not in overview
        assert "None" not in overview
        assert overview.endswith("See the Human Progress Lab map:")
        assert len(overview + " " + link) <= 280
        for row in problem_rows(problem):
            if not row["has_any"]:
                continue
            post = country_share_text(problem, row)
            combined = post + " " + link
            assert "No data" not in post
            assert "None" not in post
            assert post.endswith("See the Human Progress Lab map:")
            assert len(combined) <= 280
            if len(combined) > longest[1]:
                longest = (combined, len(combined))
    assert longest[1] <= 280


def test_overview_card_key_swatches_align_with_label_rows():
    from app.map_cards import KEY_LABEL_X

    for problem in ("cervical", "tb", "water"):
        render_gap_card.cache_clear()
        from app.map_cards import _gap_card_bundle

        _gap_card_bundle.cache_clear()
        layout = gap_card_layout(problem)
        rows = layout["key"]
        assert [row["label_text"] for row in rows] == [
            "In the gap",
            "Other countries with data",
            "No data",
        ]
        gaps = []
        for row in rows:
            swatch = row["swatch"]
            label = row["label"]
            swatch_mid = (swatch[1] + swatch[3]) / 2
            label_mid = (label[1] + label[3]) / 2
            assert abs(swatch_mid - label_mid) <= 2, (problem, row["label_text"], swatch, label)
            assert label[0] >= swatch[2]
            gaps.append(label[0] - swatch[2])
            for detail in row["detail"]:
                assert detail[0] >= KEY_LABEL_X - 1
                assert detail[0] >= swatch[2]
                assert detail[1] >= label[3] - 1
        assert max(gaps) - min(gaps) <= 1
        assert rows[-1]["swatch"][3] < layout["footer_y"]


def test_map_legend_follows_the_map_in_normal_flow(db_path):
    client = _seeded(db_path).test_client()
    html = client.get("/map").get_data(as_text=True)
    wrap = html.split('class="map-wrap"', 1)[1].split('id="map-live"', 1)[0]
    map_block = wrap.split('<div class="map">', 1)[1].split("</div>", 1)[0]
    assert "<svg" in map_block
    assert 'class="legend"' not in map_block
    assert wrap.find("</div>") < wrap.find('class="legend"')
    css = (ROOT / "app" / "static" / "style.css").read_text(encoding="utf-8")
    assert "body.map-page .map-wrap > .legend" in css
    assert "overflow: hidden;" in css.split("body.map-page .map > svg", 1)[1][:180]


def test_map_svg_fits_the_projection_without_a_fixed_width():
    width, height = fitted_map_size(1000, 2)
    assert width == 1000
    assert 430 < height < 460
    css = (ROOT / "app" / "static" / "style.css").read_text(encoding="utf-8")
    assert ".map svg { width: 100%; height: auto;" in css
    assert "grid-template-columns: minmax(0, 1fr) 380px" in css
    assert "position: sticky; top: 16px" in css
    assert "min(45dvh, 420px)" in css
    assert "height: calc(156px + env(safe-area-inset-bottom, 0px))" in css
    assert "height: calc(88px + env(safe-area-inset-bottom, 0px))" in css
    assert "body.map-page .intro-banner" in css
