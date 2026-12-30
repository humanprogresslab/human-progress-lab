#!/usr/bin/env python3
"""Assemble sourced short answers from a fully migrated catalog database."""
from __future__ import annotations

import csv
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from app import create_app
from app.atlas import split_overview
from app.config import TestConfig
from app.db import connect_sqlite
from app.short_answer_assemble import (
    as_sentence,
    ends_mid_entity,
    first_usable_progress,
    usable_progress_sentence,
)
from test_jargon_glossary import (
    _first_use_explained,
    _first_use_spelled_out,
    load_glossary,
)

OUT = ROOT / "data" / "short-answers.csv"
PREVIOUS = ROOT / "data" / "short-answers-v1.csv"
TYPE_SCORE = {
    "Existing Work": 30,
    "Paper": 22,
    "Research Note": 16,
    "Organization": 6,
    "Bottleneck": 20,
}


def glossary_ok(text: str, glossary: dict) -> bool:
    lowered = text.lower()
    for item in glossary["terms"]:
        if item["kind"] == "banned" and item["term"].lower() in lowered:
            return False
    expansions = [item for item in glossary["terms"] if item["kind"] == "needs-expansion"]
    expansions.sort(key=lambda item: len(item["term"]), reverse=True)
    for item in expansions:
        if not _first_use_spelled_out(text, item["term"], item["expansion"]):
            return False
    for item in glossary["terms"]:
        if item["kind"] != "needs-explanation":
            continue
        accepted = [item["explanation"]]
        if item.get("alt_explanation"):
            accepted.append(item["alt_explanation"])
        if not any(_first_use_explained(text, item["term"], explanation) for explanation in accepted):
            return False
    return True


def note_candidates(note) -> list[tuple[str, str]]:
    title = " ".join((note["title"] or "").split())
    content = " ".join((note["content"] or "").split())
    progress = note["note_type"] != "Bottleneck"
    out = []
    if content:
        sent = first_usable_progress(content) if progress else as_sentence(content)
        if sent and not ends_mid_entity(sent) and (not progress or usable_progress_sentence(sent)):
            out.append((sent, f"{note['note_type']} content: {title}"))
    if title:
        sent = as_sentence(title)
        if sent and not ends_mid_entity(sent) and (not progress or usable_progress_sentence(sent)):
            out.append((sent, f"{note['note_type']} title: {title}"))
    return out


def score(sentence: str, note_type: str, field: str) -> int:
    import re

    value = TYPE_SCORE.get(note_type, 0)
    if field == "content":
        value += 4
    if re.search(r"\b20\d{2}\b", sentence):
        value += 18
    if len(sentence) >= 80:
        value += 12
    elif len(sentence) >= 50:
        value += 6
    return value


def ranked_candidates(notes) -> list[tuple[int, str, str]]:
    ranked = []
    for note in notes:
        for sentence, source in note_candidates(note):
            field = "content" if " content: " in source else "title"
            ranked.append((score(sentence, note["note_type"], field), sentence, source))
    ranked.sort(key=lambda item: item[0], reverse=True)
    seen = set()
    out = []
    for item in ranked:
        if item[1] in seen:
            continue
        seen.add(item[1])
        out.append(item)
    return out


def pick(prefix: str, candidates, glossary: dict, cleaned: bool):
    if not candidates:
        return None
    if not cleaned:
        return candidates[0][1], candidates[0][2]
    for _score, sentence, source in candidates:
        if glossary_ok(prefix + " " + sentence, glossary):
            return sentence, source
    return candidates[0][1], candidates[0][2]


def load_previous() -> dict[str, str]:
    if not PREVIOUS.is_file():
        return {}
    with PREVIOUS.open(newline="", encoding="utf-8") as handle:
        return {
            (row.get("slug") or "").strip(): (row.get("short_answer") or "").strip()
            for row in csv.DictReader(handle)
            if (row.get("slug") or "").strip()
        }


def generate_rows() -> list[dict]:
    db = tempfile.mktemp(suffix=".db")
    create_app(TestConfig, DATABASE=db, SEED_SAMPLE_DATA=True)
    conn = connect_sqlite(db)
    glossary = load_glossary()
    cleaned = set(glossary.get("cleaned_slugs") or [])
    previous = load_previous()
    existing = {}
    if OUT.is_file():
        with OUT.open(newline="", encoding="utf-8") as handle:
            existing = {
                (row.get("slug") or "").strip(): row
                for row in csv.DictReader(handle)
                if (row.get("slug") or "").strip()
            }
    rows = []
    for problem in conn.execute(
        "SELECT id, slug, title, description FROM problems ORDER BY id"
    ):
        overview, _why = split_overview(problem["description"])
        problem_sentence = as_sentence(overview or problem["description"])
        notes = conn.execute(
            "SELECT id, title, content, note_type, updated_at FROM research_notes "
            "WHERE problem_id = ? ORDER BY updated_at DESC, id DESC",
            (problem["id"],),
        ).fetchall()
        progress_notes = [
            n for n in notes if n["note_type"] in ("Existing Work", "Research Note", "Paper", "Organization")
        ]
        bottleneck_notes = [n for n in notes if n["note_type"] == "Bottleneck"]
        progress_cands = ranked_candidates(progress_notes)
        bottleneck_cands = ranked_candidates(bottleneck_notes)
        prefix = f"{problem['title']} {overview} {problem_sentence}"
        is_cleaned = problem["slug"] in cleaned
        progress = pick(prefix, progress_cands, glossary, is_cleaned)
        if progress:
            prefix = prefix + " " + progress[0]
        bottleneck = pick(prefix, bottleneck_cands, glossary, is_cleaned)
        parts = [problem_sentence]
        sources = ["description"]
        if progress:
            parts.append(progress[0])
            sources.append(progress[1])
        if bottleneck:
            parts.append(bottleneck[0])
            sources.append(bottleneck[1])
        short = " ".join(p for p in parts if p)
        kept = existing.get(problem["slug"]) or {}
        if (kept.get("source_fields_used") or "").strip() == "SME domain review replacement":
            short = (kept.get("short_answer") or "").strip() or short
            sources = ["SME domain review replacement"]
        prior = previous.get(problem["slug"])
        rows.append(
            {
                "slug": problem["slug"],
                "short_answer": short,
                "source_fields_used": " | ".join(sources),
                "changed_vs_previous": "yes" if prior != short else "no",
            }
        )
    return rows


def main() -> None:
    rows = generate_rows()
    with OUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["slug", "short_answer", "source_fields_used", "changed_vs_previous"],
        )
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {len(rows)} rows")


if __name__ == "__main__":
    main()
