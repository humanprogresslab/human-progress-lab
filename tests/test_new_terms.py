"""Fail when a batch-1 rewrite leaves a technical term unexplained.

Candidate terms are collected from each rewritten string in the pairs fixture:

- glossary terms from ``jargon_glossary.yml``, matched on token boundaries
- ALL-CAPS tokens of two or more letters, matched case-sensitively
- words of six or more letters that are not in the common-English wordlist
  ``tests/fixtures/common_english_words.txt`` (SCOWL / wamerican), including
  hyphenated words when any part is missing from that list

A rewrite fails when it introduces a candidate that is absent from the
original string and is not explained in the same string or earlier on the
same problem page. Earlier page text follows the rendered problem page:
title, overview, captions, bottleneck titles, open-question hints, then
research-note bodies. A candidate counts as explained when the glossary
expansion or explanation is present, a parenthetical gloss follows within
eight words, or a ``meaning`` clause follows the term.

Glossary terms marked ``needs-explanation`` must also carry their glossary
explanation in the same string or earlier on the page, even if the original
string already used them. A generic nearby ``meaning`` clause does not count.
The explanation must contain the glossary's required definition words, or
match the glossary explanation. That rule is what catches jargon this batch
kept without a plain gloss.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from test_jargon_glossary import load_glossary

FIXTURE = Path(__file__).with_name("fixtures") / "copy_plain_language_b1_pairs.json"
WORDLIST = Path(__file__).with_name("fixtures") / "common_english_words.txt"
REWRITES = Path(__file__).resolve().parent.parent / "app" / "copy_plain_language_rewrites.json"

WORD_RE = re.compile(r"[A-Za-z][A-Za-z'-]*")
CAPS_RE = re.compile(r"(?<![A-Za-z0-9])[A-Z]{2,}[0-9]*(?![A-Za-z0-9])")
PAREN_AHEAD_RE = re.compile(r"^(?:\W+\w+){0,8}\W*\([^)]{2,}\)")
MEANING_AHEAD_RE = re.compile(r"^.{0,48}\b(?:meaning|which means|that is)\b", re.I | re.S)

# The six unexplained terms QA named for this round.
ROUND_TERMS = (
    "unbankable",
    "bankable utility-scale adoption",
    "gigafactories",
    "directional drilling",
    "plasma",
    "neutron-resistant first-wall materials",
)


def _words() -> set[str]:
    return {line.strip() for line in WORDLIST.read_text().splitlines() if line.strip()}


def _term_pattern(term: str, *, caps: bool = False) -> re.Pattern:
    flags = 0 if caps or term.isupper() else re.I
    return re.compile(rf"(?<![A-Za-z0-9]){re.escape(term)}(?![A-Za-z0-9])", flags)


def _stem_known(word: str, words: set[str]) -> bool:
    value = word.lower().strip("'")
    if value.endswith("'s"):
        value = value[:-2]
    if value in words:
        return True
    for suffix, cut in (("s", 1), ("es", 2), ("ed", 2), ("ing", 3), ("ly", 2)):
        if value.endswith(suffix) and value[:-cut] in words:
            return True
    if value.endswith("ies") and value[:-3] + "y" in words:
        return True
    return False


def _common_token(token: str, words: set[str]) -> bool:
    parts = [part for part in re.split(r"[-']", token) if part]
    return bool(parts) and all(_stem_known(part, words) for part in parts)


def _page_fields(item: dict) -> list[tuple[str, str]]:
    # Match the problem page: title, overview, captions, bottleneck titles,
    # open-question hints, then research-note bodies.
    rows = [("title", item["new_title"]), ("description", item["new_description"])]
    for index, media in enumerate(item["media"]):
        rows.append((f"caption:{index}", media["new_caption"]))
    for index, note in enumerate(item["notes"]):
        rows.append((f"note_title:{index}", note["new_title"]))
    for index, call in enumerate(item["calls"]):
        rows.append((f"call_title:{index}", call["new_title"]))
        rows.append((f"call_hint:{index}", call["new_hint"]))
    for index, note in enumerate(item["notes"]):
        rows.append((f"note_content:{index}", note["new_content"]))
        rows.append((f"note_author:{index}", note["new_author"]))
    for index, thread in enumerate(item.get("threads") or []):
        rows.append((f"thread_title:{index}", thread["new_title"]))
        rows.append((f"thread_body:{index}", thread["new_body"]))
    return rows


def _earlier_text(item: dict | None, field: str) -> str:
    if item is None:
        return ""
    earlier = []
    for name, text in _page_fields(item):
        if name == field:
            break
        earlier.append(text or "")
    return " ".join(earlier)


def _explained(term: str, context: str, glossary_item: dict | None, glossary: list[dict] | None = None) -> bool:
    if glossary_item:
        for key in ("explanation", "expansion"):
            value = glossary_item.get(key) or ""
            if value and value.lower() in context.lower():
                return True
    # A word that appears only inside a glossary gloss is part of the explanation.
    for item in glossary or []:
        for key in ("explanation", "expansion"):
            value = item.get(key) or ""
            if term.lower() in value.lower() and value.lower() in context.lower():
                return True
    caps = term.isupper()
    for match in _term_pattern(term, caps=caps).finditer(context):
        after = context[match.end() :]
        before = context[max(0, match.start() - 90) : match.start()]
        if PAREN_AHEAD_RE.search(after) or MEANING_AHEAD_RE.search(after):
            return True
        if match.start() > 0 and context[match.start() - 1] == "(" and re.search(r"[A-Za-z]{3,}", before):
            return True
    return False


def _candidates(rewritten: str, glossary: list[dict], words: set[str]) -> list[tuple[str, dict | None]]:
    found: list[tuple[str, dict | None]] = []
    seen: set[str] = set()
    ordered = sorted(glossary, key=lambda item: len(item["term"]), reverse=True)
    for item in ordered:
        if item.get("kind") == "banned":
            continue
        term = item["term"]
        if _term_pattern(term).search(rewritten) and term.lower() not in seen:
            found.append((term, item))
            seen.add(term.lower())
    for token in CAPS_RE.findall(rewritten):
        if token.lower() not in seen:
            found.append((token, None))
            seen.add(token.lower())
    for token in WORD_RE.findall(rewritten):
        raw = token[:-2] if token.lower().endswith("'s") else token
        if len(raw) < 6 or raw[0].isupper() or raw.lower() in seen:
            continue
        if _common_token(raw, words):
            continue
        found.append((raw, None))
        seen.add(raw.lower())
    return found


def new_term_failures(pairs: list[dict], rewrites: dict, glossary: list[dict], words: set[str]) -> list[str]:
    by_slug = {item["slug"]: item for item in rewrites["problems"]}
    failures = []
    for pair in pairs:
        original = pair["original"] or ""
        rewritten = pair["rewritten"] or ""
        context = f"{_earlier_text(by_slug.get(pair['slug']), pair['field'])} {rewritten}".strip()
        for term, item in _candidates(rewritten, glossary, words):
            introduced = not _term_pattern(term, caps=term.isupper()).search(original)
            needs_explanation = bool(item and item.get("kind") == "needs-explanation")
            if not introduced and not needs_explanation:
                continue
            if needs_explanation:
                accepted = [
                    (item.get("explanation") or "").lower(),
                    (item.get("alt_explanation") or "").lower(),
                    (item.get("blood_explanation") or "").lower(),
                ]
                if any(explanation and explanation in context.lower() for explanation in accepted):
                    continue
            elif _explained(term, rewritten, item, glossary) or _explained(term, context, item, glossary):
                continue
            reason = "introduced" if introduced else "unexplained"
            failures.append(f"{pair['id']}: {reason} term {term!r}")
    return failures


def test_rewrites_explain_introduced_and_glossary_terms():
    payload = json.loads(FIXTURE.read_text())
    rewrites = json.loads(REWRITES.read_text())
    glossary = load_glossary()["terms"]
    words = _words()
    assert words, "common-English wordlist is empty"
    failures = new_term_failures(payload["pairs"], rewrites, glossary, words)
    assert failures == []


def test_batch2_rewrites_explain_introduced_and_glossary_terms():
    fixture = Path(__file__).with_name("fixtures") / "copy_plain_language_b2_pairs.json"
    rewrites_path = Path(__file__).resolve().parent.parent / "app" / "copy_plain_language_rewrites_b2.json"
    payload = json.loads(fixture.read_text())
    rewrites = json.loads(rewrites_path.read_text())
    glossary = load_glossary()["terms"]
    words = _words()
    failures = new_term_failures(payload["pairs"], rewrites, glossary, words)
    assert failures == []


GREEN_FUEL_RE = re.compile(
    r"\bgreen(?:[-\s]+\w+){0,4}[-\s]+(?:e-fuels?|fuels?|hydrogen|methanol|ammonia)\b"
    r"|\b(?:e-fuels?|hydrogen|methanol|ammonia)\b(?:\s+\w+){0,4}\s+\bgreen\b",
    re.I,
)
CLEAN_ELECTRICITY_GLOSS_RE = re.compile(
    r"(?:green(?:[-\s]+\w+){0,4}[-\s]+(?:e-fuels?|fuels?|hydrogen|methanol|ammonia)"
    r"|(?:e-fuels?|hydrogen|methanol|ammonia))"
    r".{0,80}clean electricity",
    re.I | re.S,
)
EVENT_NAME_RE = re.compile(
    r"\b(?:ACL RepL4NLP(?: 2025)?|ACEEE Summer Study on Energy Efficiency in Buildings|"
    r"AI for African Languages Conference(?: 2026)?)\b"
)


def _green_fuel_clean_electricity_failures(pairs) -> list[str]:
    failures = []
    for pair in pairs:
        rewritten = pair["rewritten"]
        if "clean electricity" not in rewritten.lower():
            continue
        if (
            GREEN_FUEL_RE.search(rewritten)
            or GREEN_FUEL_RE.search(pair["original"])
            or CLEAN_ELECTRICITY_GLOSS_RE.search(rewritten)
        ):
            failures.append(pair["id"])
    return failures


def _rewrite_strings(rewrites) -> list[str]:
    texts = []
    for item in rewrites["problems"]:
        texts.extend([item.get("new_title") or "", item.get("new_description") or ""])
        for note in item.get("notes") or []:
            texts.extend([note.get("new_title") or "", note.get("new_content") or ""])
        for call in item.get("calls") or []:
            texts.extend([call.get("new_title") or "", call.get("new_hint") or ""])
        for media in item.get("media") or []:
            texts.append(media.get("new_caption") or "")
    return texts


def _event_name_failures(pairs) -> list[str]:
    failures = []
    for pair in pairs:
        for name in EVENT_NAME_RE.findall(pair["original"]):
            if name not in pair["rewritten"]:
                failures.append(f"{pair['id']}: {name}")
    return failures


def test_batch3_rewrites_explain_introduced_and_glossary_terms():
    fixture = Path(__file__).with_name("fixtures") / "copy_plain_language_b3_pairs.json"
    rewrites_path = Path(__file__).resolve().parent.parent / "app" / "copy_plain_language_rewrites_b3.json"
    payload = json.loads(fixture.read_text())
    rewrites = json.loads(rewrites_path.read_text())
    glossary = load_glossary()["terms"]
    words = _words()
    failures = new_term_failures(payload["pairs"], rewrites, glossary, words)
    assert failures == []


def test_batch3_green_fuels_are_not_glossed_as_clean_electricity():
    fixture = Path(__file__).with_name("fixtures") / "copy_plain_language_b3_pairs.json"
    rewrites_path = Path(__file__).resolve().parent.parent / "app" / "copy_plain_language_rewrites_b3.json"
    payload = json.loads(fixture.read_text())
    rewrites = json.loads(rewrites_path.read_text())
    assert _green_fuel_clean_electricity_failures(payload["pairs"]) == []
    glossed = [
        text
        for text in _rewrite_strings(rewrites)
        if "clean electricity" in text.lower()
        and (GREEN_FUEL_RE.search(text) or CLEAN_ELECTRICITY_GLOSS_RE.search(text))
    ]
    assert glossed == []


# Journal and study names stay intact even when they contain an acronym.
_BATCH4_NAME_SPANS = (
    "AWWA Water Science",
    "PLOS Computational Biology",
    "PLOS One",
    "BMC Public Health",
    "New England Journal of Medicine",
    "WHO Immediate KMC Study Group",
)


def _batch4_page_text(item: dict) -> str:
    parts = [item.get("new_title") or "", item.get("improved_new_description") or item.get("new_description") or ""]
    for media in item.get("media") or []:
        parts.append(media.get("new_caption") or "")
    for note in item.get("notes") or []:
        parts.append(note.get("new_title") or "")
    for call in item.get("calls") or []:
        parts.append(call.get("new_title") or "")
        parts.append(call.get("new_hint") or "")
    for note in item.get("notes") or []:
        parts.append(note.get("new_content") or "")
        parts.append(note.get("new_author") or "")
    return "\n".join(parts)


def _batch4_strings(rewrites: dict) -> list[tuple[str, str]]:
    rows = []
    for item in rewrites["problems"]:
        slug = item["slug"]
        rows.append((f"{slug}:title", item.get("new_title") or ""))
        rows.append((f"{slug}:description", item.get("new_description") or ""))
        if item.get("improved_new_description"):
            rows.append((f"{slug}:improved_description", item["improved_new_description"]))
        for index, note in enumerate(item.get("notes") or []):
            rows.append((f"{slug}:note_title:{index}", note.get("new_title") or ""))
            rows.append((f"{slug}:note_content:{index}", note.get("new_content") or ""))
            rows.append((f"{slug}:note_author:{index}", note.get("new_author") or ""))
        for index, call in enumerate(item.get("calls") or []):
            rows.append((f"{slug}:call_title:{index}", call.get("new_title") or ""))
            rows.append((f"{slug}:call_hint:{index}", call.get("new_hint") or ""))
        for index, media in enumerate(item.get("media") or []):
            rows.append((f"{slug}:caption:{index}", media.get("new_caption") or ""))
    return rows


def _acronym_used(term: str, text: str) -> bool:
    pattern = re.compile(rf"(?<![A-Za-z0-9]){re.escape(term)}(?![A-Za-z0-9$])")
    stripped = text
    for name in _BATCH4_NAME_SPANS:
        stripped = stripped.replace(name, " ")
    return pattern.search(stripped) is not None


def _acronym_covered(item: dict, page: str) -> bool:
    expansion = item.get("expansion") or ""
    if expansion and expansion.lower() in page.lower():
        return True
    spelled = expansion.split("(", 1)[0].strip(" ,")
    if spelled and spelled.lower() in page.lower():
        return True
    term = item["term"]
    # A parenthetical expansion such as "artificial intelligence (AI)" counts.
    if re.search(rf"[A-Za-z][^()]{{0,80}}\({re.escape(term)}\)", page):
        return True
    return False


def test_batch4_rewrites_explain_introduced_and_glossary_terms():
    rewrites_path = Path(__file__).resolve().parent.parent / "app" / "copy_plain_language_rewrites_b4.json"
    rewrites = json.loads(rewrites_path.read_text())
    glossary = load_glossary()["terms"]
    failures = []
    for pair_id, text in _batch4_strings(rewrites):
        if ", meaning " in text:
            failures.append(f"{pair_id}: gloss pattern ', meaning '")
        if "superheated gas" in text.lower():
            failures.append(f"{pair_id}: fusion plasma described as superheated gas")
        if "note_title:" in pair_id and re.search(r"\bmeaning\b", text, re.I):
            failures.append(f"{pair_id}: gloss in note title")
    expansions = [item for item in glossary if item.get("kind") == "needs-expansion"]
    for item in rewrites["problems"]:
        page = _batch4_page_text(item)
        for term in expansions:
            if not _acronym_used(term["term"], page):
                continue
            if not _acronym_covered(term, page):
                failures.append(f"{item['slug']}: {term['term']} used without expansion or explanation")
    assert failures == []


def test_batch3_event_and_workshop_names_stay_verbatim():
    fixture = Path(__file__).with_name("fixtures") / "copy_plain_language_b3_pairs.json"
    payload = json.loads(fixture.read_text())
    assert _event_name_failures(payload["pairs"]) == []


def test_circular_plasma_gloss_is_not_an_explanation():
    glossary = load_glossary()["terms"]
    words = _words()
    original = (
        "Beyond plasma net energy, fusion power plants still lack qualified "
        "neutron-resistant first-wall materials and a closed tritium breeding fuel cycle."
    )
    circular = (
        "plasma net energy, meaning net energy from plasma"
    )
    new_line = (
        "Beyond net energy from plasma (superheated gas), fusion power plants still lack "
        "qualified neutron-resistant first-wall materials, meaning inner-wall materials "
        "that withstand neutrons, and a closed tritium breeding fuel cycle, meaning the "
        "plant must make its own tritium fuel."
    )
    rewrites = {
        "problems": [
            {
                "slug": "fusion",
                "new_title": "",
                "new_description": "",
                "notes": [],
                "media": [],
                "calls": [],
                "threads": [],
            }
        ]
    }
    circular_failures = new_term_failures(
        [{"id": "fusion:circular", "slug": "fusion", "field": "title", "original": original, "rewritten": circular}],
        rewrites,
        glossary,
        words,
    )
    new_failures = new_term_failures(
        [{"id": "fusion:new", "slug": "fusion", "field": "title", "original": original, "rewritten": new_line}],
        rewrites,
        glossary,
        words,
    )
    assert any("plasma" in item for item in circular_failures)
    assert new_failures == []


def test_round_jargon_terms_are_glossary_needs_explanation():
    glossary = {item["term"].lower(): item for item in load_glossary()["terms"]}
    missing = []
    for term in ROUND_TERMS:
        item = glossary.get(term.lower())
        if item is None or item.get("kind") != "needs-explanation" or not item.get("explanation"):
            missing.append(term)
    assert missing == []
