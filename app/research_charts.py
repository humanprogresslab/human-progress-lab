"""Prepare generic research charts from study JSON.

Known types render as maps, small multiples, or forecast comparisons.
An unknown type falls back to an accessible data table and never raises.
"""
from __future__ import annotations

import json
from copy import deepcopy
from functools import lru_cache
from pathlib import Path

CHART_TYPES = (
    "map_small_multiples",
    "country_map",
    "small_multiples",
    "forecast_vs_actual",
)
MAP_BINS = (
    (-10_000, 0, "No rise", "#E9E3D6"),
    (0, 20, "+1% to +20%", "#E8C4B3"),
    (20, 40, "+21% to +40%", "#D49378"),
    (40, 60, "+41% to +60%", "#B85D40"),
    (60, 10_000, "Over +60%", "#8E301D"),
)
WORLD_PATH = Path(__file__).resolve().parent / "data" / "research" / "world-map-paths.json"


def pct_label(value) -> str:
    number = int(value)
    if number < 0:
        return f"−{abs(number)}%"
    if number > 0:
        return f"+{number}%"
    return "0%"


def bin_color(value) -> str:
    number = float(value)
    for low, high, _label, color in MAP_BINS:
        if low < number <= high or (number <= 0 and high == 0):
            return color
    return MAP_BINS[-1][3]


@lru_cache(maxsize=1)
def world_map() -> dict:
    return json.loads(WORLD_PATH.read_text(encoding="utf-8"))


def country_read(country: dict) -> str:
    return (
        f"<b>{country['name']}</b> · median dengue change in past El Niño years "
        f"{pct_label(country['change'])} (range {pct_label(country['low'])} to {pct_label(country['high'])}) "
        "· Historical pattern, not a forecast."
    )


def sparkline(series: list, years: list, shade_years: list) -> dict:
    width, height = 220, 88
    left, right, top, bottom = 4, 4, 6, 18
    plot_w = width - left - right
    plot_h = height - top - bottom
    ymax = 240
    step = plot_w / (len(years) - 1) if len(years) > 1 else plot_w

    def x_at(index: int) -> float:
        return left + index * step

    def y_at(value: float) -> float:
        return top + (1 - float(value) / ymax) * plot_h

    shades = []
    shade = set(shade_years or [])
    for index, year in enumerate(years):
        if year not in shade:
            continue
        x1 = max(left, x_at(index) - step / 2)
        x2 = min(width - right, x_at(index) + step / 2)
        shades.append({"x": f"{x1:.1f}", "w": f"{x2 - x1:.1f}", "y": top, "h": plot_h})
    points = " ".join(f"{x_at(i):.1f},{y_at(value):.1f}" for i, value in enumerate(series))
    return {
        "width": width,
        "height": height,
        "left": left,
        "right": width - right,
        "baseline": f"{y_at(100):.1f}",
        "shades": shades,
        "points": points,
        "year_start": years[0] if years else "",
        "year_end": years[-1] if years else "",
        "label_y": height - 3,
    }


def prepare_countries(countries: list, years: list, shade_years: list) -> list[dict]:
    prepared = []
    for country in countries or []:
        item = dict(country)
        item["change_label"] = pct_label(item.get("change") or 0)
        item["color"] = bin_color(item.get("change") or 0)
        item["read"] = country_read(item)
        item["rank_width"] = f"{max(int(item.get('change') or 0), 0):.1f}%"
        if item.get("series"):
            item["spark"] = sparkline(item["series"], years, shade_years)
        prepared.append(item)
    return prepared


def prepare_map(countries: list) -> dict:
    world = world_map()
    by_name = {(item.get("map_name") or item.get("name")): item for item in countries}
    paths = []
    dots = []
    for geo in world["countries"]:
        hit = by_name.get(geo["name"])
        if hit:
            paths.append(
                {
                    "d": geo["d"],
                    "fill": hit["color"],
                    "interactive": True,
                    "name": hit["name"],
                    "change_label": hit["change_label"],
                    "read": hit["read"],
                }
            )
            dots.append({"cx": geo["c"][0], "cy": geo["c"][1], "fill": hit["color"]})
        else:
            paths.append(
                {
                    "d": geo["d"],
                    "fill": "#ECE7DC",
                    "interactive": False,
                    "name": geo["name"],
                }
            )
    legend = [{"label": label, "color": color} for _low, _high, label, color in MAP_BINS]
    legend.append({"label": "No data shown", "color": ""})
    return {
        "width": world["W"],
        "height": world["H"],
        "paths": paths,
        "dots": dots,
        "legend": legend,
    }


