"""Meaning-drift check for plain-language catalog rewrites."""
from __future__ import annotations

import json
from pathlib import Path

from meaning_drift import ALLOWLIST, drift_failures

FIXTURE = Path(__file__).with_name("fixtures") / "copy_plain_language_b1_pairs.json"


def test_batch2_rewrites_keep_numbers_dates_units_citations_and_dois():
    fixture = Path(__file__).with_name("fixtures") / "copy_plain_language_b2_pairs.json"
    payload = json.loads(fixture.read_text())
    assert payload["batch"] == 2
    assert payload["pairs"], "drift fixture has no rewrite pairs"
    allowlisted = {item["id"]: item["reason"] for item in payload["allowlist"]}
    for item in payload["allowlist"]:
        assert item["reason"].strip()
    failures = []
    for pair in payload["pairs"]:
        found = drift_failures(pair["id"], pair["original"], pair["rewritten"])
        if found and pair["id"] not in allowlisted:
            failures.append(f"{pair['id']}: {found}")
        if not found and pair["id"] in allowlisted:
            failures.append(f"{pair['id']}: allowlisted but no drift")
    assert failures == []


def test_batch3_rewrites_keep_numbers_dates_units_citations_and_dois():
    fixture = Path(__file__).with_name("fixtures") / "copy_plain_language_b3_pairs.json"
    payload = json.loads(fixture.read_text())
    assert payload["batch"] == 3
    assert payload["pairs"], "drift fixture has no rewrite pairs"
    allowlisted = {item["id"]: item["reason"] for item in payload["allowlist"]}
    for item in payload["allowlist"]:
        assert item["reason"].strip()
    failures = []
    for pair in payload["pairs"]:
        found = drift_failures(pair["id"], pair["original"], pair["rewritten"])
        if found and pair["id"] not in allowlisted:
            failures.append(f"{pair['id']}: {found}")
        if not found and pair["id"] in allowlisted:
            failures.append(f"{pair['id']}: allowlisted but no drift")
    assert failures == []


def test_batch4_rewrites_keep_numbers_dates_units_citations_and_dois():
    fixture = Path(__file__).with_name("fixtures") / "copy_plain_language_b4_pairs.json"
    payload = json.loads(fixture.read_text())
    assert payload["batch"] == 4
    assert payload["pairs"], "drift fixture has no rewrite pairs"
    allowlisted = {item["id"]: item["reason"] for item in payload["allowlist"]}
    for item in payload["allowlist"]:
        assert item["reason"].strip()
    failures = []
    for pair in payload["pairs"]:
        found = drift_failures(pair["id"], pair["original"], pair["rewritten"])
        if found and pair["id"] not in allowlisted:
            failures.append(f"{pair['id']}: {found}")
        if not found and pair["id"] in allowlisted:
            failures.append(f"{pair['id']}: allowlisted but no drift")
    assert failures == []


def test_batch_rewrites_keep_numbers_dates_units_citations_and_dois():
    payload = json.loads(FIXTURE.read_text())
    assert payload["batch"] == 1
    assert payload["pairs"], "drift fixture has no rewrite pairs"
    allowlisted = {item["id"]: item["reason"] for item in payload["allowlist"]}
    assert allowlisted == ALLOWLIST
    for item in payload["allowlist"]:
        assert item["reason"].strip()

    failures = []
    for pair in payload["pairs"]:
        found = drift_failures(pair["id"], pair["original"], pair["rewritten"])
        if found:
            failures.append(f"{pair['id']}: {found}")
    assert failures == []
