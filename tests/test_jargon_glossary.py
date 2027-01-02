"""Glossary-based plain-language check for every problem page."""
from __future__ import annotations

import html as html_lib
import re
from html.parser import HTMLParser
from pathlib import Path

from app import create_app
from app.config import TestConfig
from conftest import query
from verbatim_research import strip_verbatim_research

GLOSSARY_PATH = Path(__file__).with_name("jargon_glossary.yml")
CREDIT_RE = re.compile(
    r"\([^)]*(?:Wikimedia Commons|CC BY|CC0|public domain)[^)]*\)",
    re.I,
)
PHOTO_CREDIT_RE = re.compile(
    r"Photo:[^.]*?(?:CC BY(?:-SA)?(?:\s+\d\.\d)?|Public domain|public domain)[^.]*\.",
    re.I,
)
URL_RE = re.compile(r"https?://[^\s\"'<>]+")
RELATED_RE = re.compile(
    r'<section class="related related-problems".*?</section>',
    re.S,
)
# Sitewide footer short line is owner-approved chrome, not problem-page catalog copy.
FOOTER_SHORT_LINE = "AI on humanity's hardest problems. Real progress, tracked in the open."


class _VisibleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "noscript"}:
            self._skip += 1

    def handle_endtag(self, tag):
        if tag in {"script", "style", "noscript"} and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def _parse_glossary_yaml(text: str) -> dict:
    """Load the glossary subset of YAML without adding a PyYAML dependency."""
    data: dict = {"terms": [], "skipped": [], "cleaned_slugs": []}
    section = None
    current = None
    current_key = None
    scan_parts: list[str] = []

    def finish_scan():
        if scan_parts:
            data["scan"] = " ".join(scan_parts)

    for raw in text.splitlines():
        if not raw.strip():
            continue
        if raw.startswith("scan:"):
            section = "scan"
            rest = raw[5:].strip()
            if rest:
                scan_parts.append(rest)
            current = None
            current_key = None
            continue
        if raw == "cleaned_slugs:":
            finish_scan()
            section = "cleaned_slugs"
            current = None
            current_key = None
            continue
        if raw == "terms:":
            finish_scan()
            section = "terms"
            current = None
            current_key = None
            continue
        if raw == "skipped:":
            section = "skipped"
            current = None
            current_key = None
            continue
        if section == "cleaned_slugs" and raw.startswith("- "):
            data["cleaned_slugs"].append(raw[2:].strip())
            continue
        if raw.startswith("- term:"):
            if section not in {"terms", "skipped"}:
                raise ValueError(f"glossary term outside a list: {raw}")
            current = {"term": raw.split(":", 1)[1].strip()}
            data[section].append(current)
            current_key = "term"
            continue
        if current is not None and raw.startswith("  ") and not raw.startswith("    "):
            key, value = raw.strip().split(":", 1)
            current[key] = value.strip()
            current_key = key
            continue
        if raw.startswith("    ") or (section == "scan" and raw.startswith("  ")):
            piece = raw.strip()
            if section == "scan":
                scan_parts.append(piece)
            elif current is not None and current_key:
                current[current_key] = f"{current.get(current_key, '')} {piece}".strip()
            else:
                raise ValueError(f"glossary continuation without a field: {raw}")
            continue
        raise ValueError(f"unrecognized glossary line: {raw}")
    finish_scan()
    return data


def load_glossary():
    data = _parse_glossary_yaml(GLOSSARY_PATH.read_text())
    assert data and data.get("terms"), "jargon glossary is empty"
    return data


AI_HELP_RE = re.compile(
    r'<section class="ai-help detail-section" id="ai-help".*?</section>',
    re.S,
)
WHOS_INVESTING_RE = re.compile(
    r'<section class="whos-investing detail-section" id="whos-investing".*?</section>',
    re.S,
)


def visible_text(html: str) -> str:
    # Related titles belong to other catalog pages. Later batches clean those
    # pages; this check covers only the page's own copy.
    html = RELATED_RE.sub(" ", html)
    # Approved "Where AI can help" copy is shown as written from Research JSON.
    # The cleaned-page scan covers the catalog copy around that section.
    html = AI_HELP_RE.sub(" ", html)
    # Who's investing is verbatim Research JSON, including source titles.
    html = WHOS_INVESTING_RE.sub(" ", html)
    html = strip_verbatim_research(html)
    parser = _VisibleText()
    parser.feed(html)
    text = html_lib.unescape(" ".join(parser.parts))
    text = URL_RE.sub(" ", text)
    text = CREDIT_RE.sub(" ", text)
    text = PHOTO_CREDIT_RE.sub(" ", text)
    # Exception: the nav label "AI opportunities" contains AI.
    # reason: site-wide navigation label
    text = text.replace("AI opportunities", " ")
    return text


