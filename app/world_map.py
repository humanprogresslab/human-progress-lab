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
from .share import TWEET_TEXT_LIMIT

bp = Blueprint("world_map", __name__)

RAMPS = ["#F6E3D3", "#E9BFA3", "#D6916B", "#B8613F", "#85301B"]
INK = "#161614"
PAPER = "#F8F5EE"
NEUTRAL = "#E9E4D9"
ND_FILL = "#EEEBE4"
ND_LINE = "#8C867A"


MAP_PAD = 2


def _svg(problem, view, selected=None, width=1000, height=None, id_prefix="map"):
    if height is None:
        width, height = fitted_map_size(width, MAP_PAD)
        height = round(height, 2)
    rows = {row["atlas_name"]: row for row in problem_rows(problem)}
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'role="group" aria-label="World map of {escape(PROBLEMS[problem]["name"])}">',
        "<defs>",
        f'<pattern id="{id_prefix}nd" width="6" height="6" patternUnits="userSpaceOnUse">'
        f'<rect width="6" height="6" fill="{ND_FILL}"/><circle cx="3" cy="3" r="0.9" fill="{ND_LINE}"/></pattern>',
        f'<pattern id="{id_prefix}gap" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
        f'<rect width="7" height="7" fill="{RAMPS[4]}"/><line x1="0" y1="0" x2="0" y2="7" stroke="{PAPER}" stroke-width="1.1" stroke-opacity="0.55"/></pattern>',
        "</defs>",
        f'<path d="{graticule_path(width, height, pad=MAP_PAD)}" fill="none" stroke="#E6E0D3" stroke-width="0.6"/>',
    ]
    selected_overlay = ""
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
        href = url_for("world_map.map_page", problem=PROBLEM_PARAM[problem], view=view, country=iso) if iso else ""
        attrs = (
            f'd="{item["d"]}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" '
            f'data-country="{escape(iso)}" data-name="{label}" '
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


def _capitalize_sentence(text: str) -> str:
    text = (text or "").strip()
    if not text:
        return text
    return text[0].upper() + text[1:]


def _fit_share_text(text: str) -> str:
    if len(text) <= TWEET_TEXT_LIMIT:
        return text
    budget = TWEET_TEXT_LIMIT - len(SHARE_MAP_SUFFIX)
    body = text[: -len(SHARE_MAP_SUFFIX)] if text.endswith(SHARE_MAP_SUFFIX) else text
    clipped = body[: max(0, budget - 1)].rsplit(" ", 1)[0].rstrip(".,;:")
    return _capitalize_sentence(clipped) + "." + SHARE_MAP_SUFFIX


SHARE_SOURCE = {
    "cervical": "WHO data",
    "tb": "World Bank and WHO data",
    "water": "World Bank and WHO data",
}


def _label_clause(label, value, year):
    return f"{label[0].lower() + label[1:]}: {value} ({year})"


def _country_share_clauses(problem, row, compact=False):
    meta = PROBLEMS[problem]
    burden = format_burden(problem, row["v"]["burden"])
    coverage = format_coverage(problem, row["v"]["coverage"])
    clauses = []
    if compact or problem == "water":
        if burden is not None:
            clauses.append(_label_clause(meta["burden_label"], burden, meta["burden_year"]))
        if coverage is not None:
            clauses.append(_label_clause(meta["coverage_label"], coverage, meta["coverage_year"]))
        return clauses
    if problem == "cervical":
        if burden is not None:
            clauses.append(
                f"cervical cancer killed {burden} per 100,000 women in {meta['burden_year']} (age-standardized)"
            )
        if coverage is not None:
            clauses.append(
                f"{coverage} of women aged 30–49 had been screened in the last 5 years ({meta['coverage_year']})"
            )
    else:
        if burden is not None:
            clauses.append(
                f"the country had {burden} new TB cases per 100,000 people in {meta['burden_year']}"
            )
        if coverage is not None:
            clauses.append(f"the case detection rate was {coverage} ({meta['coverage_year']})")
    return clauses


def _country_share_sentence(problem, row, compact=False) -> str:
    place = prose_name(row["name"])
    clauses = _country_share_clauses(problem, row, compact=compact)
    joiner = "; " if compact and problem == "water" else ", and "
    if len(clauses) == 2:
        if compact and problem == "water":
            left = clauses[0].replace(": ", " ", 1)
            right = clauses[1].replace(": ", " ", 1)
            body = f"In {place}, {left}; {right}"
        else:
            body = f"In {place}, {clauses[0]}{joiner}{clauses[1]}"
    elif clauses:
        clause = clauses[0].replace(": ", " ", 1) if compact and problem == "water" else clauses[0]
        body = f"In {place}, {clause}"
    else:
        body = f"In {place}, the published figures are incomplete"
    sentence = _capitalize_sentence(f"{body}, per {SHARE_SOURCE[problem]}.")
    return sentence + SHARE_MAP_SUFFIX


def country_share_text(problem, row) -> str:
    text = _country_share_sentence(problem, row)
    if len(text) <= TWEET_TEXT_LIMIT:
        return text
    compact = _country_share_sentence(problem, row, compact=True)
    if len(compact) <= TWEET_TEXT_LIMIT:
        return compact
    # Keep labels, years, and source; drop only the word "per" if the long name still overflows.
    tighter = compact.replace(", per ", ", ", 1)
    if len(tighter) <= TWEET_TEXT_LIMIT:
        return tighter
    return _fit_share_text(tighter)


def overview_share_text(problem) -> str:
    meta = PROBLEMS[problem]
    count = len(gap_countries(problem))
    definition = meta["gap_definition"]
    prefix = "A country is in the gap with "
    rule = definition[len(prefix):].rstrip(".") if definition.startswith(prefix) else definition.rstrip(".")
    noun = "country is" if count == 1 else "countries are"
    sentence = _capitalize_sentence(
        f"{count} {noun} in the gap for {meta['name'].lower()}: {rule}, per {meta['analysis_of']}."
    )
    return _fit_share_text(sentence + SHARE_MAP_SUFFIX)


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
    else:
        share_post = overview_share_text(problem)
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
        canonical=canonical,
        card_width=WIDTH,
        card_height=HEIGHT,
        format_burden=format_burden,
        format_coverage=format_coverage,
        panel_stat_label=panel_stat_label,
        panel_stat_value=panel_stat_value,
        panel_stat_unit=panel_stat_unit,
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
