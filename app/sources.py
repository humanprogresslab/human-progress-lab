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
    "who.int": "World Health Organization",
    "iea.org": "International Energy Agency",
    "nature.com": "Nature",
    "nejm.org": "New England Journal of Medicine",
}
OWN_SITE_LABEL = "Human Progress Lab"
OWN_HOSTS = {"human-progress-lab.com"}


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


def is_own_site(url: str) -> bool:
    host = source_domain(url)
    return host in OWN_HOSTS or host.endswith(".human-progress-lab.com")


def _publisher_for_host(host: str) -> str:
    if host in HOST_TITLES:
        return HOST_TITLES[host]
    for known, label in HOST_TITLES.items():
        if host.endswith("." + known):
            return label
    return ""


def source_label(url: str, title: str | None = None) -> str:
    """Clean title when present; otherwise a publisher name or the domain.

    "Human Progress Lab" is reserved for links on our own site. A note author
    or other off-site title must not reuse that label.
    """
    href = public_source_href(url) or (url or "").strip()
    host = _hostname(href)
    own = is_own_site(href or url)
    clean_title = (title or "").strip()
    if clean_title and not _looks_like_url(clean_title):
        if clean_title.casefold() != OWN_SITE_LABEL.casefold() or own:
            return clean_title
    if own:
        return OWN_SITE_LABEL
    publisher = _publisher_for_host(host)
    if publisher:
        return publisher
    if "europepmc" in (url or "").lower() or "europepmc" in href.lower():
        return "Europe PMC"
    return host or href


def format_source(url: str, title: str | None = None) -> dict:
    href = public_source_href(url) or (url or "").strip()
    return {"href": href, "label": source_label(url, title)}
