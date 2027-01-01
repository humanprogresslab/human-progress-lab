"""Where the gap is: world map pilot pages and share cards."""
from __future__ import annotations

from flask import Blueprint, Response, abort, render_template, request, url_for
from markupsafe import Markup, escape

from .map_cards import (
    HEIGHT,
    WIDTH,
    card_filename,
    country_card_version,
    gap_card_version,
    render_country_card,
    render_gap_card,
)
from .map_data import (
    PROBLEMS,
    PROBLEM_PARAM,
    find_country,
    format_burden,
    format_coverage,
    gap_countries,
    known_iso3,
    known_problem,
    legend_labels,
    problem_rows,
    prose_name,
    resolve_problem,
    resolve_view,
    zambia_example,
)
from .map_geo import fitted_map_size, graticule_path, projected_countries
from .seo import absolute_url

bp = Blueprint("world_map", __name__)

RAMPS = ["#F6E3D3", "#E9BFA3", "#D6916B", "#B8613F", "#85301B"]
INK = "#161614"
PAPER = "#F8F5EE"
NEUTRAL = "#E9E4D9"
ND_FILL = "#EEEBE4"
ND_LINE = "#8C867A"


MAP_PAD = 2


def _svg(problem, view, selected=None, width=1000, height=None, id_prefix="map", interactive=True):
    if height is None:
        width, height = fitted_map_size(width, MAP_PAD)
        height = round(height, 2)
    rows = {row["atlas_name"]: row for row in problem_rows(problem)}
    role = "group" if interactive else "img"
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'role="{role}" aria-label="World map of {escape(PROBLEMS[problem]["name"])}"'
        f'{" class=\"has-selection\"" if selected else ""}>',
        "<defs>",
        f'<pattern id="{id_prefix}nd" width="6" height="6" patternUnits="userSpaceOnUse">'
        f'<rect width="6" height="6" fill="{ND_FILL}"/><circle cx="3" cy="3" r="0.9" fill="{ND_LINE}"/></pattern>',
        f'<pattern id="{id_prefix}gap" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
        f'<rect width="7" height="7" fill="{RAMPS[4]}"/><line x1="0" y1="0" x2="0" y2="7" stroke="{PAPER}" stroke-width="1.1" stroke-opacity="0.55"/></pattern>',
        "</defs>",
        f'<path class="graticule" d="{graticule_path(width, height, pad=MAP_PAD)}" fill="none" stroke="#E6E0D3" stroke-width="0.6"/>',
        '<g class="countries">',
    ]
    country_markup = []
    selected_markup = ""
    selected_d = ""
    for item in projected_countries(width, height, pad=MAP_PAD):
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
        href = (
            url_for("world_map.map_page", problem=PROBLEM_PARAM[problem], view=view, country=iso)
            if interactive and iso
            else ""
        )
        is_selected = bool(selected and row and row["iso3"] == selected)
        classes = []
        if selected and iso and not is_selected:
            classes.append("is-dimmed")
        if is_selected:
            classes.append("is-selected")
            stroke, sw = INK, 2
        class_attr = f' class="{" ".join(classes)}"' if classes else ""
        draw_stroke, draw_sw = (INK, 2) if is_selected else (stroke, sw)
        vector = ' vector-effect="non-scaling-stroke"' if is_selected else ""
        attrs = (
            f'd="{item["d"]}" fill="{fill}" stroke="{draw_stroke}" stroke-width="{draw_sw}" stroke-linejoin="round"'
            f'{class_attr}{vector} '
            f'data-country="{escape(iso)}" data-name="{label}" '
            f'data-cx="{item["cx"]}" data-cy="{item["cy"]}" '
            f'data-stroke="{stroke}" data-sw="{sw}" '
            f'aria-label="{label}"'
        )
        if href:
            markup = f'<a href="{escape(href)}"><path {attrs}><title>{label}</title></path></a>'
        else:
            markup = f'<path {attrs}><title>{label}</title></path>'
        if is_selected:
            selected_markup = markup
            selected_d = item["d"]
        else:
            country_markup.append(markup)
    parts.extend(country_markup)
    if selected_markup:
        parts.append(selected_markup)
    parts.append("</g>")
    # Last SVG child: outlines sit above neighbouring country fills.
    parts.append('<g class="selection-layer" aria-hidden="true" pointer-events="none">')
    if selected_d:
        parts.append(
            f'<path class="selection-outline" d="{selected_d}" fill="none" stroke="{INK}" '
            f'stroke-width="2" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>'
        )
    parts.append("</g>")
    parts.append("</svg>")
    return Markup("".join(parts))


def panel_stat_label(problem, kind):
    labels = {
        "cervical": {"burden": "Deaths", "coverage": "Screening rate"},
        "tb": {"burden": "New cases", "coverage": "Case detection rate"},
        "water": {"burden": "People without safe water", "coverage": "Safe water coverage"},
    }
    return labels[problem][kind]