def table_from_chart(chart: dict) -> dict:
    table = chart.get("table")
    if isinstance(table, dict) and table.get("columns") and table.get("rows") is not None:
        return table
    if chart.get("countries"):
        return {
            "columns": ["Country", "Median change", "Range"],
            "rows": [
                [item.get("name"), pct_label(item.get("change") or 0), f"{pct_label(item.get('low') or 0)} to {pct_label(item.get('high') or 0)}"]
                for item in chart["countries"]
            ],
        }
    if chart.get("rows"):
        columns = chart.get("columns") or ["Country", "Forecast", "Observed"]
        rows = []
        for row in chart["rows"]:
            if isinstance(row, dict):
                rows.append([row.get(key) for key in ("country", "forecast", "observed", "result") if key in row or key != "result"])
                if "result" not in row and len(rows[-1]) == 3:
                    pass
            else:
                rows.append(list(row))
        return {"columns": columns, "rows": rows}
    return {"columns": ["Item", "Value"], "rows": []}


def prepare_view(chart: dict, view: dict | None = None) -> dict:
    source = dict(chart)
    if view:
        source.update({key: value for key, value in view.items() if key not in ("id", "label")})
    years = source.get("years") or list(range(2013, 2025))
    shade = source.get("shade_years") or []
    countries = prepare_countries(source.get("countries") or [], years, shade)
    countries_sorted = sorted(countries, key=lambda item: -int(item.get("change") or 0))
    lead_count = int(source.get("lead_count") or 4)
    prepared = {
        "countries": countries_sorted,
        "lead_countries": countries_sorted[:lead_count],
        "years": years,
        "shade_years": shade,
    }
    chart_type = chart.get("type")
    if chart_type in ("map_small_multiples", "country_map"):
        prepared["map"] = prepare_map(countries_sorted)
    if chart_type == "small_multiples":
        names = source.get("country_names")
        if names:
            order = {name: index for index, name in enumerate(names)}
            prepared["multiples"] = sorted(
                [item for item in countries if item["name"] in order],
                key=lambda item: order[item["name"]],
            )
        else:
            prepared["multiples"] = countries_sorted
    if chart_type == "forecast_vs_actual":
        rows = []
        for row in source.get("rows") or []:
            item = dict(row)
            forecast = item.get("forecast")
            observed = item.get("observed")
            item["matched"] = forecast == observed
            item["result"] = item.get("result") or ("Matched" if item["matched"] else "Differed")
            rows.append(item)
        prepared["rows"] = rows
    prepared["table"] = table_from_chart({**source, "countries": countries_sorted, "rows": prepared.get("rows") or source.get("rows")})
    return prepared


def prepare_chart(chart: dict | None) -> dict | None:
    if not chart:
        return None
    prepared = deepcopy(chart)
    chart_type = prepared.get("type") or ""
    prepared["known"] = chart_type in CHART_TYPES
    prepared["render_type"] = chart_type if prepared["known"] else "table"
    views = prepared.get("views")
    if isinstance(views, list) and views:
        prepared_views = []
        for index, view in enumerate(views):
            item = dict(view)
            item["id"] = item.get("id") or f"view-{index + 1}"
            item["label"] = item.get("label") or item["id"]
            item["panel"] = prepare_view(prepared, item)
            prepared_views.append(item)
        prepared["views"] = prepared_views
        prepared["panel"] = prepared_views[0]["panel"]
    else:
        prepared["views"] = []
        prepared["panel"] = prepare_view(prepared)
    if not prepared.get("table"):
        prepared["table"] = prepared["panel"]["table"]
    license_name = prepared.get("csv_license") or ""
    return prepared
