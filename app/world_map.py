"""Where the gap is: world map pilot pages and share cards."""
from __future__ import annotations

import hashlib

from flask import Blueprint, Response, abort, render_template, request, url_for
from markupsafe import Markup, escape

from .map_cards import HEIGHT, WIDTH, card_filename, render_country_card, render_gap_card
from .map_data import (
    PROBLEMS,
    PROBLEM_PARAM,
    find_country,
    format_burden,
    format_coverage,
    gap_countries,
    known_problem,
    legend_labels,
    problem_rows,
    resolve_problem,
    resolve_view,
    zambia_example,
)
from .map_geo import graticule_path, projected_countries
from .seo import absolute_url

bp = Blueprint("world_map", __name__)

RAMPS = ["#F6E3D3", "#E9BFA3", "#D6916B", "#B8613F", "#85301B"]
INK = "#161614"
PAPER = "#F8F5EE"
NEUTRAL = "#E9E4D9"
ND_FILL = "#EEEBE4"
ND_LINE = "#8C867A"


def _svg(problem, view, selected=None, width=1000, height=520, id_prefix="map"):
    rows = {row["atlas_name"]: row for row in problem_rows(problem)}
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'role="group" aria-label="World map of {escape(PROBLEMS[problem]["name"])}">',
        "<defs>",
        f'<pattern id="{id_prefix}nd" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
        f'<rect width="6" height="6" fill="{ND_FILL}"/><line x1="0" y1="0" x2="0" y2="6" stroke="{ND_LINE}" stroke-width="1.3"/></pattern>',
        f'<pattern id="{id_prefix}gap" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
        f'<rect width="7" height="7" fill="{RAMPS[4]}"/><line x1="0" y1="0" x2="0" y2="7" stroke="{PAPER}" stroke-width="1.1" stroke-opacity="0.55"/></pattern>',
        "</defs>",
        f'<path d="{graticule_path(width, height)}" fill="none" stroke="#E6E0D3" stroke-width="0.6"/>',
    ]
    selected_overlay = ""
    for item in projected_countries(width, height):
        row = rows.get(item["name"])
        fill, stroke, sw = f"url(#{id_prefix}nd)", PAPER, 0.6
        if row:
            if view == "burden":
                fill = f"url(#{id_prefix}nd)" if row["b"] is None else RAMPS[row["b"]]
            elif view == "coverage":
                fill = f"url(#{id_prefix}nd)" if row["c"] is None else RAMPS[row["c"]]
            elif not row["complete"]:
                fill = f"url(#{id_prefix}nd)"
            elif row["gap"]:
                fill, stroke, sw = f"url(#{id_prefix}gap)", INK, 0.9
            else:
                fill = NEUTRAL
        iso = (row or {}).get("iso3") or ""
        name = (row or {}).get("name") or item["name"]
        label = escape(name)
        href = url_for("world_map.map_page", problem=PROBLEM_PARAM[problem], view=view, country=iso) if iso else ""
        attrs = (
            f'd="{item["d"]}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" '
            f'data-country="{escape(iso)}" data-name="{label}" tabindex="0" role="button" '
            f'aria-label="{label}"'
        )
        if href:
            parts.append(f'<a href="{escape(href)}"><path {attrs}><title>{label}</title></path></a>')
        else:
            parts.append(f'<path {attrs}><title>{label}</title></path>')
        if selected and row and row["iso3"] == selected:
            selected_overlay = (
                f'<path d="{item["d"]}" fill="{fill}" stroke="{PAPER}" stroke-width="4" stroke-linejoin="round"/>'
                f'<path d="{item["d"]}" fill="none" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>'
            )
    parts.append(selected_overlay)
    parts.append("</svg>")
    return Markup("".join(parts))


