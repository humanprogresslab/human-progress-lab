"""Catch doubled words, doubled acronyms, and stray trailing words."""
from __future__ import annotations

import json
import re
from pathlib import Path

_APP = Path(__file__).resolve().parent.parent / "app"
REWRITES = json.loads((_APP / "copy_plain_language_rewrites.json").read_text())
REWRITES_B2 = json.loads((_APP / "copy_plain_language_rewrites_b2.json").read_text())
REWRITES_B3 = json.loads((_APP / "copy_plain_language_rewrites_b3.json").read_text())
REWRITES_B4 = json.loads((_APP / "copy_plain_language_rewrites_b4.json").read_text())

DOUBLED_WORD_RE = re.compile(r"\b([A-Za-z][A-Za-z'-]*)\s+\1\b", re.I)
DOUBLED_ACRONYM_RE = re.compile(
    r"\b((?:[A-Z]\.){2,}|[A-Z]{2,})\s+\1\b"
)
STRAY_TRAILING_RE = re.compile(
    r"(?:"
    r"whenever it is needed source|"
    r"trialss|"
    r"\ban U\.S\.|"
    r"received an U\.S\.|"
    r"genetic material coverage|"
    r"genetic data capacity"
    r")",
    re.I,
)


def _rewritten_strings(payload=None):
    payload = REWRITES if payload is None else payload
    rows = []
    for item in payload["problems"]:
        slug = item["slug"]
        rows.append((f"{slug}:title", item["new_title"]))
        rows.append((f"{slug}:description", item["new_description"]))
        for index, note in enumerate(item["notes"]):
            rows.append((f"{slug}:note_title:{index}", note["new_title"]))
            rows.append((f"{slug}:note_content:{index}", note["new_content"]))
            rows.append((f"{slug}:note_author:{index}", note["new_author"]))
        for index, media in enumerate(item["media"]):
            rows.append((f"{slug}:caption:{index}", media["new_caption"]))
        for index, call in enumerate(item["calls"]):
            rows.append((f"{slug}:call_title:{index}", call["new_title"]))
            rows.append((f"{slug}:call_hint:{index}", call["new_hint"]))
        for index, thread in enumerate(item.get("threads") or []):
            rows.append((f"{slug}:thread_title:{index}", thread["new_title"]))
            rows.append((f"{slug}:thread_body:{index}", thread["new_body"]))
    for index, comment in enumerate(payload.get("comments") or []):
        rows.append((f"comment:{index}", comment["new_body"]))
    return rows


def _grammar_failures(payload):
    failures = []
    for pair_id, text in _rewritten_strings(payload):
        value = text or ""
        doubled = DOUBLED_WORD_RE.search(value)
        if doubled:
            failures.append(f"{pair_id}: doubled word {doubled.group(0)!r}")
        acronym = DOUBLED_ACRONYM_RE.search(value)
        if acronym:
            failures.append(f"{pair_id}: doubled acronym {acronym.group(0)!r}")
        stray = STRAY_TRAILING_RE.search(value)
        if stray:
            failures.append(f"{pair_id}: stray trailing words {stray.group(0)!r}")
    return failures


def test_rewritten_strings_avoid_doubled_words_acronyms_and_stray_endings():
    assert _grammar_failures(REWRITES) == []


def test_batch2_rewritten_strings_avoid_doubled_words_acronyms_and_stray_endings():
    assert _grammar_failures(REWRITES_B2) == []


def test_batch3_rewritten_strings_avoid_doubled_words_acronyms_and_stray_endings():
    assert _grammar_failures(REWRITES_B3) == []


def test_batch4_rewritten_strings_avoid_doubled_words_acronyms_and_stray_endings():
    assert _grammar_failures(REWRITES_B4) == []
