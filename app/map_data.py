"""Load vendored map indicators and classify countries for the gap views."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from .map_geo import country_shapes

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "map"

PROBLEM_ALIASES = {
    "cervical": "cervical",
    "cervical-cancer": "cervical",
    "tb": "tb",
    "tuberculosis": "tb",
    "water": "water",
    "safe-water": "water",
}
PROBLEM_PARAM = {
    "cervical": "cervical-cancer",
    "tb": "tuberculosis",
    "water": "safe-water",
}
PROBLEM_PAGE_SLUGS = {
    "eliminating-cervical-cancer-through-hpv-vaccination-and-screening": "cervical",
    "finding-undiagnosed-tuberculosis-with-ai-reading-of-chest-x-rays": "tb",
    "safe-drinking-water-and-sanitation-access": "water",
}
VIEWS = ("gap", "burden", "coverage")

BREAKS = {
    "cervical": {"burden": [3, 8, 13, 26], "coverage": [10, 20, 50, 80]},
    "tb": {"burden": [10, 35, 75, 190], "coverage": [65, 70, 77, 86]},
    "water": {"burden": [0.1, 0.5, 4, 20], "coverage": [35, 65, 87, 99]},
}

# One display-name map. "short" is for table rows, panel headings, and share cards.
# "sentence" is for helper copy and adds "the" where English needs it.
# Atlas and WHO source names stay unchanged in the data files.
DISPLAY_NAMES = {
    "Dem. Rep. Congo": {"short": "Democratic Republic of the Congo", "sentence": "the Democratic Republic of the Congo"},
    "S. Sudan": {"short": "South Sudan", "sentence": "South Sudan"},
    "Central African Rep.": {"short": "Central African Republic", "sentence": "the Central African Republic"},
    "W. Sahara": {"short": "Western Sahara", "sentence": "Western Sahara"},
    "Bosnia and Herz.": {"short": "Bosnia and Herzegovina", "sentence": "Bosnia and Herzegovina"},
    "Dominican Rep.": {"short": "Dominican Republic", "sentence": "the Dominican Republic"},
    "Eq. Guinea": {"short": "Equatorial Guinea", "sentence": "Equatorial Guinea"},
    "Solomon Is.": {"short": "Solomon Islands", "sentence": "the Solomon Islands"},
    "Falkland Is.": {"short": "Falkland Islands", "sentence": "Falkland Islands"},
    "United States of America": {"short": "United States", "sentence": "the United States"},
    "United Kingdom": {"short": "United Kingdom", "sentence": "the United Kingdom"},
    "United Arab Emirates": {"short": "United Arab Emirates", "sentence": "the United Arab Emirates"},
    "Czechia": {"short": "Czech Republic", "sentence": "the Czech Republic"},
    "Philippines": {"short": "Philippines", "sentence": "the Philippines"},
    "Netherlands": {"short": "Netherlands", "sentence": "the Netherlands"},
    "Gambia": {"short": "Gambia", "sentence": "the Gambia"},
    "Bahamas": {"short": "Bahamas", "sentence": "the Bahamas"},
    "Iran": {"short": "Iran", "sentence": "Iran"},
    "Russia": {"short": "Russia", "sentence": "Russia"},
    "Vietnam": {"short": "Vietnam", "sentence": "Vietnam"},
    "Tanzania": {"short": "Tanzania", "sentence": "Tanzania"},
    "Bolivia": {"short": "Bolivia", "sentence": "Bolivia"},
    "Laos": {"short": "Laos", "sentence": "Laos"},
    "Syria": {"short": "Syria", "sentence": "Syria"},
    "South Korea": {"short": "South Korea", "sentence": "South Korea"},
    "North Korea": {"short": "North Korea", "sentence": "North Korea"},
    "Moldova": {"short": "Moldova", "sentence": "Moldova"},
    "Venezuela": {"short": "Venezuela", "sentence": "Venezuela"},
    "Brunei": {"short": "Brunei", "sentence": "Brunei"},
    "Comoros": {"short": "Comoros", "sentence": "the Comoros"},
    "Maldives": {"short": "Maldives", "sentence": "the Maldives"},
    "Marshall Islands": {"short": "Marshall Islands", "sentence": "the Marshall Islands"},
    "Micronesia": {"short": "Micronesia", "sentence": "Micronesia"},
    "Micronesia (Federated States of)": {"short": "Micronesia", "sentence": "Micronesia"},
}

NO_ISO_KEYS = {
    "N. Cyprus": "XNC",
    "Somaliland": "XSL",
    "Kosovo": "XKX",
}

PROBLEMS = {
    "cervical": {
        "name": "Cervical cancer",
        "slug": "eliminating-cervical-cancer-through-hpv-vaccination-and-screening",
        "link_label": "See the problem page →",
        "burden_label": "Deaths per 100,000 women, age-standardized",
        "burden_year": "2023",
        "coverage_name": "Screening rate",
        "coverage_label": "Women aged 30–49 screened in the last 5 years",
        "coverage_year": "2022",
        "src_b": "Source: World Health Organization. Global Health Estimates 2023.",
        "src_c": "Source: World Health Organization. Global Health Observatory: cervical cancer screening, 2022.",
        "burden_legend": "Cervical cancer deaths per 100,000 women, age-standardized (adjusted for differences in age between countries), 2023",
        "coverage_legend": "Women aged 30–49 screened for cervical cancer in the last 5 years, %, 2022",
        "explain_burden": "Darker countries have a higher cervical cancer death rate.",
        "explain_coverage": "Darker countries have a lower screening rate, so darker means fewer women are screened.",
        "gap_rule": "high death rate and low screening",
        "gap_legend": "High death rate and low screening",
        "gap_definition": "A country is in the gap with 13 or more deaths per 100,000 women and under 20% of women screened.",
        "foot_src": "Source: World Health Organization. Global Health Estimates 2023. World Health Organization. Global Health Observatory: cervical cancer screening, 2022.",
        "analysis_of": "WHO data",
        "legend_gap_note": "Deaths 2023 · screening 2022",
        "card_tag": "CERVICAL CANCER",
        "card_gap": "Gap: 13+ deaths per 100,000 women and under 20% screened.",
        "share_headline": "Where cervical cancer deaths are highest, screening is often low.",
    },
    "tb": {
        "name": "Tuberculosis",
        "slug": "finding-undiagnosed-tuberculosis-with-ai-reading-of-chest-x-rays",
        "link_label": "Related problem →",
        "burden_label": "New cases per 100,000 people",
        "burden_year": "2024",
        "coverage_name": "Case detection rate",
        "coverage_label": "Case detection rate",
        "coverage_year": "2024",
        "src_b": "Source: World Bank, WHO Global TB Report, 2024",
        "src_c": "Source: World Bank, WHO Global TB Report, 2024",
        "burden_legend": "Tuberculosis (TB) incidence: new and returning cases per 100,000 people, 2024",
        "coverage_legend": "TB case detection rate (share of estimated new TB cases that were found and reported), %, 2024",
        "explain_burden": "Darker countries have more new tuberculosis cases per 100,000 people.",
        "explain_coverage": "Darker countries have a lower case detection rate, so darker means fewer estimated cases were found and notified.",
        "gap_rule": "high TB incidence and low case detection",
        "gap_legend": "High TB incidence and low case detection",
        "gap_definition": "A country is in the gap with 75 or more new cases per 100,000 people and case detection under 70%.",
        "foot_src": "Source: World Bank, WHO Global TB Report, 2024.",
        "analysis_of": "World Bank data",
        "legend_gap_note": "Data 2024",
        "card_tag": "TUBERCULOSIS",
        "card_gap": "Gap: 75+ new cases per 100,000 people and case detection under 70%.",
        "share_headline": "Where tuberculosis is common, many cases still go undetected.",
    },
    "water": {
        "name": "Safe water",
        "slug": "safe-drinking-water-and-sanitation-access",
        "link_label": "See the problem page →",
        "burden_label": "People without safely managed drinking water",
        "burden_year": "2024",
        "coverage_name": "Safe water coverage",
        "coverage_label": "People with safely managed drinking water",
        "coverage_year": "2024",
        "src_b": "Source: World Bank, WHO/UNICEF JMP, 2024",
        "src_c": "Source: World Bank, WHO/UNICEF JMP, 2024",
        "burden_legend": "People without safely managed drinking water (water from a protected source at home, there when needed, and free from feces and harmful chemicals), millions, 2024",
        "coverage_legend": "People with safely managed drinking water (water from a protected source at home, there when needed, and free from feces and harmful chemicals), %, 2024",
        "explain_burden": "Darker countries have more people without safely managed drinking water.",
        "explain_coverage": "Darker countries have lower safe water coverage, so darker means fewer people have safely managed drinking water.",
        "gap_rule": "many people without safe water and low coverage",
        "gap_legend": "Many people without safe water and low coverage",
        "gap_definition": "A country is in the gap with 4 million or more people without safe water and coverage under 65%.",
        "foot_src": "Source: World Bank, WHO/UNICEF JMP, 2024.",
        "analysis_of": "World Bank data",
        "legend_gap_note": "Data 2024",
        "card_tag": "SAFE WATER",
        "card_gap": "Gap: 4 million+ people without safe water and coverage under 65%.",
        "share_headline": "Where many people lack safe water, coverage is often low.",
    },
}


def _load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def datasets():
    return {
        "deaths": _load("cervical_deaths.json"),
        "screen": _load("cervical_screening.json"),
        "hpv": _load("hpv_coverage.json"),
        "tb": _load("tb_incidence.json"),
        "det": _load("tb_detection.json"),
        "water": _load("water_safely_managed.json"),
        "pop": _load("population.json"),
        "iso": _load("iso3166.json")["values"],
        "manifest": _load("manifest.json"),
    }


def resolve_problem(raw: str | None) -> str:
    key = (raw or "cervical-cancer").strip().lower()
    return PROBLEM_ALIASES.get(key) or PROBLEM_PAGE_SLUGS.get(key, "cervical")


def known_problem(raw: str | None) -> str | None:
    key = (raw or "").strip().lower()
    return PROBLEM_ALIASES.get(key) or PROBLEM_PAGE_SLUGS.get(key)


def resolve_view(raw: str | None) -> str:
    view = (raw or "gap").strip().lower()
    return view if view in VIEWS else "gap"


def _display_entry(name: str) -> dict | None:
    if name in DISPLAY_NAMES:
        return DISPLAY_NAMES[name]
    for entry in DISPLAY_NAMES.values():
        if name in (entry["short"], entry["sentence"]):
            return entry
    return None


def display_name(atlas_name: str) -> str:
    entry = _display_entry(atlas_name)
    return entry["short"] if entry else atlas_name


def prose_name(name: str) -> str:
    entry = _display_entry(name)
    return entry["sentence"] if entry else name


def _class_index(value, breaks):
    index = 0
    while index < len(breaks) and value >= breaks[index]:
        index += 1
    return index


def _numeric_to_iso():
    iso = datasets()["iso"]
    return {numeric: alpha for alpha, numeric in iso.items()}


@lru_cache(maxsize=1)
def atlas_countries():
    numeric_to_iso = _numeric_to_iso()
    rows = []
    for shape in country_shapes():
        iso3 = numeric_to_iso.get(shape["id"]) if shape["id"] else None
        if not iso3:
            iso3 = NO_ISO_KEYS.get(shape["name"])
        rows.append({
            "atlas_name": shape["name"],
            "name": display_name(shape["name"]),
            "numeric": shape["id"],
            "iso3": iso3,
        })
    return rows


def _screen_value(iso3):
    row = datasets()["screen"]["values"].get(iso3)
    if not row or row.get("v") is None:
        return None
    return row["v"]


def _hpv_display(iso3):
    row = datasets()["hpv"]["values"].get(iso3)
    if not row or row.get("display") in (None, ""):
        return None
    return str(row["display"])


def country_values(problem, iso3):
    data = datasets()
    if not iso3 or iso3 in ("XNC", "XSL", "XKX"):
        return {"burden": None, "coverage": None, "hpv": None}
    if problem == "cervical":
        burden = data["deaths"]["published"].get(iso3)
        coverage = _screen_value(iso3)
        return {"burden": burden, "coverage": coverage, "hpv": _hpv_display(iso3)}
    if problem == "tb":
        return {
            "burden": data["tb"]["values"].get(iso3),
            "coverage": data["det"]["values"].get(iso3),
            "hpv": None,
        }
    coverage = data["water"]["values"].get(iso3)
    pop = data["pop"]["values"].get(iso3)
    burden = None
    if coverage is not None and pop is not None:
        burden = pop * (100 - coverage) / 100 / 1_000_000
    return {"burden": burden, "coverage": coverage, "hpv": None}


def classify(problem, values):
    burden = values["burden"]
    coverage = values["coverage"]
    b = None if burden is None else _class_index(burden, BREAKS[problem]["burden"])
    c_raw = None if coverage is None else _class_index(coverage, BREAKS[problem]["coverage"])
    complete = b is not None and c_raw is not None
    gap = complete and b >= 3 and c_raw <= 1
    return {
        "v": values,
        "b": b,
        "c": None if c_raw is None else 4 - c_raw,
        "c_raw": c_raw,
        "gap": gap,
        "complete": complete,
        "has_any": burden is not None or coverage is not None or values.get("hpv") is not None,
    }


def format_burden(problem, value):
    if value is None:
        return None
    if problem == "cervical":
        return f"{value:.1f}"
    if problem == "tb":
        if value < 10:
            return f"{value:.1f}"
        return f"{int(round(value)):,}"
    if value == 0:
        return "0"
    if value < 0.1:
        return f"{int(round(value * 1_000_000)):,}"
    return f"{value:.1f} million"


def format_coverage(problem, value):
    if value is None:
        return None
    if problem == "tb" and value > 100:
        return "100%+"
    if problem == "cervical":
        if value == int(value):
            return f"{int(value)}%"
        return f"{value}%"
    return f"{int(round(value))}%"


def legend_labels(problem, view):
    breaks = BREAKS[problem]["coverage" if view == "coverage" else "burden"]
    if view == "coverage":
        labels = [f"Under {breaks[0]}%"]
        for i in range(len(breaks) - 1):
            labels.append(f"{breaks[i]}–{breaks[i + 1]}%")
        labels.append(f"{breaks[-1]}%+")
        return list(reversed(labels))
    if problem == "water":
        fmt = lambda x: str(x)
    else:
        fmt = lambda x: str(x)
    labels = [f"Under {fmt(breaks[0])}"]
    for i in range(len(breaks) - 1):
        labels.append(f"{fmt(breaks[i])}–{fmt(breaks[i + 1])}")
    labels.append(f"{fmt(breaks[-1])}+")
    return labels


@lru_cache(maxsize=4)
def problem_rows(problem):
    rows = []
    for country in atlas_countries():
        values = country_values(problem, country["iso3"] if country["iso3"] not in ("XNC", "XSL") else None)
        classified = classify(problem, values)
        rows.append({**country, **classified})
    return rows


def find_country(token: str | None):
    if not token:
        return None
    needle = token.strip()
    upper = needle.upper()
    for row in atlas_countries():
        if row["iso3"] and row["iso3"] == upper:
            return row
        names = {row["name"].lower(), row["atlas_name"].lower(), prose_name(row["name"]).lower()}
        if needle.lower() in names:
            return row
    return None


@lru_cache(maxsize=1)
def known_iso3_codes():
    return frozenset(row["iso3"] for row in atlas_countries() if row["iso3"])


def known_iso3(token: str | None) -> str | None:
    code = (token or "").strip().upper()
    if code in known_iso3_codes():
        return code
    return None


def gap_countries(problem):
    return [row["name"] for row in problem_rows(problem) if row["gap"]]


def zambia_example():
    row = next(r for r in problem_rows("cervical") if r["iso3"] == "ZMB")
    return format_burden("cervical", row["v"]["burden"]), format_coverage("cervical", row["v"]["coverage"])
