"""Server-rendered finding charts on the five dated-finding problem pages."""
from __future__ import annotations

import html as html_lib
import json
import re
import sqlite3
from pathlib import Path

from app import create_app
from app.config import TestConfig
from app.copy_findings import (
    CARE_ROBOT_DOI_URL,
    CARE_SLUG,
    CERVICAL_SLUG,
    CORAL_SLUG,
    ELECTRICITY_SLUG,
    LANCET_CERVICAL_DOI_URL,
    MISSION_300_URL,
    NOAA_CORAL_URL,
    ROAD_SLUG,
    WHO_ROAD_2026_URL,
)
from app.finding_charts import CHARTS_PATH, load_chart_specs, note_content_hash
from conftest import query

BASELINE_CSP = (
    "default-src 'self'; img-src 'self' data: https:; "
    "frame-src https://www.youtube-nocookie.com https://*.substack.com; "
    "style-src 'self' 'unsafe-inline'; script-src 'self'; font-src 'self'; "
    "object-src 'none'; form-action 'self' https://humanprogresslab.substack.com; frame-ancestors 'none'; base-uri 'self'"
)

CHART_PAGES = (
    {
        "slug": CERVICAL_SLUG,
        "source_url": LANCET_CERVICAL_DOI_URL,
        "kind": "paired_bars",
        "note_needles": (
            "no cervical cancer deaths",
            "23.1 deaths expected without vaccination, based on past death rates",
        ),
        "chart_needles": ("0", "23.1", "Actual deaths", "Expected deaths"),
        "caption_needles": (
            "Expected deaths are deaths expected without vaccination, based on past death rates.",
        ),
        "source_line": "Source: The Lancet, Jun 2026",
        "alt": (
            "In England, between 2020 and 2024, there were 0 cervical cancer deaths "
            "among women aged 20 to 24, compared with 23.1 deaths expected without "
            "vaccination, based on past death rates."
        ),
    },
    {
        "slug": ROAD_SLUG,
        "source_url": WHO_ROAD_2026_URL,
        "kind": "diverging_bars",
        "note_needles": (
            "deaths fell 36% in the WHO European Region",
            "rose 17% in the WHO African Region",
        ),
        "chart_needles": ("−36%", "+17%", "WHO European Region", "WHO African Region"),
        "caption_needles": ("regional counts of deaths, not the global death rate",),
        "source_line": "Source: WHO, Jul 2026",
        "alt": (
            "In the decade to 2021, road traffic deaths decreased by 36% in the WHO "
            "European Region and increased by 17% in the WHO African Region."
        ),
    },
    {
        "slug": CARE_SLUG,
        "source_url": CARE_ROBOT_DOI_URL,
        "kind": "paired_bars",
        "note_needles": ("28% more care workers", "39% more nurses"),
        "chart_needles": ("+28%", "+39%", "Care workers", "Nurses"),
        "caption_needles": ("part-time or temporary staff",),
        "source_line": "Source: Eggleston et al., 2026",
        "alt": (
            "In a study of Japanese nursing homes using 2017 data, robot adoption "
            "was associated with 28% more care workers and 39% more nurses."
        ),
    },
    {
        "slug": CORAL_SLUG,
        "source_url": NOAA_CORAL_URL,
        "kind": "dot_grid",
        "note_needles": (
            "84% of global coral reef area",
            "exposure to heat stress, not coral death",
        ),
        "chart_needles": ("84%", "84% exposed", "16% remaining reef area"),
        "caption_needles": (
            "This measures exposure to heat stress, not coral death.",
        ),
        "source_line": "Source: NOAA, Jun 2026",
        "alt": (
            "84 of 100 dots are filled: 84% of global coral reef area was exposed "
            "to bleaching-level heat stress between early 2023 and mid-2025. The "
            "other 16 dots represent the remaining 16%. This measures heat-stress "
            "exposure, not coral death."
        ),
    },
    {
        "slug": ELECTRICITY_SLUG,
        "source_url": MISSION_300_URL,
        "kind": "progress_strip",
        "note_needles": ("over 50 million people", "300 million people by 2030"),
        "chart_needles": (
            "Over 50 million",
            "Connected",
            "2030 target: 300 million",
        ),
        "caption_needles": ("The bar shows the reported minimum.",),
        "source_line": "Source: World Bank Group, Jun 2026",
        "alt": (
            "As of June 2026, Mission 300 had connected over 50 million people in "
            "Africa to electricity, toward a target of 300 million people by 2030. "
            "Fewer than 250 million remained to reach that target."
        ),
    },
)


