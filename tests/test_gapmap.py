"""Gap-map module on the three mapped problem pages."""
from __future__ import annotations

from app import create_app
from app.config import TestConfig
from app.gapmap import (
    build_burden_only_module,
    format_module_burden,
    format_module_coverage,
    module_for_problem_slug,
)
from app.map_data import country_values, gap_countries, problem_rows
from app.world_map import sorted_table_rows

CC_SLUG = "eliminating-cervical-cancer-through-hpv-vaccination-and-screening"
TB_SLUG = "finding-undiagnosed-tuberculosis-with-ai-reading-of-chest-x-rays"
WATER_SLUG = "safe-drinking-water-and-sanitation-access"
AMR_SLUG = "antimicrobial-resistance"

PAGES = (
    (CC_SLUG, "cervical", "cervical-cancer", 39, "39 countries in the gap"),
    (TB_SLUG, "tb", "tuberculosis", 34, "34 countries in the gap"),
    (WATER_SLUG, "water", "safe-water", 35, "35 countries in the gap"),
)

DEFINITIONS = {
    "cervical": "In the gap: at least 13 deaths per 100,000 women and fewer than 1 in 5 screened.",
    "tb": (
        "In the gap: at least 75 new cases per 100,000 people and fewer than 70% "
        "of estimated cases found and reported."
    ),
    "water": (
        "In the gap: at least 4 million people without safe water and fewer than 65% "
        "of people with safe water."
    ),
}


def _seeded(db_path):
    return create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)


def _gapmap_html(html: str) -> str:
    start = html.index('id="gap-map"')
    end = html.index("</section>", start)
    return html[start:end]


def test_formatter_keeps_published_values_that_do_not_cross_a_threshold():
    assert format_module_burden("cervical", 76.3) == "76.3"
    assert format_module_coverage("cervical", 19) == "19%"
    assert format_module_burden("tb", 664) == "664"
    assert format_module_coverage("tb", 64) == "64%"
    assert format_module_burden("water", 197.1) == "197.1 million"
    assert format_module_coverage("water", 30) == "30%"
    assert format_module_coverage("water", 65) == "65%"
    assert format_module_coverage("water", 64.4) == "64%"


def test_formatter_tunisia_safe_water_does_not_display_as_65_percent():
    raw = country_values("water", "TUN")["coverage"]
    assert raw < 65
    displayed = format_module_coverage("water", raw)
    assert displayed != "65%"
    assert displayed == "64.9%"
    parsed = float(displayed.rstrip("%"))
    assert parsed < 65


def test_formatter_near_threshold_never_contradicts_gap_membership():
    cases = (
        ("cervical", 12.96, "burden", 13.0, False),
        ("cervical", 13.0, "burden", 13.0, True),
        ("tb", 74.6, "burden", 75.0, False),
        ("tb", 75.0, "burden", 75.0, True),
        ("tb", 69.6, "coverage", 70.0, True),
        ("water", 3.96, "burden", 4.0, False),
        ("water", 4.0, "burden", 4.0, True),
        ("water", 64.98, "coverage", 65.0, True),
        ("water", 64.9781072145301, "coverage", 65.0, True),
        ("water", 65.0, "coverage", 65.0, False),
    )
    for problem, value, kind, threshold, in_gap_side in cases:
        if kind == "burden":
            displayed = format_module_burden(problem, value)
            parsed = float(displayed.replace(",", "").replace(" million", ""))
            if problem == "water" and not displayed.endswith(" million") and displayed != "0":
                parsed = parsed / 1_000_000
            assert (value >= threshold) == (parsed >= threshold), (problem, value, displayed)
            assert (parsed >= threshold) is in_gap_side
        else:
            displayed = format_module_coverage(problem, value)
            parsed = float(displayed.rstrip("%").replace("+", ""))
            assert (value < threshold) == (parsed < threshold), (problem, value, displayed)
            assert (parsed < threshold) is in_gap_side


def test_gap_list_display_matches_membership_for_every_mapped_country():
    thresholds = {
        "cervical": (13.0, 20.0),
        "tb": (75.0, 70.0),
        "water": (4.0, 65.0),
    }
    for problem, (burden_cut, coverage_cut) in thresholds.items():
        for row in problem_rows(problem):
            burden = row["v"]["burden"]
            coverage = row["v"]["coverage"]
            if burden is None or coverage is None:
                continue
            b_disp = format_module_burden(problem, burden)
            c_disp = format_module_coverage(problem, coverage)
            b_num = float(b_disp.replace(",", "").replace(" million", ""))
            if problem == "water" and not str(b_disp).endswith(" million") and b_disp != "0":
                b_num = b_num / 1_000_000
            c_text = str(c_disp)
            if c_text.endswith("%+"):
                c_num = 100.0
            else:
                c_num = float(c_text.rstrip("%"))
            assert (burden >= burden_cut) == (b_num >= burden_cut), (problem, row["name"], burden, b_disp)
            assert (coverage < coverage_cut) == (c_num < coverage_cut), (problem, row["name"], coverage, c_disp)


