#!/usr/bin/env python3
"""Download public WHO and World Bank files and rebuild data/map/*.json.

Runtime never calls these URLs. Re-run this script to refresh the vendored
files, then update ACCESS_DATE.
"""
from __future__ import annotations

import hashlib
import json
import ssl
import urllib.request
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "map"
ACCESS_DATE = "31 December 2026"
USER_AGENT = "HumanProgressLabMapBuild/1.0 (+https://human-progress-lab.com)"

SOURCES = {
    "ghe": {
        "url": "https://cdn.who.int/media/docs/default-source/gho-documents/global-health-estimates/age-standardized-death-rates-2000-2023_bycountry_2026-10-01.xlsx?sfvrsn=1330e53_1",
        "filename": "ghe.xlsx",
    },
    "screen": {
        "url": "https://ghoapi.azureedge.net/api/NCD_CXCA_SCREENED_WITHIN_TIMEPERIOD",
        "filename": "screen.json",
    },
    "hpv": {
        "url": "https://ghoapi.azureedge.net/api/SDGHPVRECEIVED",
        "filename": "hpv.json",
    },
    "tb": {
        "url": "https://api.worldbank.org/v2/country/all/indicator/SH.TBS.INCD?format=json&per_page=20000&date=2020:2026",
        "filename": "tbinc.json",
    },
    "det": {
        "url": "https://api.worldbank.org/v2/country/all/indicator/SH.TBS.DTEC.ZS?format=json&per_page=20000&date=2020:2026",
        "filename": "tbdtec.json",
    },
    "water": {
        "url": "https://api.worldbank.org/v2/country/all/indicator/SH.H2O.SMDW.ZS?format=json&per_page=20000",
        "filename": "water.json",
    },
    "pop": {
        "url": "https://api.worldbank.org/v2/country/all/indicator/SP.POP.TOTL?format=json&per_page=2000&date=2024",
        "filename": "pop.json",
    },
    "atlas": {
        "url": "https://cdn.jsdelivr.net/npm/world-atlas@2/countries-110m.json",
        "filename": "countries-110m.json",
    },
    "iso": {
        "url": "https://raw.githubusercontent.com/lukes/ISO-3166-Countries-with-Regional-Codes/master/slim-3/slim-3.json",
        "filename": "iso3166.json",
    },
}