def _seeded(db_path):
    return create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)


def _page(client, slug, **query_string):
    response = client.get(f"/problems/{slug}", query_string=query_string or None)
    assert response.status_code == 200
    return html_lib.unescape(response.get_data(as_text=True)), response


def _note_for(db_path, slug, source_url):
    rows = query(
        db_path,
        "SELECT n.id, n.title, n.content, n.source_url FROM research_notes n "
        "JOIN problems p ON p.id = n.problem_id WHERE p.slug = ? AND n.source_url = ?",
        (slug, source_url),
    )
    assert len(rows) == 1
    return rows[0]


def _chart_html(page: str) -> str:
    match = re.search(
        r'<figure class="finding-chart[^"]*">.*?</figure>',
        page,
        flags=re.S,
    )
    assert match, "finding chart figure missing"
    return match.group(0)


def test_chart_specs_are_stored_as_editable_data():
    specs = load_chart_specs()
    assert CHARTS_PATH.is_file()
    assert len(specs) == 5
    payload = json.loads(CHARTS_PATH.read_text(encoding="utf-8"))
    assert [item["slug"] for item in payload["charts"]] == [page["slug"] for page in CHART_PAGES]


def test_each_finding_chart_renders_with_note_numbers_alt_and_source(db_path):
    app = _seeded(db_path)
    client = app.test_client()
    home_csp = client.get("/").headers["Content-Security-Policy"]
    assert home_csp == BASELINE_CSP

    for page_spec in CHART_PAGES:
        html, response = _page(client, page_spec["slug"])
        assert response.headers["Content-Security-Policy"] == BASELINE_CSP
        note = _note_for(db_path, page_spec["slug"], page_spec["source_url"])
        note_text = f"{note['title']} {note['content']}"
        for needle in page_spec["note_needles"]:
            assert needle in note_text

        chart = _chart_html(html)
        assert f'finding-chart-{page_spec["kind"]}' in chart
        assert 'role="img"' in chart
        assert f'aria-label="{page_spec["alt"]}"' in chart
        assert "<svg" in chart
        assert 'focusable="false"' in chart
        for needle in page_spec["chart_needles"]:
            assert needle in chart
        for needle in page_spec["caption_needles"]:
            assert needle in chart
        assert page_spec["source_line"] in chart
        assert page_spec["source_url"] in chart
        assert "chart.js" not in html.lower()
        assert "cdn." not in chart.lower()

        article = re.search(
            rf'<article class="card note" id="note-{note["id"]}">.*?</article>',
            html,
            flags=re.S,
        )
        assert article, note["id"]
        body = article.group(0)
        content_at = body.find('class="note-content"')
        chart_at = body.find('class="finding-chart')
        source_at = body.find('class="finding-chart-source"')
        assert content_at != -1 and chart_at != -1 and source_at != -1
        assert content_at < chart_at
        assert 'class="small src"' not in body or body.find('class="small src"') > chart_at
        hero = html.split('class="detail-header"', 1)[1].split("</article>", 1)[0]
        assert "finding-chart" not in hero


def test_coral_chart_draws_eighty_four_filled_dots(db_path):
    app = _seeded(db_path)
    html, _response = _page(app.test_client(), CORAL_SLUG)
    chart = _chart_html(html)
    assert chart.count('class="fc-dot-on"') == 84
    assert chart.count('class="fc-dot-off"') == 16


