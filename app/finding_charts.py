"""Small finding charts for selected problem-page notes.

Chart specs live in ``data/finding_charts.json`` so curators can edit labels,
captions, and values without changing templates. A chart renders only when the
matching note is visible and still contains the required finding phrases.
Missing or invalid data yields no chart.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

from .config import BASE_DIR

log = logging.getLogger("hpl.finding_charts")

CHARTS_PATH = BASE_DIR / "data" / "finding_charts.json"

BAR_PLOT_START = 1
BAR_PLOT_WIDTH = 558
DIVERGING_ZERO_X = 280
DIVERGING_HALF_WIDTH = 279
DOT_COLS = 20
DOT_ROWS = 5


def _round(value: float):
    rounded = round(float(value), 2)
    if rounded == int(rounded):
        return int(rounded)
    return rounded


def load_chart_specs(path: Path | None = None) -> list[dict]:
    target = path or CHARTS_PATH
    try:
        payload = json.loads(target.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    except (OSError, json.JSONDecodeError) as exc:
        log.warning("Finding chart data could not be read: %s", exc)
        return []
    charts = payload.get("charts") if isinstance(payload, dict) else None
    if not isinstance(charts, list):
        return []
    return [item for item in charts if isinstance(item, dict)]


def _note_text(note) -> str:
    title = note["title"] if note["title"] is not None else ""
    content = note["content"] if note["content"] is not None else ""
    return f"{title} {content}"


def _phrases_present(note, phrases) -> bool:
    if not phrases:
        return False
    text = _note_text(note)
    return all(isinstance(phrase, str) and phrase and phrase in text for phrase in phrases)


def _needles_present(note, needles) -> bool:
    if not needles:
        return True
    text = _note_text(note)
    return all(isinstance(needle, str) and needle and needle in text for needle in needles)


def _paired_rows(spec: dict, note) -> list[dict] | None:
    rows = spec.get("rows")
    scale_max = spec.get("scale_max")
    if not isinstance(rows, list) or not rows or not isinstance(scale_max, (int, float)) or scale_max <= 0:
        return None
    prepared = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            return None
        value = row.get("value")
        label = row.get("value_label")
        name = row.get("name")
        tone = row.get("tone")
        if not isinstance(value, (int, float)) or not label or not name or tone not in ("olive", "terra"):
            return None
        if not _needles_present(note, row.get("note_needles") or []):
            return None
        width = 0 if value == 0 else _round(abs(value) / scale_max * BAR_PLOT_WIDTH)
        prepared.append({
            "index": index,
            "value": value,
            "value_label": label,
            "name": name,
            "tone": tone,
            "x": BAR_PLOT_START,
            "width": width,
            "show_bar": value != 0,
        })
    return prepared


def _diverging_rows(spec: dict, note) -> list[dict] | None:
    rows = spec.get("rows")
    scale_max = spec.get("scale_max")
    if not isinstance(rows, list) or not rows or not isinstance(scale_max, (int, float)) or scale_max <= 0:
        return None
    prepared = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            return None
        value = row.get("value")
        label = row.get("value_label")
        name = row.get("name")
        tone = row.get("tone")
        if not isinstance(value, (int, float)) or not label or not name or tone not in ("olive", "terra"):
            return None
        if not _needles_present(note, row.get("note_needles") or []):
            return None
        length = 0 if value == 0 else _round(abs(value) / scale_max * DIVERGING_HALF_WIDTH)
        if value < 0:
            x = _round(DIVERGING_ZERO_X - length)
        else:
            x = DIVERGING_ZERO_X
        prepared.append({
            "index": index,
            "value": value,
            "value_label": label,
            "name": name,
            "tone": tone,
            "x": x,
            "width": length,
            "show_bar": value != 0,
        })
    return prepared


def _dot_grid(spec: dict) -> list[dict] | None:
    filled = spec.get("filled")
    total = spec.get("total")
    if not isinstance(filled, int) or not isinstance(total, int):
        return None
    if filled < 0 or total <= 0 or filled > total or total != DOT_COLS * DOT_ROWS:
        return None
    dots = []
    for index in range(total):
        col = index % DOT_COLS
        row = index // DOT_COLS
        dots.append({
            "cx": 10 + 20 * col,
            "cy": 10 + 20 * row,
            "on": index < filled,
        })
    return dots


def _progress_strip(spec: dict) -> dict | None:
    value = spec.get("value")
    scale_max = spec.get("scale_max")
    if not isinstance(value, (int, float)) or not isinstance(scale_max, (int, float)) or scale_max <= 0:
        return None
    if value < 0 or value > scale_max:
        return None
    width = 0 if value == 0 else _round(value / scale_max * BAR_PLOT_WIDTH)
    rest_x = _round(BAR_PLOT_START + width)
    rest_width = _round(BAR_PLOT_START + BAR_PLOT_WIDTH - rest_x)
    return {
        "x": BAR_PLOT_START,
        "width": width,
        "show_bar": value != 0,
        "rest_x": rest_x,
        "rest_width": rest_width,
        "show_rest": rest_width > 0,
    }


def prepare_chart(spec: dict, note, note_id) -> dict | None:
    kind = spec.get("kind")
    chart_id = spec.get("id")
    source_url = spec.get("source_url")
    caption = spec.get("caption")
    source_line = spec.get("source_line")
    alt = spec.get("alt")
    if not all(isinstance(item, str) and item for item in (kind, chart_id, source_url, caption, source_line, alt)):
        return None
    if not _phrases_present(note, spec.get("required_phrases")):
        return None

    chart = {
        "id": chart_id,
        "kind": kind,
        "source_url": source_url,
        "caption": caption,
        "source_line": source_line,
        "alt": alt,
        "pattern_prefix": f"fc-{chart_id}-{note_id}",
        "big_number": spec.get("big_number") or "",
        "big_label": spec.get("big_label") or "",
        "footer_left": spec.get("footer_left") or "",
        "footer_right": spec.get("footer_right") or "",
        "row_left": spec.get("row_left") or "",
        "row_right": spec.get("row_right") or "",
        "rows": [],
        "dots": [],
        "strip": None,
    }

    if kind == "paired_bars":
        rows = _paired_rows(spec, note)
        if rows is None:
            return None
        chart["rows"] = rows
    elif kind == "diverging_bars":
        rows = _diverging_rows(spec, note)
        if rows is None:
            return None
        chart["rows"] = rows
    elif kind == "dot_grid":
        dots = _dot_grid(spec)
        if dots is None or not chart["big_number"]:
            return None
        chart["dots"] = dots
    elif kind == "progress_strip":
        strip = _progress_strip(spec)
        if strip is None or not chart["big_number"]:
            return None
        chart["strip"] = strip
    else:
        return None
    return chart


def charts_for_notes(slug: str, notes, path: Path | None = None) -> dict:
    """Map note id to a prepared chart for visible notes on this problem."""
    if not slug or not notes:
        return {}
    specs = [spec for spec in load_chart_specs(path) if spec.get("slug") == slug]
    if not specs:
        return {}
    by_source = {}
    for spec in specs:
        source = spec.get("source_url")
        if isinstance(source, str) and source:
            by_source[source] = spec
    prepared = {}
    for note in notes:
        source = note["source_url"]
        spec = by_source.get(source)
        if spec is None:
            continue
        chart = prepare_chart(spec, note, note["id"])
        if chart is not None:
            prepared[note["id"]] = chart
    return prepared