def panel_stat_value(problem, kind, raw, formatted):
    if formatted is None:
        return "No data"
    if problem == "water" and kind == "burden" and formatted.endswith(" million"):
        return formatted[: -len(" million")]
    return formatted


def peek_burden_value(problem, raw):
    formatted = format_burden(problem, raw)
    return formatted if formatted is not None else "No data"


def peek_coverage_value(problem, raw):
    formatted = format_coverage(problem, raw)
    return formatted if formatted is not None else "No data"


def peek_burden_label(problem):
    return {
        "cervical": "Deaths per 100,000 women",
        "tb": "New cases per 100,000",
        "water": "People without safe water",
    }[problem]


def peek_coverage_label(problem):
    return {
        "cervical": "Women screened",
        "tb": "Case detection",
        "water": "Safe water coverage",
    }[problem]


def peek_announce(problem, row):
    burden = peek_burden_value(problem, row["v"]["burden"])
    coverage = peek_coverage_value(problem, row["v"]["coverage"])
    return (
        f"{row['name']}: {burden} {peek_burden_label(problem).lower()}, "
        f"{coverage} {peek_coverage_label(problem).lower()}."
    )


def panel_stat_unit(problem, kind, raw, formatted):
    if problem == "cervical" and kind == "burden":
        return "per 100,000 women, age-standardized (adjusted for differences in age between countries), 2023"
    if problem == "cervical" and kind == "coverage":
        return "women aged 30–49 screened in the last 5 years, 2022"
    if problem == "tb" and kind == "burden":
        return "new and returning cases per 100,000 people, 2024"
    if problem == "tb" and kind == "coverage":
        return "share of estimated new TB cases that were found and reported, 2024"
    if problem == "water" and kind == "coverage":
        return "with safely managed drinking water, 2024"
    water_def = (
        "Safely managed drinking water: water from a protected source at home, "
        "there when needed, and free from feces and harmful chemicals."
    )
    if formatted and formatted.endswith(" million"):
        return f"million people, 2024. {water_def}"
    return f"people, 2024. {water_def}"


def list_burden_text(problem, raw):
    formatted = format_burden(problem, raw)
    if formatted is None:
        return "No data"
    if problem == "cervical":
        return f"{formatted} deaths per 100,000 women"
    if problem == "tb":
        return f"{formatted} new cases per 100,000"
    if formatted == "0":
        return "0"
    if formatted.endswith(" million"):
        return f"{formatted} people"
    return f"{formatted} people"


def list_coverage_text(problem, raw):
    formatted = format_coverage(problem, raw)
    if formatted is None:
        return "No data"
    if problem == "cervical":
        return f"{formatted} screened"
    if problem == "tb":
        return f"{formatted} case detection"
    return f"{formatted} with safe water"


def sorted_table_rows(rows, view):
    def burden_desc(row):
        burden = row["v"]["burden"]
        return (burden is None, -(burden or 0), row["name"])

    if view == "coverage":
        return sorted(
            rows,
            key=lambda row: (
                row["v"]["coverage"] is None,
                row["v"]["coverage"] if row["v"]["coverage"] is not None else 0,
                row["name"],
            ),
        )
    if view == "gap":
        return sorted(
            rows,
            key=lambda row: (
                0 if row["gap"] else 1,
                row["v"]["burden"] is None,
                -(row["v"]["burden"] or 0),
                row["name"],
            ),
        )
    return sorted(rows, key=burden_desc)


def table_sort_note(view):
    if view == "coverage":
        return "Sorted by coverage, lowest first."
    if view == "gap":
        return "Gap countries first, sorted by burden."
    return "Sorted by burden, highest first."


def table_burden_header(problem):
    if problem == "cervical":
        return "Deaths per 100,000 women"
    return PROBLEMS[problem]["burden_label"]


def table_units_line(problem):
    if problem == "cervical":
        return "Deaths are age-standardized (adjusted for differences in age between countries)."
    if problem == "tb":
        return "Case detection rate: share of estimated new TB cases that were found and reported."
    return (
        "Safely managed drinking water: water from a protected source at home, "
        "there when needed, and free from feces and harmful chemicals."
    )


SHARE_MAP_SUFFIX = " See the Human Progress Lab map:"


SHARE_SOURCE = {
    "cervical": "WHO",
    "tb": "World Bank, WHO",
    "water": "World Bank, WHO/UNICEF",
}

OVERVIEW_RULE = {
    "cervical": "13 or more deaths per 100,000 women and under 20% of women screened",
    "tb": "75 or more new cases per 100,000 people and under 70% of cases found and reported",
    "water": "4 million or more people without safely managed drinking water and coverage under 65%",
}

OVERVIEW_NAME = {
    "cervical": "cervical cancer",
    "tb": "tuberculosis",
    "water": "safe water",
}