def test_electricity_strip_uses_the_reported_lower_bound(db_path):
    app = _seeded(db_path)
    html, _response = _page(app.test_client(), ELECTRICITY_SLUG)
    chart = _chart_html(html)
    assert 'width="93"' in chart
    assert "Over 50 million" in chart
    assert "over 50 million" in html
    visible = re.search(r'<div aria-hidden="true">(.*?)</div>\s*</div>\s*<figcaption>', chart, flags=re.S)
    assert visible, chart
    visible_html = visible.group(1)
    assert "Over 50 million connected" not in visible_html
    assert "Fewer than 250 million remaining" not in visible_html
    assert ">Connected<" in visible_html
    assert "2030 target: 300 million" in visible_html
    assert "Fewer than 250 million remained to reach that target." in chart


def test_control_problem_page_has_no_finding_chart(db_path):
    app = _seeded(db_path)
    html, _response = _page(app.test_client(), "antimicrobial-resistance")
    assert "finding-chart" not in html


def test_chart_hides_when_note_filter_excludes_the_finding(db_path):
    app = _seeded(db_path)
    html, _response = _page(app.test_client(), CERVICAL_SLUG, type="Bottleneck")
    assert "finding-chart" not in html
    html, _response = _page(app.test_client(), CERVICAL_SLUG, type="Paper")
    assert "finding-chart" in html


def test_chart_hides_when_the_finding_text_changes(db_path):
    app = _seeded(db_path)
    note = _note_for(db_path, CERVICAL_SLUG, LANCET_CERVICAL_DOI_URL)
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "UPDATE research_notes SET content = ? WHERE id = ?",
            ("A curator rewrote this note and removed the Lancet death counts.", note["id"]),
        )
        conn.commit()
    finally:
        conn.close()
    html, _response = _page(app.test_client(), CERVICAL_SLUG)
    assert "finding-chart" not in html


def test_missing_chart_data_renders_no_chart(db_path, monkeypatch, tmp_path):
    missing = tmp_path / "no-charts.json"
    monkeypatch.setattr("app.finding_charts.CHARTS_PATH", missing)
    app = _seeded(db_path)
    html, _response = _page(app.test_client(), CERVICAL_SLUG)
    assert "finding-chart" not in html
    assert "23.1 deaths expected without vaccination, based on past death rates" in html


def _update_note(db_path, note_id, *, title=None, content=None):
    conn = sqlite3.connect(db_path)
    try:
        if title is not None:
            conn.execute("UPDATE research_notes SET title = ? WHERE id = ?", (title, note_id))
        if content is not None:
            conn.execute("UPDATE research_notes SET content = ? WHERE id = ?", (content, note_id))
        conn.commit()
    finally:
        conn.close()


def test_stored_hashes_match_current_seeded_notes(db_path):
    _seeded(db_path)
    specs = {item["id"]: item for item in load_chart_specs()}
    expected = {
        "cervical": (CERVICAL_SLUG, LANCET_CERVICAL_DOI_URL),
        "road": (ROAD_SLUG, WHO_ROAD_2026_URL),
        "care": (CARE_SLUG, CARE_ROBOT_DOI_URL),
        "coral": (CORAL_SLUG, NOAA_CORAL_URL),
        "electricity": (ELECTRICITY_SLUG, MISSION_300_URL),
    }
    for chart_id, (slug, source_url) in expected.items():
        note = _note_for(db_path, slug, source_url)
        digest = note_content_hash(note["title"], note["content"])
        assert specs[chart_id]["note_hash"] == digest