def _panel_payload(problem, row):
    meta = PROBLEMS[problem]
    values = row["v"]
    return {
        "iso3": row["iso3"],
        "name": row["name"],
        "burden": format_burden(problem, values["burden"]),
        "coverage": format_coverage(problem, values["coverage"]),
        "burden_raw": values["burden"],
        "coverage_raw": values["coverage"],
        "hpv": values.get("hpv"),
        "gap": row["gap"],
        "complete": row["complete"],
        "has_any": row["has_any"],
        "src_b": meta["src_b"],
        "src_c": meta["src_c"],
        "problem_url": url_for("main.problem_detail", problem_ref=meta["slug"]),
        "contribute_url": url_for(
            "main.problem_detail",
            problem_ref=meta["slug"],
            country=row["name"],
            _anchor="new-thread",
        ),
        "suggest_url": url_for("submissions.suggest", problem=meta["slug"], country=row["name"]),
        "card_url": url_for("world_map.country_card", problem=PROBLEM_PARAM[problem], iso3=row["iso3"]) if row["iso3"] else "",
        "share_url": absolute_url(
            url_for("world_map.map_page", problem=PROBLEM_PARAM[problem], country=row["iso3"])
        ) if row["iso3"] else "",
        "download_name": card_filename(problem, row["iso3"]) if row["iso3"] else "",
    }


@bp.get("/map")
def map_page():
    problem = resolve_problem(request.args.get("problem"))
    view = resolve_view(request.args.get("view"))
    country = find_country(request.args.get("country"))
    selected = country["iso3"] if country else None
    rows = problem_rows(problem)
    selected_row = next((row for row in rows if row["iso3"] == selected), None) if selected else None
    meta = PROBLEMS[problem]
    table = sorted(
        rows,
        key=lambda row: (
            row["v"]["burden"] is None,
            -(row["v"]["burden"] or 0),
            row["name"],
        ),
    )
    z_b, z_c = zambia_example()
    if selected_row and selected_row["has_any"]:
        card_png = render_country_card(problem, selected)
        card_path = url_for("world_map.country_card", problem=PROBLEM_PARAM[problem], iso3=selected)
    else:
        card_png = render_gap_card(problem)
        card_path = url_for("world_map.gap_card", problem=PROBLEM_PARAM[problem])
    version = hashlib.sha256(card_png).hexdigest()[:20]
    share_image = absolute_url(card_path + ("&" if "?" in card_path else "?") + "v=" + version)
    canonical_kw = {}
    if problem != "cervical" or selected:
        canonical_kw["problem"] = PROBLEM_PARAM[problem]
    if selected:
        canonical_kw["country"] = selected
    canonical = absolute_url(url_for("world_map.map_page", **canonical_kw) if canonical_kw else url_for("world_map.map_page"))
    return render_template(
        "map.html",
        problem=problem,
        view=view,
        meta=meta,
        problems=PROBLEMS,
        problem_param=PROBLEM_PARAM,
        rows=rows,
        table=table,
        selected=selected_row,
        selected_payload=_panel_payload(problem, selected_row) if selected_row else None,
        svg=_svg(problem, view, selected),
        legend_labels=legend_labels(problem, view) if view != "gap" else [],
        zambia_burden=z_b,
        zambia_coverage=z_c,
        gap_count=len(gap_countries(problem)),
        share_image=share_image,
        canonical=canonical,
        card_width=WIDTH,
        card_height=HEIGHT,
        format_burden=format_burden,
        format_coverage=format_coverage,
    )


@bp.get("/map/card/<problem>/<iso3>.png")
def country_card(problem, iso3):
    key = known_problem(problem)
    if key is None:
        abort(404)
    png = render_country_card(key, iso3.upper())
    if not png:
        abort(404)
    response = Response(png, mimetype="image/png")
    response.headers["Cache-Control"] = "public, max-age=86400"
    response.headers["Content-Disposition"] = f'inline; filename="{card_filename(key, iso3.upper())}"'
    return response


@bp.get("/map/card/<problem>.png")
def gap_card(problem):
    key = known_problem(problem)
    if key is None:
        abort(404)
    png = render_gap_card(key)
    response = Response(png, mimetype="image/png")
    response.headers["Cache-Control"] = "public, max-age=86400"
    return response
