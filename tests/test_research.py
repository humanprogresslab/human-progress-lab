"""Research hub and findings pages: flag gating, JSON, states, and markup."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from app import create_app
from app.config import TestConfig
from app.research_data import (
    ResearchDataError,
    find_placeholders,
    load_hub,
    load_study,
    validate_hub,
    validate_study,
)

ROOT = Path(__file__).resolve().parent.parent
SHIPPED = ROOT / "app" / "data" / "research"
FIXTURES = ROOT / "tests" / "fixtures" / "research"
STATES = FIXTURES / "states"
SLUG = "el-nino-dengue-forecast-check"
INLINE_SCRIPT = re.compile(r"<script(?![^>]*\bsrc=)[^>]*>", re.I)
FUNNEL_WORDS = re.compile(r"funnel|ai-claims|All diseases|Cancer only|Can.?t be traced", re.I)


def make_app(db_path, **overrides):
    return create_app(TestConfig, DATABASE=str(db_path), **overrides)


def live_client(db_path, research_dir=None):
    overrides = {"RESEARCH_LIVE": True}
    if research_dir is not None:
        overrides["RESEARCH_DIR"] = str(research_dir)
    app = make_app(db_path, **overrides)
    return app, app.test_client()


def test_research_routes_404_when_flag_off(client):
    assert client.get("/research").status_code == 404
    assert client.get(f"/research/{SLUG}").status_code == 404


def test_research_routes_render_when_flag_on(db_path):
    _, client = live_client(db_path)
    hub = client.get("/research")
    study = client.get(f"/research/{SLUG}")
    assert hub.status_code == 200
    assert study.status_code == 200
    assert "HPL Research" in hub.get_data(as_text=True)
    assert "El Niño dengue watch list" in study.get_data(as_text=True)


def test_flag_off_pages_do_not_link_to_research(client):
    for path in ("/", "/about", "/privacy", "/open-questions"):
        html = client.get(path).get_data(as_text=True)
        assert 'href="/research"' not in html
        assert "/research/" not in html
    sitemap = client.get("/sitemap.xml").get_data(as_text=True)
    assert "/research" not in sitemap


def test_shipped_json_validates():
    hub = json.loads((SHIPPED / "hub.json").read_text())
    study = json.loads((SHIPPED / f"{SLUG}.json").read_text())
    validate_hub(hub, "hub.json")
    validate_study(study, f"{SLUG}.json")
    assert study["example"] is True
    assert study["slug"] == SLUG
    assert study["lead_chart"]["type"] == "map_small_multiples"
    assert hub["launch"] is True
    assert hub["published"] == []
    assert hub["in_progress"][0]["slug"] == SLUG
    assert hub["in_progress"][0]["progress"] in (None, "")
    assert not (SHIPPED / "ai-claims-funnel.json").exists()


def test_example_false_with_placeholder_fails():
    study = json.loads((SHIPPED / f"{SLUG}.json").read_text())
    study["example"] = False
    assert find_placeholders(study)
    with pytest.raises(ResearchDataError, match="placeholder"):
        validate_study(study, "real.json")


def test_chart_schema_and_licenses():
    study = json.loads((SHIPPED / f"{SLUG}.json").read_text())
    assert study["lead_chart"]["type"] == "map_small_multiples"
    types = [finding["chart"]["type"] for finding in study["findings"]]
    assert types == ["country_map", "small_multiples", "small_multiples"]
    licenses = {item["name"]: item["license"] for item in study["files"]}
    assert licenses["el-nino-dengue-watchlist.csv"] == "CC BY 4.0"
    assert licenses["el-nino-years.csv"] == "CC0 1.0"
    assert study["lead_chart"]["csv_license"] == "CC BY 4.0"
    brazil = next(c for c in study["lead_chart"]["countries"] if c["name"] == "Brazil")
    assert brazil["change"] == 80
    assert len(brazil["series"]) == 12


def test_no_funnel_strings_in_app_templates_or_data():
    roots = [
        ROOT / "app" / "templates",
        ROOT / "app" / "data" / "research",
        ROOT / "app" / "static",
    ]
    hits = []
    for folder in roots:
        for path in folder.rglob("*"):
            if path.suffix not in {".html", ".json", ".css", ".js"}:
                continue
            if path.name == "world-map-paths.json":
                continue
            text = path.read_text(encoding="utf-8")
            if FUNNEL_WORDS.search(text):
                hits.append(str(path.relative_to(ROOT)))
    assert hits == []


def test_launch_hub_markup(db_path):
    _, client = live_client(db_path)
    html = client.get("/research").get_data(as_text=True)
    assert "Example data. Not real findings." in html
    assert "The first finding is on its way" in html
    assert "El Niño dengue forecast check" in html
    assert "Plan not yet published" in html
    assert "Climate and health" in html
    assert "No published studies yet." in html
    assert "Opens when the study is published" in html
    assert "How we do research" not in html
    assert "Building in the open" in html
    assert "Subscribe and follow" in html
    assert "Progress Brief" not in html
    assert "github.com/humanprogresslab/Research" not in html
    assert "<script src=" in html and "research.js" in html
    assert INLINE_SCRIPT.search(html) is None
    assert "Plan published" in html  # the step label remains on the track
    assert 'aria-current="step"' not in html


def test_populated_hub_from_fixture(db_path):
    tmp = Path(db_path).parent / "research-populated"
    tmp.mkdir()
    (tmp / "hub.json").write_text((FIXTURES / "hub-populated.json").read_text())
    (tmp / f"{SLUG}.json").write_text((SHIPPED / f"{SLUG}.json").read_text())
    _, client = live_client(db_path, tmp)
    html = client.get("/research").get_data(as_text=True)
    assert "Featured finding" in html
    assert "Read the finding" in html
    assert "Where dengue rose in past El Niño years (example)" in html
    assert 'data-theme-filter="climate-and-health"' in html
    assert "Open the research repository" in html
    assert "https://github.com/humanprogresslab/Research" in html
    filtered = client.get("/research?theme=climate-and-health").get_data(as_text=True)
    assert "El Niño dengue watch list" in filtered
    assert 'data-theme="ai-for-global-health"' not in filtered
    assert 'data-theme="climate-and-health"' in filtered
    unknown = client.get("/research?theme=not-a-theme").get_data(as_text=True)
    assert "El Niño dengue watch list" in unknown
    assert "Can open models review retracted citations?" in unknown


@pytest.mark.parametrize(
    "slug,needles",
    [
        ("published", ["Headline finding", "Partly supported", "Historical pattern, not a forecast."]),
        ("pending", ["Results pending checks", "Results pending", "Independent check"]),
        ("check-failed", ["A check failed.", "rewritten", "Failed"]),
        ("not-supported", ["Not supported", "null result"]),
        ("descriptive", ["Descriptive finding · written after a first look at the data"]),
        ("correction", ["Correction logged", "v1.1", "See the correction log"]),
    ],
)
def test_each_state_renders(db_path, slug, needles):
    _, client = live_client(db_path, STATES)
    response = client.get(f"/research/{slug}")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    for needle in needles:
        assert needle in html, needle
    assert INLINE_SCRIPT.search(html) is None
    assert "research.js" in html
    if slug == "pending":
        assert "Results pending checks" in html
        assert 'data-chart-type="map_small_multiples"' not in html
        assert "Plan goes public with the study" in html
    if slug != "pending":
        assert 'data-chart-type="map_small_multiples"' in html
        assert "Brazil" in html


def test_shipped_findings_chart_and_banner(db_path):
    _, client = live_client(db_path)
    html = client.get(f"/research/{SLUG}").get_data(as_text=True)
    assert html.count('id="example-banner"') == 1
    assert "Example data. Not real findings." in html
    assert 'class="rf-ex"' in html
    assert "HPL Research · Example study" in html
    assert "Climate and health" in html
    assert 'data-chart-type="map_small_multiples"' in html
    assert 'data-chart-type="country_map"' in html
    assert "Where dengue rose in past El Niño years (example)" in html
    assert "Brazil" in html and "+80%" in html
    assert "CC BY 4.0" in html
    assert "CC0 1.0" in html
    assert "DOI assigned when public" in html
    assert "make rerun" in html
    assert "Independently checked" in html
    assert "Computed" in html
    assert "Checked against source" in html
    assert "Rerun by someone outside" in html
    assert "Progress Brief" not in html
    assert "Form not loading?" not in html
    assert "https://github.com/humanprogresslab/Research" in html
    assert "Study plan" in html
    assert "public charter" not in html.lower()
    assert ">charter<" not in html.lower()
    assert INLINE_SCRIPT.search(html) is None
    assert "All diseases" not in html
    assert "Cancer only" not in html


def test_chart_type_dispatch_and_unknown_fallback(db_path):
    _, client = live_client(db_path, STATES)
    forecast = client.get("/research/forecast-chart")
    assert forecast.status_code == 200
    forecast_html = forecast.get_data(as_text=True)
    assert 'data-chart-type="forecast_vs_actual"' in forecast_html
    assert "Forecast" in forecast_html and "Observed" in forecast_html
    assert 'data-chart-view="all"' in forecast_html
    assert 'data-chart-view="flagged"' in forecast_html
    assert 'aria-pressed="true"' in forecast_html
    assert 'data-chart-panel="flagged"' in forecast_html
    assert "hidden" in forecast_html.split('data-chart-panel="flagged"', 1)[1][:80]
    unknown = client.get("/research/unknown-chart")
    assert unknown.status_code == 200
    unknown_html = unknown.get_data(as_text=True)
    assert 'data-chart-type="mystery_chart"' in unknown_html
    assert "This chart type is shown as a table." in unknown_html
    assert "Brazil" in unknown_html
    assert "+80%" in unknown_html


def test_example_banner_hidden_when_example_false(db_path, tmp_path):
    folder = tmp_path / "real-research"
    folder.mkdir()
    hub = json.loads((SHIPPED / "hub.json").read_text())
    study = json.loads((SHIPPED / f"{SLUG}.json").read_text())

    def scrub(value):
        if isinstance(value, str):
            cleaned = (
                value.replace("[N]", "12")
                .replace("[X]", "1")
                .replace("0000000", "abc1234")
            )
            cleaned = re.sub(r"placeholder", "final", cleaned, flags=re.I)
            cleaned = cleaned.replace("sha256:0000…final", "sha256:abcd")
            return cleaned
        if isinstance(value, list):
            return [scrub(v) for v in value]
        if isinstance(value, dict):
            return {k: scrub(v) for k, v in value.items()}
        return value

    hub = scrub(hub)
    study = scrub(study)
    hub["example"] = False
    study["example"] = False
    study["dataset"]["checksum"] = "sha256:abcd"
    (folder / "hub.json").write_text(json.dumps(hub))
    (folder / f"{SLUG}.json").write_text(json.dumps(study))
    validate_study(study, "scrubbed")
    _, client = live_client(db_path, folder)
    html = client.get(f"/research/{SLUG}").get_data(as_text=True)
    assert 'id="example-banner"' not in html
    assert 'class="rf-ex"' not in html


def test_unknown_study_404(db_path):
    _, client = live_client(db_path)
    assert client.get("/research/does-not-exist").status_code == 404


def test_css_is_scoped_and_served(db_path):
    _, client = live_client(db_path)
    css = client.get("/static/research.css").get_data(as_text=True)
    js = client.get("/static/research.js").get_data(as_text=True)
    assert ".research-page .rf" in css
    assert "research-page" in css
    assert "data-chart-view" in js
    assert "data-funnel-view" not in js
    home_css = client.get("/static/style.css").get_data(as_text=True)
    assert ".rf-dengue" not in home_css
