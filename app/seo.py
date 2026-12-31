"""Share metadata: canonical URLs, Open Graph / Twitter cards, sitemap helpers.

Absolute URLs use ``SITE_URL`` (default ``https://human-progress-lab.com``)
when it is configured. ``PUBLIC_BASE_URL`` is accepted as an alias. Otherwise
they fall back to the current request's root, so local development and tests
still produce valid absolute URLs.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from urllib.parse import quote, urlsplit
from xml.sax.saxutils import escape

from flask import current_app, has_request_context, request, url_for

SITE_NAME = "Human Progress Lab"
DEFAULT_DESCRIPTION = (
    "Human Progress Lab catalogs real human problems in energy, health, food, water, "
    "robotics and more, and tracks the work moving them forward."
)
DEFAULT_OG_IMAGE = "og-default.png"
SUMMARY_LIMIT = 190


def normalize_base_url(value) -> str:
    """Return a clean ``scheme://host[:port][/prefix]`` or ``""`` if unusable."""
    raw = (str(value) if value is not None else "").strip()
    if not raw or any(ch.isspace() for ch in raw):
        return ""
    try:
        parts = urlsplit(raw)
    except ValueError:
        return ""
    if parts.scheme.lower() not in ("http", "https") or not parts.netloc:
        return ""
    path = parts.path.rstrip("/")
    return f"{parts.scheme.lower()}://{parts.netloc}{path}"


def public_base_url() -> str:
    configured = normalize_base_url(
        current_app.config.get("SITE_URL") or current_app.config.get("PUBLIC_BASE_URL")
    )
    if configured:
        return configured
    if has_request_context():
        return request.url_root.rstrip("/")
    return ""


def absolute_url(path: str) -> str:
    """Make ``path`` (``/problems/x``) absolute against the public base URL."""
    if not path.startswith("/"):
        path = "/" + path
    return public_base_url() + path


def absolutize_media_url(url: str | None) -> str:
    """Return an absolute http(s) URL for a media URL, or ``""``.

    Local ``/static/...`` paths are resolved against the public base URL.
    """
    value = (url or "").strip()
    if not value:
        return ""
    if value.startswith("/") and not value.startswith("//"):
        return absolute_url(value)
    try:
        scheme = urlsplit(value).scheme.lower()
    except ValueError:
        return ""
    return value if scheme in ("http", "https") else ""


def default_og_image_path() -> Path:
    return Path(current_app.static_folder) / DEFAULT_OG_IMAGE


def default_og_image_version() -> str:
    """Content hash so social networks refresh the fallback card after a redesign."""
    return hashlib.sha256(default_og_image_path().read_bytes()).hexdigest()[:20]


def static_og_image_url() -> str:
    """Safe fallback card served from the static homepage PNG."""
    return absolute_url(url_for(
        "static", filename=DEFAULT_OG_IMAGE, v=default_og_image_version()
    ))


def default_og_image_url() -> str:
    """Homepage / fallback card: live count when rendering works, else the static PNG."""
    from .og_cards import share_default_card_url

    return share_default_card_url() or static_og_image_url()


def problem_ref(problem) -> str:
    try:
        slug = problem["slug"]
    except (KeyError, IndexError, TypeError):
        slug = None
    return str(slug) if slug else str(problem["id"])


def problem_canonical_url(problem) -> str:
    return absolute_url("/problems/" + quote(problem_ref(problem), safe="-._~"))


def concise_summary(text: str | None, limit: int = SUMMARY_LIMIT) -> str:
    """Single-line summary of about ``limit`` characters, cut on a word boundary."""
    clean = re.sub(r"\s+", " ", text or "").strip()
    if not clean:
        return ""
    if len(clean) <= limit:
        return clean
    cut = clean[: limit - 1]
    if " " in cut:
        cut = cut[: cut.rfind(" ")]
    return cut.rstrip(" ,;:.-\u2013\u2014") + "\u2026"


def first_sentence(text: str | None) -> str:
    """Return the first complete sentence, or the cleaned text if none is marked."""
    clean = re.sub(r"\s+", " ", text or "").strip()
    if not clean:
        return ""
    match = re.match(r".+?[.!?]+(?:\s+|$)", clean)
    if match:
        return match.group(0).strip()
    return clean if clean.endswith((".", "!", "?")) else f"{clean}."


def complete_meta_description(text: str | None, title: str | None = None, limit: int = SUMMARY_LIMIT) -> str:
    """Return a complete-sentence description that does not cut off mid-sentence."""
    sentence = first_sentence(text)
    if sentence:
        return sentence
    heading = re.sub(r"\s+", " ", title or "").strip()
    fallback = (
        f"{heading}. See what's blocking progress and how to contribute."
        if heading
        else DEFAULT_DESCRIPTION
    )
    if len(fallback) <= limit:
        return fallback
    if heading:
        return heading if heading.endswith((".", "!", "?")) else heading + "."
    return DEFAULT_DESCRIPTION


def problem_share_meta(problem, media=None) -> dict:
    """Open Graph / canonical values for one problem detail page."""
    from .og_cards import HEIGHT, WIDTH, share_card_url

    image = share_card_url(problem)
    description = complete_meta_description(problem["description"], problem["title"])
    return {
        "title": problem["title"],
        "description": description,
        "canonical": problem_canonical_url(problem),
        "image": image or default_og_image_url(),
        "image_is_default": not image,
        "image_width": WIDTH,
        "image_height": HEIGHT,
        "type": "article",
    }


def _lastmod(value) -> str:
    match = re.match(r"^(\d{4}-\d{2}-\d{2})", str(value or "").strip())
    return match.group(1) if match else ""


def sitemap_xml(problems) -> str:
    base = public_base_url()
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    latest = ""
    entries = []
    for p in problems:
        loc = f"{base}/problems/{quote(problem_ref(p), safe='-._~')}"
        lastmod = _lastmod(p["updated_at"])
        latest = max(latest, lastmod)
        entries.append((loc, lastmod))
    home = f"  <url><loc>{escape(base + '/')}</loc>"
    if latest:
        home += f"<lastmod>{latest}</lastmod>"
    lines.append(home + "</url>")
    lines.append(f"  <url><loc>{escape(base + '/open-questions')}</loc></url>")
    lines.append(f"  <url><loc>{escape(base + '/ai-opportunities')}</loc></url>")
    lines.append(f"  <url><loc>{escape(base + '/about')}</loc></url>")
    lines.append(f"  <url><loc>{escape(base + '/privacy')}</loc></url>")
    lines.append(f"  <url><loc>{escape(base + '/suggest')}</loc></url>")
    lines.append(f"  <url><loc>{escape(base + '/partner')}</loc></url>")
    for loc, lastmod in entries:
        row = f"  <url><loc>{escape(loc)}</loc>"
        if lastmod:
            row += f"<lastmod>{escape(lastmod)}</lastmod>"
        lines.append(row + "</url>")
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def robots_txt() -> str:
    return (
        "User-agent: *\n"
        "Allow: /\n"
        "\n"
        f"Sitemap: {public_base_url()}/sitemap.xml\n"
    )
