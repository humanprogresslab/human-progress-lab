"""JSON-LD structured data for the homepage and problem pages.

Output is built only from catalog fields already stored in the database.
The serialized JSON escapes ``</`` so a title or note cannot close the
surrounding ``<script type="application/ld+json">`` block.
"""
from __future__ import annotations

import json
import re
from datetime import datetime

from markupsafe import Markup

from .seo import SITE_NAME, absolute_url, problem_canonical_url, public_base_url

DOI_RE = re.compile(r"(?:https?://(?:dx\.)?doi\.org/)?(10\.\d{4,9}/[-._;()/:A-Z0-9]+)", re.I)
DOI_TRAILING_SUFFIXES = ("/full", "/abstract", "/pdf", "/epdf", "/meta")
ISO_DATE_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?)?$"
)


def iso_date(value) -> str:
    """Return an ISO-8601 date or datetime from a stored timestamp, or ``""``."""
    raw = str(value or "").strip()
    if not raw:
        return ""
    candidate = raw.replace(" ", "T", 1) if " " in raw and "T" not in raw else raw
    if ISO_DATE_RE.match(candidate):
        return candidate
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        match = re.match(r"^(\d{4}-\d{2}-\d{2})", raw)
        return match.group(1) if match else ""
    if dt.tzinfo is None:
        return dt.strftime("%Y-%m-%dT%H:%M:%S")
    return dt.isoformat()


def dumps_ld(payload) -> Markup:
    """Serialize JSON-LD and neutralize ``</`` sequences."""
    text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    text = text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return Markup(text)


def _plain(value) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def _http_url(value) -> str:
    url = _plain(value)
    if url.startswith("https://") or url.startswith("http://"):
        return url
    return ""


def _doi(url: str) -> str:
    match = DOI_RE.search(url or "")
    if not match:
        return ""
    doi = match.group(1)
    changed = True
    while changed:
        changed = False
        lowered = doi.lower()
        for suffix in DOI_TRAILING_SUFFIXES:
            if lowered.endswith(suffix):
                doi = doi[: -len(suffix)]
                changed = True
                break
    return doi


def publisher_org() -> dict:
    org = {"@type": "Organization", "name": SITE_NAME}
    base = public_base_url()
    if base:
        org["url"] = base + "/"
    return org


def homepage_jsonld() -> dict:
    """Organization + WebSite for the homepage. SearchAction matches catalog search."""
    base = public_base_url()
    home = (base + "/") if base else ""
    organization = publisher_org()
    website = {"@type": "WebSite", "name": SITE_NAME}
    if home:
        website["url"] = home
        website["potentialAction"] = {
            "@type": "SearchAction",
            "target": home + "?q={search_term_string}",
            "query-input": "required name=search_term_string",
        }
    graph = [organization, website]
    payload = {"@context": "https://schema.org", "@graph": graph}
    return payload


def _citation(note) -> dict | None:
    name = _plain(note["title"] if note["title"] is not None else "")
    url = _http_url(note["source_url"] if "source_url" in note.keys() else "")
    if not name and not url:
        return None
    item = {"@type": "CreativeWork"}
    if name:
        item["name"] = name
    if url:
        item["url"] = url
        doi = _doi(url)
        if doi:
            item["identifier"] = doi
    return item


def _note_author(note) -> str:
    if "author" not in note.keys():
        return ""
    return _plain(note["author"])


def _organization(note) -> dict | None:
    """Name an organization from the note's author field, never from its headline."""
    name = _note_author(note)
    if not name:
        return None
    item = {"@type": "Organization", "name": name}
    url = _http_url(note["source_url"] if "source_url" in note.keys() else "")
    if url:
        item["url"] = url
    return item


def problem_jsonld(problem, notes, updated_at=None) -> dict:
    """Article JSON-LD for one problem page."""
    title = _plain(problem["title"])
    description = _plain(problem["description"])
    article = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": title,
        "name": title,
        "url": problem_canonical_url(problem),
        "publisher": publisher_org(),
    }
    if description:
        article["description"] = description
    modified = iso_date(updated_at or problem["updated_at"])
    if modified:
        article["dateModified"] = modified
    published = iso_date(problem["created_at"] if "created_at" in problem.keys() else "")
    if published:
        article["datePublished"] = published

    citations = []
    organizations = []
    seen_cite = set()
    seen_org = set()
    for note in notes or []:
        note_type = _plain(note["note_type"] if "note_type" in note.keys() else "")
        cited = _citation(note)
        if cited and cited.get("url"):
            key = (cited.get("name"), cited.get("url"))
            if key not in seen_cite:
                citations.append(cited)
                seen_cite.add(key)
        if note_type == "Organization":
            org = _organization(note)
            if org:
                key = (org.get("name"), org.get("url"))
                if key not in seen_org:
                    organizations.append(org)
                    seen_org.add(key)
    if citations:
        article["citation"] = citations
    if organizations:
        article["mentions"] = organizations
        article["about"] = organizations
    return article


def homepage_jsonld_script() -> Markup:
    return dumps_ld(homepage_jsonld())


def problem_jsonld_script(problem, notes, updated_at=None) -> Markup:
    return dumps_ld(problem_jsonld(problem, notes, updated_at=updated_at))
