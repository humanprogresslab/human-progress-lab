"""Compare factual tokens in original and rewritten catalog strings."""
from __future__ import annotations

import re
from collections import Counter

DOI_RE = re.compile(r"10\.\d{4,9}/[-._;()/:A-Z0-9]+", re.I)
URL_RE = re.compile(r"https?://[^\s\"'<>]+")
PERCENT_RE = re.compile(r"\d+(?:\.\d+)?\s*%")
CURRENCY_RE = re.compile(
    r"(?:US\$|USD|\$|€|£)\s?\d[\d,]*(?:\.\d+)?",
    re.I,
)
DATE_RE = re.compile(
    r"\b(?:\d{4}-\d{2}-\d{2}|"
    r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"
    r"\s+\d{1,2}(?:,\s*|\s+)\d{4}|"
    r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"
    r"\s+\d{4}|"
    r"(?:19|20)\d{2})\b"
)
# Author or organization immediately tied to a year, including possessives.
CITATION_RE = re.compile(
    r"\b([A-Z][A-Za-z0-9&.-]{1,40})(?:['’]s)?\s+((?:19|20)\d{2})\b"
)
UNIT_TOKEN_RE = re.compile(
    r"(?<![A-Za-z])(?:%|ppm|GW|MW|MWh|kWh|GWh|km|kg|°C|hectares?|tons?|tonnes?|"
    r"Mt|Gt|ppm)(?![A-Za-z])"
)
NUMBER_RE = re.compile(r"\d+(?:\.\d+)?")

_NUMBER_WORDS = (
    ("zero", "0"),
    ("one", "1"),
    ("two", "2"),
    ("three", "3"),
    ("four", "4"),
    ("five", "5"),
    ("six", "6"),
    ("seven", "7"),
    ("eight", "8"),
    ("nine", "9"),
    ("ten", "10"),
    ("eleven", "11"),
    ("twelve", "12"),
    ("thirteen", "13"),
    ("fourteen", "14"),
    ("fifteen", "15"),
    ("sixteen", "16"),
    ("seventeen", "17"),
    ("eighteen", "18"),
    ("nineteen", "19"),
    ("twenty", "20"),
    ("thirty", "30"),
    ("forty", "40"),
    ("fifty", "50"),
    ("sixty", "60"),
    ("seventy", "70"),
    ("eighty", "80"),
    ("ninety", "90"),
)
_NUMBER_WORD_RE = re.compile(
    r"\b(" + "|".join(word for word, _ in _NUMBER_WORDS) + r")\b",
    re.I,
)
_NUMBER_WORD_MAP = {word: digit for word, digit in _NUMBER_WORDS}

# Spelling out a name can repeat a digit or year already encoded in the original
# token. The original token must still be present.
ALLOWLIST = {
    "pandemic-early-detection-and-rapid-response:note_content:0": (
        "Spelling out SARS-CoV-2 repeats the virus number already present in SARS-CoV-2."
    ),
    "pandemic-early-detection-and-rapid-response:note_content:2": (
        "Spelling out COVID-19 states 2019, the year already encoded in COVID-19."
    ),
    "foundational-learning-in-low-income-countries:call_title:2": (
        "Restoring the learning-poverty definition adds the age-10 scope that the original question left implicit."
    ),
    "producing-low-emissions-hydrogen-cheaply-enough-to-decarbonize-industry:note_title:0": (
        "Expanding Mt adds the spelled-out unit tons while the original Mt token stays."
    ),
}


def normalize_spelled_numbers(text: str) -> str:
    """Turn spelled-out cardinals into digits so 'three in five' matches '3 in 5'."""

    def replace(match: re.Match) -> str:
        return _NUMBER_WORD_MAP[match.group(1).lower()]

    return _NUMBER_WORD_RE.sub(replace, text or "")


def _clean(text: str) -> str:
    text = URL_RE.sub(" ", text or "")
    return normalize_spelled_numbers(text)


def _currency_key(raw: str) -> str:
    compact = re.sub(r"\s+", "", raw)
    compact = compact.replace("US$", "$").replace("USD", "$")
    return compact


def extract_facts(text: str) -> dict[str, Counter]:
    source = text or ""
    cleaned = _clean(source)
    # Keep a parenthetical acronym so "Organization (UNESCO)'s 2026" still
    # matches the original citation "UNESCO's 2026".
    citation_text = re.sub(r"\(([A-Z][A-Z0-9-]{1,20})\)", r" \1 ", cleaned)
    citation_text = re.sub(r"\s+(['’]s)\b", r"\1", citation_text)
    return {
        "doi": Counter(DOI_RE.findall(source)),
        "percent": Counter(re.sub(r"\s+", "", item) for item in PERCENT_RE.findall(cleaned)),
        "currency": Counter(_currency_key(item) for item in CURRENCY_RE.findall(cleaned)),
        "date": Counter(DATE_RE.findall(cleaned)),
        "unit": Counter(UNIT_TOKEN_RE.findall(cleaned)),
        "citation": Counter(
            f"{author} {year}" for author, year in CITATION_RE.findall(citation_text)
        ),
        "number": Counter(NUMBER_RE.findall(cleaned)),
    }


def drift_failures(pair_id: str, original: str, rewritten: str) -> list[str]:
    before = extract_facts(original)
    after = extract_facts(rewritten)
    failures = []
    for kind in before:
        if before[kind] == after[kind]:
            continue
        missing = before[kind] - after[kind]
        added = after[kind] - before[kind]
        if missing:
            failures.append(f"{kind} missing {dict(missing)}")
        if added:
            failures.append(f"{kind} added {dict(added)}")
    if failures and pair_id in ALLOWLIST:
        # Allowlisted expansions may add a spelled-out number or year, but every
        # original factual token must still be present.
        leftover = []
        for kind in before:
            missing = before[kind] - after[kind]
            if missing:
                leftover.append(f"{kind} missing {dict(missing)}")
        return leftover
    return failures
