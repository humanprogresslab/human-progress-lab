"""Who's investing: load Research JSON and prepare problem-page sections.

Content lives in ``data/whos_investing/pilot.json``. The block is shown only
for allowlisted slugs. Funding older than 24 months from the file's
``checked_on`` date is dropped. ``as_of`` is injectable so tests do not
depend on the calendar date.
"""
from __future__ import annotations

import calendar
import json
import logging
import re
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlparse

from flask import current_app, has_app_context

from .config import BASE_DIR

log = logging.getLogger(__name__)

# Pilot pages approved for this block. Other slugs in the JSON stay unused.
ALLOWLIST = frozenset({
    "treating-obesity-and-widening-access-to-glp-1-medicines",
    "supporting-overstretched-elder-care-workers-with-care-robots",
})
MAX_COMPANIES = 5
MAX_FUNDING = 3
FUNDING_MAX_AGE_MONTHS = 24
DATA_SHA256 = "b71eef063c2304a8dcdb5b0608db1889f61c3fa685e55fe2e262d87b3b79ac13"

MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
LEADING_QUALIFIERS = (
    "up to", "at least", "approximately", "about", "more than", "over",
    "nearly", "around",
)
LEADING_RE = re.compile(
    r"^(" + "|".join(re.escape(item) for item in LEADING_QUALIFIERS) + r")\s+(.+)$",
    re.I,
)
TRAILING_RE = re.compile(r"^(.+?)\s*\(([^()]+)\)$")
ISO_DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")

EXCHANGE_PREFIXES = {
    "NYSE": "NYSE",
    "Nasdaq": "Nasdaq",
    "Hong Kong Stock Exchange": "HKEX",
    "Tokyo Stock Exchange": "TSE",
    "SIX Swiss Exchange": "SIX",
}
PUBLISHERS = {
    "dailymed.nlm.nih.gov": "DailyMed",
    "clinicaltrials.gov": "ClinicalTrials.gov",
    "reporter.nih.gov": "NIH RePORTER",
    "prnewswire.com": "PR Newswire",
    "globenewswire.com": "GlobeNewswire",
    "sec.gov": "SEC",
    "amgen.com": "Amgen",
    "roche.com": "Roche",
}

INTRO_BOTH = "A selection of public companies and recent funding related to this problem."
INTRO_COMPANIES = "A selection of public companies working on this problem."
INTRO_FUNDING = "A selection of recent funding rounds and grants related to this problem."


def data_path() -> Path:
    if has_app_context():
        configured = current_app.config.get("WHOS_INVESTING_PATH")
        if configured:
            return Path(configured)
    return BASE_DIR / "data" / "whos_investing" / "pilot.json"


def clean(value) -> str:
    if value is None:
        return ""
    return str(value).strip()


def valid_http_url(value) -> bool:
    text = clean(value)
    if not text:
        return False
    try:
        parsed = urlparse(text)
    except ValueError:
        return False
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def parse_iso_date(value) -> date | None:
    text = clean(value)
    match = ISO_DATE_RE.match(text)
    if not match:
        return None
    try:
        return date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    except ValueError:
        return None


def format_site_date(value: date) -> str:
    return f"{MONTHS[value.month - 1]} {value.day}, {value.year}"


