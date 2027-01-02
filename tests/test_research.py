"""Research hub and findings pages: flag gating, JSON, states, and markup."""
from __future__ import annotations

import json
import re
from copy import deepcopy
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
INLINE_SCRIPT = re.compile(r"<script(?![^>]*\bsrc=)[^>]*>", re.I)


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
    assert client.get("/research/ai-claims-funnel").status_code == 404


def test_research_routes_render_when_flag_on(db_path):
    _, client = live_client(db_path)
    hub = client.get("/research")
    study = client.get("/research/ai-claims-funnel")
    assert hub.status_code == 200
    assert study.status_code == 200
    assert "HPL Research" in hub.get_data(as_text=True)
    assert "From AI claims to validation" in study.get_data(as_text=True)


def test_flag_off_pages_do_not_link_to_research(client):
    for path in ("/", "/about", "/privacy", "/open-questions"):
        html = client.get(path).get_data(as_text=True)
        assert 'href="/research"' not in html
        assert "/research/" not in html
    sitemap = client.get("/sitemap.xml").get_data(as_text=True)
    assert "/research" not in sitemap


def test_shipped_json_validates():
    hub = json.loads((SHIPPED / "hub.json").read_text())
    study = json.loads((SHIPPED / "ai-claims-funnel.json").read_text())
    validate_hub(hub, "hub.json")
    validate_study(study, "ai-claims-funnel.json")
    assert study["example"] is True
    assert study["slug"] == "ai-claims-funnel"
    assert hub["launch"] is True
    assert hub["published"] == []
    assert hub["in_progress"][0]["slug"] == "ai-claims-funnel"


def test_example_false_with_placeholder_fails():
    study = json.loads((SHIPPED / "ai-claims-funnel.json").read_text())
    study["example"] = False
    assert find_placeholders(study)
    with pytest.raises(ResearchDataError, match="placeholder"):
        validate_study(study, "real.json")


def test_funnel_schema_keeps_untraceable_out_of_base():
    study = json.loads((SHIPPED / "ai-claims-funnel.json").read_text())
    all_view = study["funnel"]["views"]["all"]
    cancer = study["funnel"]["views"]["cancer"]
    assert all_view["untraceable"]["excluded_from_base"] is True
    assert all_view["stages"][0]["count"] == 1240
    assert all_view["stages"][0]["base"] == 1000
    assert all_view["untraceable"]["count"] == 240
    assert all_view["stages"][1]["range"] == {"low": 450, "high": 550}
    assert cancer["stages"][0]["base"] == 250
    assert cancer["untraceable"]["count"] == 60
    chembl = [f for f in study["files"] if "chembl" in f["name"] or "ChEMBL" in f["source"]]
    assert chembl and all(f["license"] == "CC BY-SA 3.0" for f in chembl)
    funnel_csv_license = study["funnel"]["csv_license"]
    assert funnel_csv_license == "CC BY-SA 3.0"


def test_launch_hub_markup(db_path):
    _, client = live_client(db_path)
    html = client.get("/research").get_data(as_text=True)
    assert "Example data. Not real findings." in html
    assert "The first finding is on its way" in html
    assert "From AI claims to validation" in html
    assert "Plan published" in html
    assert "Plan goes public with the study" in html
    assert "No published studies yet." in html
    assert "Opens when the study is published" in html
    assert "How we do research" not in html
    assert "Building in the open" in html
    assert "Subscribe and follow" in html
    assert "Progress Brief" not in html
    assert "github.com/humanprogresslab/Research" not in html
    assert "<script src=" in html and "research.js" in html
    assert INLINE_SCRIPT.search(html) is None


def test_populated_hub_from_fixture(db_path):
    populated = FIXTURES
    # Point hub.json at the populated fixture while keeping shipped studies unused.
    tmp = Path(db_path).parent / "research-populated"
    tmp.mkdir()
    (tmp / "hub.json").write_text((FIXTURES / "hub-populated.json").read_text())
    _, client = live_client(db_path, tmp)
    html = client.get("/research").get_data(as_text=True)
    assert "Featured finding" in html
    assert "Read the finding" in html
    assert "From AI paper to lab and trial, 2019–2022" in html
    assert 'data-theme-filter="ai-for-drug-discovery"' in html
    assert "Open the research repository" in html
    assert "https://github.com/humanprogresslab/Research" in html
    filtered = client.get("/research?theme=ai-for-drug-discovery").get_data(as_text=True)
    assert "From AI claims to validation" in filtered
    assert "El Niño dengue watch list" not in filtered
    unknown = client.get("/research?theme=not-a-theme").get_data(as_text=True)
    assert "From AI claims to validation" in unknown
    assert "El Niño dengue watch list" in unknown


@pytest.mark.parametrize(
    "slug,needles",
    [
        ("published-funnel", ["Headline finding", "Partly supported", "All diseases", "Cancer only"]),
        ("pending-funnel", ["Results pending checks", "Results pending", "Independent check"]),
        ("check-failed-funnel", ["A check failed.", "rewritten after a failed check", "Failed"]),
        ("not-supported-funnel", ["Not supported", "null result"]),
        ("descriptive-funnel", ["Descriptive finding · written after a first look at the data"]),
        ("correction-funnel", ["Correction logged", "v1.1", "See the correction log"]),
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
    if slug == "pending-funnel":
        assert "Results pending checks" in html
        assert "rf-funnel-chart" not in html
        assert "Plan goes public with the study" in html
    if slug != "pending-funnel":
        assert 'data-funnel-view="all"' in html
        assert 'data-funnel-view="cancer"' in html
        assert 'aria-pressed="true"' in html
        assert 'data-funnel-panel="cancer" hidden' in html or 'hidden' in html


def test_shipped_findings_toggle_and_banner(db_path):
    _, client = live_client(db_path)
    html = client.get("/research/ai-claims-funnel").get_data(as_text=True)
    assert html.count('id="example-banner"') == 1
    assert "Example data. Not real findings." in html
    assert 'class="rf-ex"' in html
    assert "All diseases" in html and "Cancer only" in html
    assert 'aria-pressed="true"' in html
    assert 'aria-pressed="false"' in html
    assert "Can’t be traced" in html or "Can't be traced" in html
    assert "excluded from the" in html
    assert "CC BY-SA 3.0" in html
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


def test_example_banner_hidden_when_example_false(db_path, tmp_path):
    folder = tmp_path / "real-research"
    folder.mkdir()
    hub = json.loads((SHIPPED / "hub.json").read_text())
    study = json.loads((SHIPPED / "ai-claims-funnel.json").read_text())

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
    # checksum field still had placeholder in shipped data
    study["dataset"]["checksum"] = "sha256:abcd"
    (folder / "hub.json").write_text(json.dumps(hub))
    (folder / "ai-claims-funnel.json").write_text(json.dumps(study))
    validate_study(study, "scrubbed")
    _, client = live_client(db_path, folder)
    html = client.get("/research/ai-claims-funnel").get_data(as_text=True)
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
    assert "data-funnel-view" in js
    home_css = client.get("/static/style.css").get_data(as_text=True)
    assert ".rf-funnel-chart" not in home_css