def fetch(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    context = ssl.create_default_context()
    with urllib.request.urlopen(req, context=context, timeout=120) as response:
        dest.write_bytes(response.read())


def published_ghe(value: float) -> float:
    return float(Decimal(str(value)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def extract_ghe(path: Path) -> dict:
    import openpyxl

    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = list(workbook["ASDR 2023"].iter_rows(values_only=True))
    iso3 = rows[7]
    female = rows[527]
    if female[0] != "Females" or female[1] != 710:
        raise SystemExit("GHE sheet layout changed: expected Females / cause 710 on row 528")
    values = {}
    published = {}
    for index in range(7, len(iso3)):
        code = iso3[index]
        cell = female[index]
        if code and isinstance(cell, (int, float)):
            values[code] = cell
            published[code] = published_ghe(cell)
    return {"raw": values, "published": published}


def extract_gho(path: Path, year: int, filt=None) -> dict:
    out = {}
    for row in json.loads(path.read_text(encoding="utf-8"))["value"]:
        if row.get("SpatialDimType") != "COUNTRY":
            continue
        if row.get("TimeDim") != year:
            continue
        if filt and not filt(row):
            continue
        out[row["SpatialDim"]] = {
            "v": row.get("NumericValue"),
            "display": row.get("Value"),
        }
    return out


def extract_world_bank(path: Path, year: int) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    rows = payload[1] if isinstance(payload, list) else []
    out = {}
    for row in rows:
        if str(row.get("date")) != str(year):
            continue
        if row.get("value") is None:
            continue
        code = (row.get("countryiso3code") or "").strip()
        if len(code) != 3:
            continue
        out[code] = row["value"]
    return out


def write_json(path: Path, payload) -> str:
    text = json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    path.write_text(text, encoding="utf-8")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    raw_dir = OUT / "_raw"
    raw_dir.mkdir(exist_ok=True)
    for spec in SOURCES.values():
        dest = raw_dir / spec["filename"]
        print("download", spec["url"])
        fetch(spec["url"], dest)

    ghe = extract_ghe(raw_dir / "ghe.xlsx")
    screen = extract_gho(
        raw_dir / "screen.json",
        2022,
        lambda row: row.get("Dim3") == "TIMEPERIOD_TIMEPERIOD_LAST05YEARS"
        and row.get("Dim2") == "AGEGROUP_YEARS30-49",
    )
    hpv = extract_gho(raw_dir / "hpv.json", 2025)
    tb = extract_world_bank(raw_dir / "tbinc.json", 2024)
    det = extract_world_bank(raw_dir / "tbdtec.json", 2024)
    water = extract_world_bank(raw_dir / "water.json", 2024)
    pop = extract_world_bank(raw_dir / "pop.json", 2024)
    iso_rows = json.loads((raw_dir / "iso3166.json").read_text(encoding="utf-8"))
    iso = {row["alpha-3"]: row["country-code"] for row in iso_rows}
    iso["XKX"] = "---kosovo"

    atlas_src = raw_dir / "countries-110m.json"
    (OUT / "countries-110m.json").write_bytes(atlas_src.read_bytes())

    files = {
        "cervical_deaths.json": {
            "source_name": "World Health Organization. Global Health Estimates 2023",
            "indicator_code": "GHE cause 710, cervix uteri, female age-standardized death rate",
            "year": 2023,
            "url": SOURCES["ghe"]["url"],
            "access_date": ACCESS_DATE,
            "license_note": "WHO data terms: public health use; show values unmodified; no WHO endorsement.",
            "unit": "deaths per 100,000 women, age-standardized",
            "values": ghe["raw"],
            "published": ghe["published"],
        },
        "cervical_screening.json": {
            "source_name": "World Health Organization. Global Health Observatory: cervical cancer screening",
            "indicator_code": "NCD_CXCA_SCREENED_WITHIN_TIMEPERIOD",
            "year": 2022,
            "url": SOURCES["screen"]["url"],
            "access_date": ACCESS_DATE,
            "license_note": "WHO data terms: public health use; show values unmodified; no WHO endorsement.",
            "unit": "percent of women aged 30-49 screened in the last 5 years",
            "values": screen,
        },
        "hpv_coverage.json": {
            "source_name": "World Health Organization. Global Health Observatory: HPV vaccination",
            "indicator_code": "SDGHPVRECEIVED",
            "year": 2025,
            "url": SOURCES["hpv"]["url"],
            "access_date": ACCESS_DATE,
            "license_note": "WHO data terms: show the published display value unchanged; panel only; not used in the gap.",
            "unit": "HPV immunization coverage among the primary target cohort",
            "values": hpv,
        },
        "tb_incidence.json": {
            "source_name": "World Bank, WHO Global TB Report",
            "indicator_name": "Incidence of tuberculosis (per 100,000 people)",
            "indicator_code": "SH.TBS.INCD",
            "year": 2024,
            "url": "https://data.worldbank.org/indicator/SH.TBS.INCD",
            "api_url": SOURCES["tb"]["url"],
            "access_date": ACCESS_DATE,
            "license_note": "CC BY 4.0. Credit the World Bank and WHO Global TB Report.",
            "unit": "new cases per 100,000 people",
            "values": tb,
        },
        "tb_detection.json": {
            "source_name": "World Bank, WHO Global TB Report",
            "indicator_name": "Tuberculosis case detection rate (%, all forms)",
            "indicator_code": "SH.TBS.DTEC.ZS",
            "year": 2024,
            "url": "https://data.worldbank.org/indicator/SH.TBS.DTEC.ZS",
            "api_url": SOURCES["det"]["url"],
            "access_date": ACCESS_DATE,
            "license_note": "CC BY 4.0. Credit the World Bank and WHO Global TB Report.",
            "unit": "case detection rate, percent",
            "values": det,
        },
        "water_safely_managed.json": {
            "source_name": "World Bank, WHO/UNICEF JMP",
            "indicator_name": "People using safely managed drinking water services (% of population)",
            "indicator_code": "SH.H2O.SMDW.ZS",
            "year": 2024,
            "url": "https://data.worldbank.org/indicator/SH.H2O.SMDW.ZS",
            "api_url": SOURCES["water"]["url"],
            "access_date": ACCESS_DATE,
            "license_note": "World Bank copy, CC BY 4.0. Credit the World Bank and WHO/UNICEF JMP.",
            "unit": "percent of population",
            "values": water,
        },
        "population.json": {
            "source_name": "World Bank",
            "indicator_name": "Population, total",
            "indicator_code": "SP.POP.TOTL",
            "year": 2024,
            "url": "https://data.worldbank.org/indicator/SP.POP.TOTL",
            "api_url": SOURCES["pop"]["url"],
            "access_date": ACCESS_DATE,
            "license_note": "CC BY 4.0. Used only to calculate people without safely managed drinking water.",
            "unit": "people",
            "values": pop,
        },
        "iso3166.json": {
            "source_name": "ISO 3166-1 alpha-3 to numeric",
            "access_date": ACCESS_DATE,
            "values": iso,
        },
    }

    hashes = {}
    for name, payload in files.items():
        hashes[name] = write_json(OUT / name, payload)
        print("wrote", name, hashes[name][:12])

    atlas_hash = hashlib.sha256((OUT / "countries-110m.json").read_bytes()).hexdigest()
    hashes["countries-110m.json"] = atlas_hash
    manifest = {
        "access_date": ACCESS_DATE,
        "built_on": date.today().isoformat(),
        "files": hashes,
        "counts": {
            "ghe": len(ghe["raw"]),
            "screen": len(screen),
            "hpv": len(hpv),
            "tb": len(tb),
            "det": len(det),
            "water": len(water),
            "pop": len(pop),
        },
    }
    write_json(OUT / "manifest.json", manifest)
    print("done", manifest["counts"])


if __name__ == "__main__":
    main()
