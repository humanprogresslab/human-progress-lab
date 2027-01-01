"""Gap-map module for the three mapped problem pages.

Counts, membership, and the thumbnail come from the same /map data path
(`problem_rows`, `classify`, and the map SVG). Display formatting is
threshold-safe so a rounded figure never contradicts gap membership.
"""
from __future__ import annotations

import math
from functools import lru_cache

from markupsafe import Markup

from .map_data import (
    PROBLEMS,
    PROBLEM_PAGE_SLUGS,
    PROBLEM_PARAM,
    format_burden,
    format_coverage,
    problem_rows,
)
from .world_map import _svg, sorted_table_rows

GAP_PROBLEM_SLUGS = frozenset(PROBLEM_PAGE_SLUGS)

# Gap rules used by /map classify(): burden at/above, coverage strictly under.
GAP_THRESHOLDS = {
    "cervical": {"burden": 13.0, "coverage": 20.0},
    "tb": {"burden": 75.0, "coverage": 70.0},
    "water": {"burden": 4.0, "coverage": 65.0},
}

MODULE_COPY = {
    "cervical": {
        "kicker_label": "Cervical cancer",
        "definition": "In the gap: at least 13 deaths per 100,000 women and fewer than 1 in 5 screened.",
        "legend_phrase": "high death rate and low screening",
        "list_label": "Countries in the gap, highest death rate first",
        "burden_header": "Deaths per 100,000 women (2023)",
        "coverage_header": "Screened (2022)",
        "burden_col": "28%",
        "coverage_col": "24%",
        "source_line": (
            "Deaths: World Health Organization (WHO) Global Health Estimates 2023, age-standardized. "
            "Screening: World Health Organization (WHO) Global Health Observatory, 2022. "
            "“In the gap” is Human Progress Lab analysis."
        ),
        "count_note": None,
        "burden_unit": "deaths per 100,000 women",
        "map_aria": "World map of cervical cancer, gap view.",
    },
    "tb": {
        "kicker_label": "Tuberculosis",
        "definition": (
            "In the gap: at least 75 new cases per 100,000 people and fewer than 70% "
            "of estimated cases found and reported."
        ),
        "legend_phrase": "high TB incidence and low case detection",
        "list_label": "Countries in the gap, highest incidence first",
        "burden_header": "New cases per 100,000 people (2024)",
        "coverage_header": "Cases found (2024)",
        "burden_col": "28%",
        "coverage_col": "24%",
        "source_line": (
            "Source: World Bank, World Health Organization (WHO) Global TB Report, 2024. "
            "“In the gap” is Human Progress Lab analysis."
        ),
        "count_note": None,
        "burden_unit": "new cases per 100,000 people",
        "map_aria": "World map of tuberculosis, gap view.",
    },
    "water": {
        "kicker_label": "Safe water",
        "definition": (
            "In the gap: at least 4 million people without safe water and fewer than 65% "
            "of people with safe water."
        ),
        "legend_phrase": "many people without safe water and low coverage",
        "list_label": "Countries in the gap, most people without safe water first",
        "burden_header": "People without safe water (2024)",
        "coverage_header": "Coverage (2024)",
        "burden_col": "34%",
        "coverage_col": "24%",
        "source_line": (
            "Source: World Bank, World Health Organization (WHO)/United Nations Children's Fund (UNICEF) Joint Monitoring Programme (JMP), 2024. "
            "People without safe water = population × (100% − coverage). "
            "“In the gap” is Human Progress Lab analysis."
        ),
        "count_note": (
            "The count depends on population size, so a large country can rank high. "
            "Read it together with coverage."
        ),
        "burden_unit": "people without safe water",
        "map_aria": "World map of safe water, gap view.",
    },
}

PREVIEW_ROWS = 6
SHOW_ALL_MAX = 8


def _floor_to(value: float, places: int) -> float:
    factor = 10 ** places
    return math.floor(value * factor + 1e-9) / factor


def _parse_burden_display(problem: str, formatted: str | None, raw: float) -> float | None:
    if formatted is None:
        return None
    if problem == "water":
        if formatted.endswith(" million"):
            return float(formatted[: -len(" million")])
        if formatted == "0":
            return 0.0
        try:
            return float(formatted.replace(",", "")) / 1_000_000
        except ValueError:
            return raw
    try:
        return float(formatted.replace(",", ""))
    except ValueError:
        return raw