def test_cervical_chart_renders_without_the_unsourced_baseline_years(db_path):
    app = _seeded(db_path)
    html, _response = _page(app.test_client(), CERVICAL_SLUG)
    assert "finding-chart" in html
    assert "compared with 23.1 deaths expected without vaccination, based on past death rates" in html
    assert "2000–2014" not in html
    assert "2000-2014" not in html
    assert "2000 to 2014" not in html
    chart = _chart_html(html)
    assert "Expected deaths are deaths expected without vaccination, based on past death rates." in chart
    assert "compared with 23.1 deaths expected without vaccination, based on past death rates" in chart
    assert "2000–2014" not in chart
    assert "2000 to 2014" not in chart


def test_unchanged_notes_still_show_charts(db_path):
    app = _seeded(db_path)
    client = app.test_client()
    for page_spec in CHART_PAGES:
        html, _response = _page(client, page_spec["slug"])
        assert "finding-chart" in html


def test_body_only_edit_hides_chart(db_path):
    app = _seeded(db_path)
    note = _note_for(db_path, CARE_SLUG, CARE_ROBOT_DOI_URL)
    edited = (note["content"] or "").replace("28% more care workers", "30% more care workers")
    assert edited != note["content"]
    _update_note(db_path, note["id"], content=edited)
    html, _response = _page(app.test_client(), CARE_SLUG)
    assert "finding-chart" not in html
    assert "28% more care workers" in html


def test_title_only_edit_hides_chart(db_path):
    app = _seeded(db_path)
    note = _note_for(db_path, ELECTRICITY_SLUG, MISSION_300_URL)
    _update_note(db_path, note["id"], title="Mission 300 connection update")
    html, _response = _page(app.test_client(), ELECTRICITY_SLUG)
    assert "finding-chart" not in html
    assert "over 50 million people" in html


def test_hedge_removal_hides_chart(db_path):
    app = _seeded(db_path)
    note = _note_for(db_path, CARE_SLUG, CARE_ROBOT_DOI_URL)
    edited = (note["content"] or "").replace("This is one study using 2017 data. ", "")
    assert edited != note["content"]
    _update_note(db_path, note["id"], content=edited)
    html, _response = _page(app.test_client(), CARE_SLUG)
    assert "finding-chart" not in html
    assert "28% more care workers" in html
    assert "39% more nurses" in html


def test_whitespace_only_note_differences_keep_chart(db_path):
    app = _seeded(db_path)
    note = _note_for(db_path, CARE_SLUG, CARE_ROBOT_DOI_URL)
    spaced_title = f"  {note['title'].replace(' ', '  ')}  "
    spaced_body = "\n  " + (note["content"] or "").replace(". ", ".\n\n  ") + "  \n"
    _update_note(db_path, note["id"], title=spaced_title, content=spaced_body)
    html, _response = _page(app.test_client(), CARE_SLUG)
    assert "finding-chart" in html
    assert "+28%" in html


def test_moving_a_word_between_title_and_body_hides_chart(db_path):
    app = _seeded(db_path)
    note = _note_for(db_path, CARE_SLUG, CARE_ROBOT_DOI_URL)
    words = (note["title"] or "").split()
    assert len(words) > 1
    moved = words[-1]
    new_title = " ".join(words[:-1])
    new_body = f"{moved} {note['content'] or ''}"
    assert note_content_hash(note["title"], note["content"]) != note_content_hash(new_title, new_body)
    _update_note(db_path, note["id"], title=new_title, content=new_body)
    html, _response = _page(app.test_client(), CARE_SLUG)
    assert "finding-chart" not in html
    assert moved in html


def test_chart_css_uses_field_atlas_tokens_and_html_labels():
    css = Path(__file__).resolve().parent.parent.joinpath("app", "static", "style.css").read_text()
    assert ".finding-chart-value" in css
    assert "font-family: var(--serif)" in css
    assert ".fc-olive { fill: var(--olive); }" in css
    assert ".fc-terra { fill: var(--terra); }" in css
    assert ".fc-dot-on { fill: var(--terra); }" in css
    assert ".finding-chart-zero-axis" in css
    assert "margin: 0 0 4px;" in css
    assert "color-scheme: light" in css