def shift_months(value: date, months: int) -> date:
    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    day = min(value.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def funding_cutoff(as_of: date) -> date:
    """Earliest funding date that is not older than 24 months from ``as_of``."""
    return shift_months(as_of, -FUNDING_MAX_AGE_MONTHS)


def resolve_as_of(payload: dict, as_of=None) -> date | None:
    if as_of is None and has_app_context():
        as_of = current_app.config.get("WHOS_INVESTING_AS_OF")
    if as_of is None:
        as_of = payload.get("checked_on")
    if isinstance(as_of, datetime):
        return as_of.date()
    if isinstance(as_of, date):
        return as_of
    return parse_iso_date(as_of)


def content_sources(record: dict) -> list[dict]:
    sources = []
    for source in record.get("sources") or []:
        if not isinstance(source, dict):
            continue
        if clean(source.get("type")).lower() == "listing":
            continue
        if not valid_http_url(source.get("url")):
            continue
        sources.append(source)
    return sources


def source_label(source: dict) -> str:
    url = clean(source.get("url"))
    host = urlparse(url).netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    title = clean(source.get("title"))
    prefix = title.split(":", 1)[0].strip() if ":" in title else ""
    if host in PUBLISHERS:
        return PUBLISHERS[host]
    if prefix and len(prefix) <= 40:
        return prefix
    return host


def prepare_sources(record: dict, about: str) -> list[dict]:
    prepared = []
    for source in content_sources(record):
        title = clean(source.get("title"))
        label = source_label(source)
        extra = f", {title}" if title and title != label else ""
        prepared.append({
            "url": clean(source.get("url")),
            "title": title,
            "label": label,
            "accessible_rest": f": source for {about}{extra} (opens in a new tab)",
        })
    return prepared


def ticker_parts(company: dict) -> dict | None:
    ticker = clean(company.get("ticker"))
    if not ticker:
        return None
    exchange = clean(company.get("exchange"))
    prefix = EXCHANGE_PREFIXES.get(exchange, exchange)
    shown = f"{prefix}: {ticker}" if prefix else ticker
    title = f"{exchange}: {ticker}" if exchange else ""
    return {"prefix": prefix, "ticker": ticker, "shown": shown, "title": title}


def amount_parts(raw_amount: str) -> dict:
    value = raw_amount
    prefix = ""
    suffix = ""
    match = LEADING_RE.match(value)
    if match:
        prefix = match.group(1)
        prefix = prefix[0].upper() + prefix[1:]
        value = match.group(2)
    match = TRAILING_RE.match(value)
    if match:
        value = match.group(1)
        suffix = match.group(2)
        suffix = suffix[0].upper() + suffix[1:]
    return {"raw": raw_amount, "prefix": prefix, "value": value, "suffix": suffix}


def funding_date_label(item: dict, parsed: date) -> str:
    formatted = format_site_date(parsed)
    date_type = clean(item.get("date_type")).lower()
    if date_type == "announcement":
        return f"Announced {formatted}"
    if date_type == "award notice":
        return f"Award notice: {formatted}"
    return formatted


def sentence_case(value: str) -> str:
    text = clean(value)
    if not text:
        return ""
    return text[0].upper() + text[1:]


def prepare_company(company: dict) -> dict | None:
    name = clean(company.get("name"))
    description = clean(company.get("description"))
    sources = content_sources(company)
    if not name or not description or not sources:
        return None
    return {
        "name": name,
        "description": description,
        "ticker": ticker_parts(company),
        "sources": prepare_sources(company, name),
        "source_heading": "Source:" if len(sources) == 1 else "Sources:",
    }


def prepare_funding(item: dict, as_of: date | None) -> dict | None:
    amount = clean(item.get("amount"))
    parsed = parse_iso_date(item.get("date"))
    sources = content_sources(item)
    if not amount or parsed is None or not sources:
        return None
    if as_of is not None and parsed < funding_cutoff(as_of):
        return None
    kind = sentence_case(item.get("type"))
    recipient = clean(item.get("recipient"))
    about = (kind or "Funding")
    if recipient:
        about += f" for {recipient}"
    about += f", {format_site_date(parsed)}"
    parties = []
    for key, label in (("recipient", "Recipient"), ("funders", "Funders")):
        value = item.get(key)
        if isinstance(value, list):
            value = ", ".join(clean(part) for part in value if clean(part))
        text = clean(value)
        if text:
            parties.append({"label": label, "value": text})
    return {
        "amount": amount_parts(amount),
        "date": parsed.isoformat(),
        "date_label": funding_date_label(item, parsed),
        "kind": kind,
        "description": clean(item.get("description")),
        "parties": parties,
        "sources": prepare_sources(item, about),
        "source_heading": "Source:" if len(sources) == 1 else "Sources:",
        "sort_date": parsed,
    }


def load_payload(path: Path | None = None) -> dict | None:
    target = path or data_path()
    try:
        payload = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        log.warning("Who's investing data could not be loaded from %s: %s", target, exc)
        return None
    return payload if isinstance(payload, dict) else None


def page_entry(payload: dict, slug: str) -> dict | None:
    for page in payload.get("pages") or []:
        if isinstance(page, dict) and clean(page.get("page_slug")) == slug:
            return page
    return None


def section_for_slug(slug: str, *, as_of=None, path: Path | None = None) -> dict | None:
    slug = clean(slug)
    if slug not in ALLOWLIST:
        return None
    payload = load_payload(path)
    if not payload:
        return None
    page = page_entry(payload, slug)
    if not page:
        return None
    resolved_as_of = resolve_as_of(payload, as_of)
    companies = []
    for company in page.get("companies") or []:
        if not isinstance(company, dict):
            continue
        prepared = prepare_company(company)
        if prepared:
            companies.append(prepared)
        if len(companies) >= MAX_COMPANIES:
            break
    funding = []
    for item in page.get("funding") or []:
        if not isinstance(item, dict):
            continue
        prepared = prepare_funding(item, resolved_as_of)
        if prepared:
            funding.append(prepared)
    funding.sort(key=lambda row: row["sort_date"], reverse=True)
    funding = funding[:MAX_FUNDING]
    for row in funding:
        row.pop("sort_date", None)
    if not companies and not funding:
        return None
    if companies and funding:
        intro = INTRO_BOTH
    elif companies:
        intro = INTRO_COMPANIES
    else:
        intro = INTRO_FUNDING
    return {
        "intro": intro,
        "companies": companies,
        "funding": funding,
        "disclaimer": "Facts only, not investment advice.",
    }


def section_for_problem(problem, *, as_of=None, path: Path | None = None) -> dict | None:
    if problem is None:
        return None
    try:
        slug = problem["slug"]
    except (KeyError, TypeError, IndexError):
        slug = getattr(problem, "get", lambda *_: None)("slug") if isinstance(problem, dict) else getattr(problem, "slug", None)
    return section_for_slug(slug or "", as_of=as_of, path=path)