def _parse_coverage_display(formatted: str | None) -> float | None:
    if formatted is None:
        return None
    text = formatted[:-2] if formatted.endswith("%+") else formatted.rstrip("%")
    try:
        return float(text)
    except ValueError:
        return None


def _burden_contradicts(raw: float, displayed: float, threshold: float) -> bool:
    return (raw >= threshold) != (displayed >= threshold)


def _coverage_contradicts(raw: float, displayed: float, threshold: float) -> bool:
    return (raw < threshold) != (displayed < threshold)


def _format_burden_places(problem: str, value: float, places: int) -> str:
    quantized = _floor_to(value, places)
    if problem == "tb":
        if quantized < 10:
            return f"{quantized:.{places}f}"
        if places == 0:
            return f"{int(quantized):,}"
        return f"{quantized:,.{places}f}"
    if problem == "water":
        if value == 0:
            return "0"
        if value < 0.1:
            people = int(math.floor(value * 1_000_000 + 1e-9))
            return f"{people:,}"
        return f"{quantized:.{places}f} million"
    return f"{quantized:.{places}f}"


def format_module_burden(problem: str, value):
    """Published /map burden format, unless rounding would contradict the gap rule."""
    published = format_burden(problem, value)
    if published is None or value is None:
        return published
    threshold = GAP_THRESHOLDS[problem]["burden"]
    displayed = _parse_burden_display(problem, published, value)
    if displayed is None or not _burden_contradicts(value, displayed, threshold):
        return published
    for places in (1, 2, 3, 4):
        candidate = _format_burden_places(problem, value, places)
        parsed = _parse_burden_display(problem, candidate, value)
        if parsed is not None and not _burden_contradicts(value, parsed, threshold):
            return candidate
    return _format_burden_places(problem, value, 4)


def format_module_coverage(problem: str, value):
    """Published /map coverage format, unless rounding would contradict the gap rule.

    Tunisia safe-water coverage is 64.978…%, which /map currently rounds to 65%.
    That display would contradict gap membership (coverage under 65%), so the
    module shows 64.9%.
    """
    published = format_coverage(problem, value)
    if published is None or value is None:
        return published
    threshold = GAP_THRESHOLDS[problem]["coverage"]
    displayed = _parse_coverage_display(published)
    if displayed is None or not _coverage_contradicts(value, displayed, threshold):
        return published
    for places in (1, 2, 3, 4):
        floored = _floor_to(value, places)
        candidate = f"{floored:.{places}f}%"
        parsed = _parse_coverage_display(candidate)
        if parsed is not None and not _coverage_contradicts(value, parsed, threshold):
            return candidate
    floored = _floor_to(value, 4)
    return f"{floored:.4f}%"


def _gap_rows(problem: str):
    rows = [row for row in sorted_table_rows(problem_rows(problem), "gap") if row["gap"]]
    return rows


def _countries_with_data(problem: str) -> int:
    return sum(1 for row in problem_rows(problem) if row["complete"])


def _row_payload(problem: str, row: dict, rank: int) -> dict:
    burden = row["v"]["burden"]
    coverage = row["v"]["coverage"]
    return {
        "rank": rank,
        "iso3": row["iso3"],
        "name": row["name"],
        "burden_value": burden,
        "coverage_value": coverage,
        "burden_display": format_module_burden(problem, burden),
        "coverage_display": format_module_coverage(problem, coverage),
        "status": "highlighted",
    }


def _thumbnail_svg(problem: str, view: str):
    try:
        svg = _svg(problem, view, id_prefix="gapmap", interactive=False)
    except Exception:
        return None
    if not svg:
        return None
    markup = str(svg)
    if "<svg" not in markup:
        return None
    return Markup(markup)


def _split_rows(rows: list[dict]):
    count = len(rows)
    if count <= SHOW_ALL_MAX:
        return rows, [], 0
    visible = rows[:PREVIEW_ROWS]
    rest = rows[PREVIEW_ROWS:]
    return visible, rest, len(rest)


