"""Readable labels for outbound source links.

Visible text prefers a clean title, then a known publisher name, then the
bare domain. The href stays the original http(s) URL unless a Europe PMC
search API URL can be rewritten to the matching article page.
"""
from __future__ import annotations

import re
from urllib.parse import parse_qs, unquote, urlparse

_URL_RE = re.compile(r"^https?://", re.I)
_EUROPE_PMC_API = re.compile(r"/europepmc/webservices/rest/search", re.I)
_EXT_ID_RE = re.compile(r"EXT_ID:([A-Za-z0-9._-]+)", re.I)
_SRC_RE = re.compile(r"SRC:([A-Za-z0-9]+)", re.I)

HOST_TITLES = {
    "europepmc.org": "Europe PMC",
    "pubmed.ncbi.nlm.nih.gov": "PubMed",
    "pmc.ncbi.nlm.nih.gov": "PubMed Central",
}


def _looks_like_url(value: str) -> bool:
    text = (value or "").strip()
    return bool(_URL_RE.match(text) or text.startswith("www."))


def _hostname(url: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    return host


def public_source_href(url: str) -> str:
    """Return the URL a visitor should open. Europe PMC API searches become article pages."""
    raw = (url or "").strip()
    if not raw:
        return ""
    parsed = urlparse(raw)
    host = (parsed.hostname or "").lower()
    if host.endswith("ebi.ac.uk") and _EUROPE_PMC_API.search(parsed.path or ""):
        query = unquote(parse_qs(parsed.query).get("query", [""])[0] or "")
        ext = _EXT_ID_RE.search(query)
        src = _SRC_RE.search(query)
        if ext:
            source = (src.group(1) if src else "MED").upper()
            return f"https://europepmc.org/article/{source}/{ext.group(1)}"
    return raw


def source_domain(url: str) -> str:
    href = public_source_href(url) or (url or "").strip()
    return _hostname(href)


def source_label(url: str, title: str | None = None) -> str:
    """Clean title when present; otherwise a publisher name or the domain."""
    clean_title = (title or "").strip()
    if clean_title and not _looks_like_url(clean_title):
        return clean_title
    href = public_source_href(url) or (url or "").strip()
    host = _hostname(href)
    if host in HOST_TITLES:
        return HOST_TITLES[host]
    if "europepmc" in (url or "").lower() or "europepmc" in href.lower():
        return "Europe PMC"
    return host or href


def format_source(url: str, title: str | None = None) -> dict:
    href = public_source_href(url) or (url or "").strip()
    return {"href": href, "label": source_label(url, title)}