def _first_use_spelled_out(text: str, acronym: str, expansion: str) -> bool:
    pattern = re.compile(rf"(?<![A-Za-z0-9]){re.escape(acronym)}(?![A-Za-z0-9])")
    match = None
    for candidate in pattern.finditer(text):
        after = text[candidate.end() : candidate.end() + 4]
        before = text[max(0, candidate.start() - 7) : candidate.start()]
        if acronym == "US" and text[candidate.end() : candidate.end() + 1] == "$":
            continue
        # Legal entity name; do not treat the US in "US SFR Owner, LLC" as an acronym.
        if acronym == "US" and text[candidate.start() : candidate.start() + len("US SFR Owner, LLC")] == "US SFR Owner, LLC":
            continue
        if acronym == "SARS" and after.startswith("-CoV"):
            continue
        if acronym == "PV" and before.endswith("Oxford "):
            continue
        match = candidate
        break
    if match is None:
        return True
    # The "Where AI can help" section heading precedes the intro, which expands AI.
    if acronym == "AI" and text[:match.start()].endswith("Where "):
        if re.match(
            r"AI can help\s+(?:Last reviewed\s+[A-Za-z]{3,9}\.?\s+\d{1,2},\s+\d{4}\s+)?"
            r"What artificial intelligence \(AI\) already does on this problem, "
            r"what builders can take on, and where AI won't help\.",
            text[match.start():],
        ):
            return True
    nearby = text[
        max(0, match.start() - len(expansion) - 8) : match.end() + max(len(expansion), 8) + 48
    ]
    if expansion and expansion in nearby:
        return True
    # Accept an existing first-use form such as "Hydrofluorocarbons (HFCs)"
    # or a nested form such as "messenger ribonucleic acid (RNA) (mRNA)".
    if match.start() > 0 and text[match.start() - 1] == "(" and text[match.end() : match.end() + 1] == ")":
        return bool(re.search(r"[A-Za-z]", text[max(0, match.start() - 80) : match.start()]))
    window = text[max(0, match.start() - 120) : match.end() + 1]
    if re.search(rf"[A-Za-z][^()]{{0,120}}\({re.escape(acronym)}\)", window):
        return True
    # Accept "spelled-out name, or ACRONYM" inside the same parentheses.
    if expansion:
        spelled = expansion.split("(", 1)[0].strip(" ,")
        prior = text[max(0, match.start() - 160) : match.start()]
        if spelled and spelled.lower() in prior.lower() and "(" in prior and ")" in text[match.end() : match.end() + 3]:
            return True
    return False


def test_glossary_lists_banned_and_needs_expansion_terms():
    glossary = load_glossary()
    kinds = {item["kind"] for item in glossary["terms"]}
    assert "banned" in kinds
    assert "needs-expansion" in kinds
    assert "needs-explanation" in kinds
    for item in glossary["terms"]:
        assert item["kind"] in {"banned", "needs-expansion", "needs-explanation"}
        assert item["term"]
        assert item.get("why")
        if item["kind"] == "needs-expansion":
            assert item.get("expansion")
        if item["kind"] == "needs-explanation":
            assert item.get("explanation")


def test_cleaned_problem_pages_avoid_banned_jargon_and_unexpanded_acronyms(db_path):
    glossary = load_glossary()
    cleaned = glossary.get("cleaned_slugs") or []
    assert cleaned, "cleaned_slugs allowlist is empty"
    assert len(cleaned) == len(set(cleaned))
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    client = app.test_client()
    rows = query(db_path, "SELECT id, slug FROM problems ORDER BY id")
    assert len(rows) == 98
    by_slug = {row["slug"]: row["id"] for row in rows}
    missing = [slug for slug in cleaned if slug not in by_slug]
    assert missing == []
    assert [by_slug[slug] for slug in cleaned] == list(range(1, 49))

    banned = [item["term"] for item in glossary["terms"] if item["kind"] == "banned"]
    expansions = [
        item for item in glossary["terms"] if item["kind"] == "needs-expansion"
    ]
    expansions.sort(key=lambda item: len(item["term"]), reverse=True)
    explanations = [
        item for item in glossary["terms"] if item["kind"] == "needs-explanation"
    ]

    failures = []
    for slug in cleaned:
        response = client.get(f"/problems/{slug}")
        assert response.status_code == 200, slug
        text = visible_text(response.get_data(as_text=True)).replace(FOOTER_SHORT_LINE, " ")
        lowered = text.lower()
        for term in banned:
            if term.lower() in lowered:
                failures.append(f"{slug}: banned term {term!r}")
        for item in expansions:
            if not _first_use_spelled_out(text, item["term"], item["expansion"]):
                failures.append(
                    f"{slug}: {item['term']} appears before {item['expansion']!r}"
                )
        for item in explanations:
            accepted = [item["explanation"]]
            if item.get("alt_explanation"):
                accepted.append(item["alt_explanation"])
            if not any(_first_use_explained(text, item["term"], explanation) for explanation in accepted):
                failures.append(
                    f"{slug}: {item['term']} appears before explanation {item['explanation']!r}"
                )
    assert failures == []


def _first_use_explained(text: str, term: str, explanation: str) -> bool:
    if term == "shrink":
        pattern = re.compile(r"\bshrink\b", re.I)
    elif term in {"Mt", "kt", "MWe", "NGO", "GMOs", "GWh", "HTS"}:
        pattern = re.compile(rf"(?<![A-Za-z0-9]){re.escape(term)}(?![A-Za-z0-9])")
    else:
        pattern = re.compile(re.escape(term), re.I)
    match = pattern.search(text)
    if match is None:
        return True
    window = text[match.start() : match.end() + max(len(explanation), 8) + 160]
    if explanation.lower() in window.lower():
        return True
    return False


def _plasma_explanations(item: dict) -> list[str]:
    explanations = [item.get("explanation") or ""]
    if item.get("alt_explanation"):
        explanations.append(item["alt_explanation"])
    return [value for value in explanations if value]
