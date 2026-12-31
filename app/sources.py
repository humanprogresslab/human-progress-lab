"""Readable labels for outbound source links.

Visible text prefers a stored source title, then a readable author or source
name, then a known publisher, then the registrable domain. CDN, asset,
redirect, and doi.org hosts are never shown. The href stays the original
http(s) URL unless a Europe PMC search API URL can be rewritten to the
matching article page.
"""
from __future__ import annotations

import re
from urllib.parse import parse_qs, unquote, urlparse

_URL_RE = re.compile(r"^https?://", re.I)
_EUROPE_PMC_API = re.compile(r"/europepmc/webservices/rest/search", re.I)
_EXT_ID_RE = re.compile(r"EXT_ID:([A-Za-z0-9._-]+)", re.I)
_SRC_RE = re.compile(r"SRC:([A-Za-z0-9]+)", re.I)
_HOSTISH_RE = re.compile(r"^(?:[a-z0-9-]+\.)+[a-z]{2,}$", re.I)

HOST_TITLES = {
    "europepmc.org": "Europe PMC",
    "pubmed.ncbi.nlm.nih.gov": "PubMed",
    "pmc.ncbi.nlm.nih.gov": "PubMed Central",
    "ncbi.nlm.nih.gov": "PubMed Central",
    "who.int": "World Health Organization",
    "iea.org": "International Energy Agency",
    "nature.com": "Nature",
    "nejm.org": "New England Journal of Medicine",
    "fda.gov": "U.S. Food and Drug Administration (FDA)",
    "unesco.org": "United Nations Educational, Scientific and Cultural Organization (UNESCO)",
    "unicef.org": "United Nations Children's Fund (UNICEF)",
    "unep.org": "United Nations Environment Programme (UNEP)",
    "worldbank.org": "World Bank",
    "oecd.org": "Organisation for Economic Co-operation and Development (OECD)",
    "epa.gov": "Environmental Protection Agency (EPA)",
    "energy.gov": "U.S. Department of Energy",
    "clinicaltrials.gov": "ClinicalTrials.gov",
    "itu.int": "International Telecommunication Union (ITU)",
    "wmo.int": "World Meteorological Organization (WMO)",
    "fao.org": "Food and Agriculture Organization of the United Nations (FAO)",
    "thelancet.com": "The Lancet",
    "arxiv.org": "arXiv",
    "brookings.edu": "Brookings Institution",
    "rand.org": "RAND Corporation",
    "nber.org": "National Bureau of Economic Research",
    "cepi.net": "Coalition for Epidemic Preparedness Innovations (CEPI)",
    "carb-x.org": "Combating Antibiotic-Resistant Bacteria Biopharmaceutical Accelerator (CARB-X)",
    "refed.org": "ReFED",
}
OWN_SITE_LABEL = "Human Progress Lab"
OWN_HOSTS = {"human-progress-lab.com"}
DOI_HOSTS = {"doi.org", "dx.doi.org"}
DOI_LABEL = "DOI"
_MULTI_PART_SUFFIXES = {
    "ac.uk",
    "co.uk",
    "gov.uk",
    "org.uk",
    "ac.in",
    "co.in",
    "res.in",
    "com.au",
    "net.au",
    "org.au",
    "co.jp",
    "com.br",
    "com.hk",
    "co.nz",
    "com.sg",
    "co.za",
    "com.mx",
    "gob.mx",
}
_CDN_OR_REDIRECT_MARKERS = (
    "pcdn.co",
    "cloudfront.net",
    "cloudfront.com",
    "amazonaws.com",
    "googleusercontent.com",
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "ow.ly",
    "buff.ly",
    "goo.gl",
    "akamaized.net",
    "azureedge.net",
    "fastly.net",
    "cloudflare.com",
    "cdn77.org",
    "kxcdn.com",
    "wp.com",
)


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


def registrable_domain(host: str) -> str:
    host = (host or "").lower().strip(".")
    if not host:
        return ""
    parts = host.split(".")
    if len(parts) < 2:
        return host
    last_two = ".".join(parts[-2:])
    if last_two in _MULTI_PART_SUFFIXES and len(parts) >= 3:
        return ".".join(parts[-3:])
    return last_two


def is_cdn_or_redirect_host(host: str) -> bool:
    host = (host or "").lower().strip(".")
    if not host:
        return False
    if host in DOI_HOSTS or host.endswith(".doi.org"):
        return True
    if host.startswith("cdn.") or ".cdn." in host:
        return True
    for marker in _CDN_OR_REDIRECT_MARKERS:
        if host == marker or host.endswith("." + marker) or marker in host:
            return True
    return False


def _publisher_for_host(host: str) -> str:
    if not host or is_cdn_or_redirect_host(host):
        return ""
    if host in HOST_TITLES:
        return HOST_TITLES[host]
    for known, label in HOST_TITLES.items():
        if host.endswith("." + known):
            return label
    registrable = registrable_domain(host)
    if registrable in HOST_TITLES:
        return HOST_TITLES[registrable]
    return ""


def _readable_name(value: str | None, own: bool) -> str:
    name = (value or "").strip()
    if not name or _looks_like_url(name):
        return ""
    if name.casefold() == OWN_SITE_LABEL.casefold() and not own:
        return ""
    if _HOSTISH_RE.match(name) or is_cdn_or_redirect_host(name):
        return ""
    return name


def source_label(url: str, title: str | None = None, author: str | None = None) -> str:
    """Stored title, then readable author, then publisher, then registrable domain.

    "Human Progress Lab" is reserved for links on our own site. CDN, asset,
    redirect, and doi.org hosts are never used as the visible label.
    """
    href = public_source_href(url) or (url or "").strip()
    host = _hostname(href)
    own = is_own_site(href or url)
    stored_title = _readable_name(title, own)
    if stored_title:
        return stored_title
    author_name = _readable_name(author, own)
    if author_name:
        return author_name
    if own:
        return OWN_SITE_LABEL
    publisher = _publisher_for_host(host)
    if publisher:
        return publisher
    if "europepmc" in (url or "").lower() or "europepmc" in href.lower():
        return "Europe PMC"
    if host in DOI_HOSTS or host.endswith(".doi.org"):
        return DOI_LABEL
    if is_cdn_or_redirect_host(host):
        return DOI_LABEL if "doi.org" in host else "Source"
    return registrable_domain(host) or host or href


def format_source(url: str, title: str | None = None, author: str | None = None) -> dict:
    href = public_source_href(url) or (url or "").strip()
    return {"href": href, "label": source_label(url, title, author)}