def _percent_figure(formatted):
    if formatted is None:
        return None
    if formatted.endswith("%"):
        return formatted[:-1]
    return formatted


def _with_percent(formatted):
    figure = _percent_figure(formatted)
    if figure is None:
        return None
    if formatted.endswith("%") or formatted.endswith("%+"):
        return formatted
    return f"{figure}%"


def country_preview_description(problem, row) -> str:
    meta = PROBLEMS[problem]
    place = prose_name(row["name"])
    burden = format_burden(problem, row["v"]["burden"])
    coverage = format_coverage(problem, row["v"]["coverage"])
    parts = []
    if problem == "cervical":
        if burden is not None:
            parts.append(
                f"{burden} of every 100,000 women in {place} died of cervical cancer in {meta['burden_year']} (age-adjusted rate)."
            )
        if coverage is not None:
            parts.append(
                f"{_with_percent(coverage)} of women aged 30–49 had been screened in the past 5 years ({meta['coverage_year']})."
            )
    elif problem == "tb":
        if burden is not None:
            parts.append(
                f"{burden} of every 100,000 people in {place} fell ill with TB in {meta['burden_year']}."
            )
        if coverage is not None:
            parts.append(
                f"An estimated {_with_percent(coverage)} of cases were found and reported ({meta['coverage_year']})."
            )
    else:
        if burden is not None:
            parts.append(
                f"{burden} people in {place} lacked safely managed drinking water in {meta['burden_year']}."
            )
        if coverage is not None:
            parts.append(f"{_with_percent(coverage)} of people had it.")
    if not parts:
        parts.append(f"Published figures for {place} are incomplete.")
    body = " ".join(parts)
    return f"{body} Source: {SHARE_SOURCE[problem]}."


def country_share_text(problem, row) -> str:
    return f"{country_preview_description(problem, row)}{SHARE_MAP_SUFFIX}"


def overview_preview_description(problem) -> str:
    count = len(gap_countries(problem))
    noun = "country is" if count == 1 else "countries are"
    return (
        f"{count} {noun} in the gap for {OVERVIEW_NAME[problem]}: {OVERVIEW_RULE[problem]}. "
        f"Source: {SHARE_SOURCE[problem]}."
    )


def overview_share_text(problem) -> str:
    return f"{overview_preview_description(problem)}{SHARE_MAP_SUFFIX}"


def _country_card_url(problem, row):
    if not row["iso3"] or not row["has_any"]:
        return ""
    url = url_for("world_map.country_card", problem=PROBLEM_PARAM[problem], iso3=row["iso3"])
    version = country_card_version(problem, row["iso3"])
    return url + ("?v=" + version if version else "")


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
        "card_url": _country_card_url(problem, row),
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
    table = sorted_table_rows(rows, view)
    z_b, z_c = zambia_example()
    if selected_row and selected_row["has_any"]:
        card_path = url_for("world_map.country_card", problem=PROBLEM_PARAM[problem], iso3=selected)
        version = country_card_version(problem, selected)
    else:
        card_path = url_for("world_map.gap_card", problem=PROBLEM_PARAM[problem])
        version = gap_card_version(problem)
    share_image = absolute_url(card_path + ("&" if "?" in card_path else "?") + "v=" + version)
    if selected_row and selected_row["has_any"]:
        share_post = country_share_text(problem, selected_row)
        preview_description = country_preview_description(problem, selected_row)
    else:
        share_post = overview_share_text(problem)
        preview_description = overview_preview_description(problem)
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
        share_post=share_post,
        preview_description=preview_description,
        canonical=canonical,
        card_width=WIDTH,
        card_height=HEIGHT,
        format_burden=format_burden,
        format_coverage=format_coverage,
        panel_stat_label=panel_stat_label,
        panel_stat_value=panel_stat_value,
        panel_stat_unit=panel_stat_unit,
        peek_burden_value=peek_burden_value,
        peek_coverage_value=peek_coverage_value,
        peek_burden_label=peek_burden_label,
        peek_coverage_label=peek_coverage_label,
        peek_announce=peek_announce,
        list_burden_text=list_burden_text,
        list_coverage_text=list_coverage_text,
        table_units_line=table_units_line(problem),
        table_sort_note=table_sort_note(view),
        table_preview=10,
        table_burden_header=table_burden_header(problem),
        prose_name=prose_name,
        hpv_in_panel=bool(problem == "cervical" and selected_row and selected_row["has_any"]),
    )


@bp.get("/map/card/<problem>/<iso3>.png")
def country_card(problem, iso3):
    key = known_problem(problem)
    code = known_iso3(iso3)
    if key is None or code is None:
        abort(404)
    png = render_country_card(key, code)
    if not png:
        abort(404)
    response = Response(png, mimetype="image/png")
    response.headers["Cache-Control"] = "public, max-age=86400"
    response.headers["Content-Disposition"] = f'inline; filename="{card_filename(key, code)}"'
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