def build_gap_module(problem: str) -> dict | None:
    """Gap-mode module payload for a /map problem key, or None if nothing to show."""
    if problem not in MODULE_COPY:
        return None
    data_rows = problem_rows(problem)
    if not any(row["has_any"] or row["complete"] for row in data_rows):
        return None
    copy = MODULE_COPY[problem]
    highlighted = _gap_rows(problem)
    payload_rows = [_row_payload(problem, row, index) for index, row in enumerate(highlighted, start=1)]
    visible, rest, more_count = _split_rows(payload_rows)
    map_svg = _thumbnail_svg(problem, "gap")
    map_problem = PROBLEM_PARAM[problem]
    return {
        "problem_slug": PROBLEMS[problem]["slug"],
        "map_problem": map_problem,
        "mode": "gap",
        "kicker_label": copy["kicker_label"],
        "heading": f"{len(highlighted)} countries in the gap" if highlighted else "No countries meet this rule",
        "definition": copy["definition"],
        "legend_phrase": copy["legend_phrase"],
        "list_label": copy["list_label"],
        "burden_header": copy["burden_header"],
        "coverage_header": copy["coverage_header"],
        "burden_col": copy["burden_col"],
        "coverage_col": copy["coverage_col"],
        "highlighted_count": len(highlighted),
        "countries_with_data": _countries_with_data(problem),
        "visible_rows": visible,
        "more_rows": rest,
        "more_count": more_count,
        "map_svg": map_svg,
        "map_aria": copy["map_aria"],
        "map_link": f"/map?problem={map_problem}&view=gap",
        "source_line": copy["source_line"],
        "count_note": copy["count_note"],
        "show_map": map_svg is not None,
    }


def build_burden_only_module(problem: str) -> dict | None:
    """Burden-only fallback. Built for reuse; problem pages must not render it."""
    if problem not in PROBLEMS:
        return None
    rows = [row for row in problem_rows(problem) if row["v"]["burden"] is not None]
    if not rows:
        return None
    ranked = sorted(rows, key=lambda row: (-(row["v"]["burden"] or 0), row["name"]))
    n = max(1, math.ceil(len(ranked) / 5))
    top = ranked[:n]
    cutoff = top[-1]["v"]["burden"]
    copy = MODULE_COPY[problem]
    payload_rows = []
    for index, row in enumerate(top, start=1):
        payload_rows.append({
            "rank": index,
            "iso3": row["iso3"],
            "name": row["name"],
            "burden_value": row["v"]["burden"],
            "coverage_value": row["v"]["coverage"],
            "burden_display": format_module_burden(problem, row["v"]["burden"]),
            "coverage_display": None,
            "status": "highlighted",
        })
    visible, rest, more_count = _split_rows(payload_rows)
    cutoff_display = format_module_burden(problem, cutoff)
    return {
        "problem_slug": PROBLEMS[problem]["slug"],
        "map_problem": PROBLEM_PARAM[problem],
        "mode": "burden_only",
        "kicker_label": copy["kicker_label"],
        "heading": f"Where the burden is highest: {n} countries",
        "definition": (
            f"Highest burden: the fifth of countries with data ({n} of {len(ranked)}) "
            f"with the highest {copy['burden_unit']}, {cutoff_display} or more."
        ),
        "legend_phrase": f"{cutoff_display} or more {copy['burden_unit']}",
        "list_label": f"Highest burden, {copy['list_label'].split(', ', 1)[-1]}",
        "burden_header": copy["burden_header"],
        "coverage_header": None,
        "burden_col": copy["burden_col"],
        "coverage_col": None,
        "highlighted_count": n,
        "countries_with_data": len(ranked),
        "visible_rows": visible,
        "more_rows": rest,
        "more_count": more_count,
        "map_svg": _thumbnail_svg(problem, "burden"),
        "map_aria": f"World map of {copy['kicker_label'].lower()}, burden view.",
        "map_link": f"/map?problem={PROBLEM_PARAM[problem]}&view=burden",
        "source_line": copy["source_line"].replace("“In the gap” is Human Progress Lab analysis.", "").strip(),
        "count_note": copy["count_note"],
        "show_map": True,
        "top_group": {"kind": "top_fifth", "n": n, "cutoff": cutoff},
    }


@lru_cache(maxsize=8)
def module_for_problem_slug(slug: str | None) -> dict | None:
    """Return the approved gap module for a problem page slug, else None.

    Burden-only mode is intentionally unused here: it is not approved to render.
    """
    problem = PROBLEM_PAGE_SLUGS.get((slug or "").strip())
    if problem is None:
        return None
    module = build_gap_module(problem)
    if module is None or module["mode"] != "gap":
        return None
    return module