def test_module_present_on_three_pages_in_correct_position(db_path):
    client = _seeded(db_path).test_client()
    for slug, problem, map_problem, count, heading in PAGES:
        html = client.get(f"/problems/{slug}").get_data(as_text=True)
        assert 'id="gap-map"' in html
        assert heading in html
        assert DEFINITIONS[problem] in html
        matters = html.index("This matters to me")
        share = html.index("Share on X")
        module = html.index('id="gap-map"')
        media = html.index('id="media"')
        assert matters < module
        assert share < module
        assert module < media
        assert f"{count} countries in the gap" in html
        assert f'href="/map?problem={map_problem}&amp;view=gap"' in html or f'href="/map?problem={map_problem}&view=gap"' in html
        assert "See the full map →" in html
        assert "Where the burden is highest" not in html
        assert "+N more" not in html


def test_module_absent_on_other_problem_pages_and_home(db_path):
    client = _seeded(db_path).test_client()
    for path in ("/", f"/problems/{AMR_SLUG}", "/map"):
        html = client.get(path).get_data(as_text=True)
        assert 'id="gap-map"' not in html
        assert "gapmap-title" not in html
        assert "Where the burden is highest" not in html
        assert "countries in the gap" not in html or path == "/map"


def test_counts_top_six_and_more_match_map_data(db_path):
    client = _seeded(db_path).test_client()
    for slug, problem, map_problem, count, heading in PAGES:
        html = client.get(f"/problems/{slug}").get_data(as_text=True)
        module = _gapmap_html(html)
        gap_rows = [row for row in sorted_table_rows(problem_rows(problem), "gap") if row["gap"]]
        assert len(gap_rows) == count
        assert len(gap_countries(problem)) == count
        assert heading in module
        assert f"+{count - 6} more countries" in module
        for row in gap_rows[:6]:
            assert row["name"] in module
        assert 'aria-expanded="false"' in module
        assert 'data-gapmap-more' in module
        assert module.count("<table") == 1
        assert 'scope="col"' in module
        assert module.count('scope="col"') == 4
        assert 'data-gapmap-more-row' in module
        built = module_for_problem_slug(slug)
        assert built["highlighted_count"] == count
        assert built["map_link"] == f"/map?problem={map_problem}&view=gap"
        assert [row["name"] for row in built["visible_rows"]] == [row["name"] for row in gap_rows[:6]]


def test_thumbnail_is_static_map_svg_without_links_or_tab_stops(db_path):
    client = _seeded(db_path).test_client()
    html = client.get(f"/problems/{CC_SLUG}").get_data(as_text=True)
    module = _gapmap_html(html)
    assert "<svg" in module
    assert 'viewBox="0 0 1000' in module
    thumb_start = module.index('class="gapmap-thumb"')
    thumb_end = module.index("</div>", thumb_start)
    thumb = module[thumb_start:thumb_end]
    assert "<a " not in thumb
    assert "href=" not in thumb
    assert "tabindex" not in thumb
    assert "<svg" in thumb
    # The only module link is the full-map action.
    assert module.count("<a ") == 1
    assert "See the full map" in module


def test_map_honors_problem_and_gap_view_query(db_path):
    client = _seeded(db_path).test_client()
    cases = (
        ("cervical-cancer", "Cervical cancer", CC_SLUG),
        ("tuberculosis", "Tuberculosis", TB_SLUG),
        ("safe-water", "Safe water", WATER_SLUG),
        (CC_SLUG, "Cervical cancer", CC_SLUG),
        (TB_SLUG, "Tuberculosis", TB_SLUG),
        (WATER_SLUG, "Safe water", WATER_SLUG),
    )
    for problem_param, name, slug in cases:
        page = client.get("/map", query_string={"problem": problem_param, "view": "gap"})
        assert page.status_code == 200
        html = page.get_data(as_text=True)
        assert name in html
        assert 'data-view="gap"' in html
        expected_param = {
            CC_SLUG: "cervical-cancer",
            TB_SLUG: "tuberculosis",
            WATER_SLUG: "safe-water",
        }[slug]
        assert f'data-problem="{expected_param}"' in html
        assert "The gap" in html
        assert 'aria-pressed="true"' in html
        problem_page = client.get(f"/problems/{slug}").get_data(as_text=True)
        assert 'id="gap-map"' in problem_page


def test_water_module_shows_tunisia_below_65_when_expanded_source_data(db_path):
    client = _seeded(db_path).test_client()
    html = client.get(f"/problems/{WATER_SLUG}").get_data(as_text=True)
    module = _gapmap_html(html)
    assert "Tunisia" in module
    row_at = module.index('<td class="c">Tunisia</td>')
    snippet = module[row_at:row_at + 180]
    assert "65%" not in snippet
    assert "64.9%" in snippet
    assert "The count depends on population size" in module


def test_burden_only_builder_exists_but_pages_do_not_render_it(db_path):
    built = build_burden_only_module("cervical")
    assert built is not None
    assert built["mode"] == "burden_only"
    assert built["heading"].startswith("Where the burden is highest:")
    client = _seeded(db_path).test_client()
    for slug, *_ in PAGES:
        html = client.get(f"/problems/{slug}").get_data(as_text=True)
        assert "Where the burden is highest" not in html
        assert "Highest burden:" not in html
        assert "view=burden" not in html.split('id="gap-map"', 1)[1].split("</section>", 1)[0]


def test_existing_map_entry_link_under_the_title_stays(db_path):
    client = _seeded(db_path).test_client()
    html = client.get(f"/problems/{CC_SLUG}").get_data(as_text=True)
    assert "See where the gap is on the map →" in html
    assert html.index("See where the gap is on the map →") < html.index('id="gap-map"')
