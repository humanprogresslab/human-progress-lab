"""One-time seed of curator-editable problem short answers.

The reviewable source of truth is ``data/short-answers.csv``. The seed fills
only empty ``problems.short_answer`` values. Later markers also replace rows
that still hold any earlier generated CSV text from this branch, so a
database seeded at c42fc96, 0b47214, 409ee53, 9961bbc, d82765d, c9af21d,
4888932, or ad7c3be can pick up the current answers without overwriting
curator edits.
"""
from __future__ import annotations

import csv
from pathlib import Path

SHORT_ANSWER_SEED_KEY = "seed_short_answers_v8"
SHORT_ANSWER_SEED_V7_KEY = "seed_short_answers_v7"
SHORT_ANSWER_SEED_V6_KEY = "seed_short_answers_v6"
SHORT_ANSWER_SEED_V5_KEY = "seed_short_answers_v5"
SHORT_ANSWER_SEED_V4_KEY = "seed_short_answers_v4"
SHORT_ANSWER_SEED_V3_KEY = "seed_short_answers_v3"
SHORT_ANSWER_SEED_V2_KEY = "seed_short_answers_v2"
SHORT_ANSWER_SEED_V1_KEY = "seed_short_answers_v1"
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
CSV_PATH = DATA_DIR / "short-answers.csv"
PREVIOUS_CSV_PATH = DATA_DIR / "short-answers-v1.csv"
PRIOR_CSV_PATHS = (
    DATA_DIR / "short-answers-c42fc96.csv",
    DATA_DIR / "short-answers-v1.csv",
    DATA_DIR / "short-answers-409ee53.csv",
    DATA_DIR / "short-answers-9961bbc.csv",
    DATA_DIR / "short-answers-d82765d.csv",
    DATA_DIR / "short-answers-c9af21d.csv",
    DATA_DIR / "short-answers-4888932.csv",
    DATA_DIR / "short-answers-ad7c3be.csv",
)


def load_short_answer_rows(path: Path | None = None) -> list[dict]:
    csv_path = path or CSV_PATH
    if not csv_path.is_file():
        return []
    with csv_path.open(newline="", encoding="utf-8") as handle:
        return [
            {
                "slug": (row.get("slug") or "").strip(),
                "short_answer": str(row.get("short_answer") or "").strip(),
                "source_fields_used": (row.get("source_fields_used") or "").strip(),
                "changed_vs_previous": (row.get("changed_vs_previous") or "").strip(),
            }
            for row in csv.DictReader(handle)
            if (row.get("slug") or "").strip()
        ]


def _prior_answers() -> dict[str, set[str]]:
    priors: dict[str, set[str]] = {}
    for path in PRIOR_CSV_PATHS:
        if not path.is_file():
            continue
        with path.open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                slug = (row.get("slug") or "").strip()
                raw = str(row.get("short_answer") or "")
                if not slug or not raw:
                    continue
                bucket = priors.setdefault(slug, set())
                bucket.add(raw)
                bucket.add(raw.strip())
    return priors


def seed_short_answers(conn) -> list[str]:
    """Fill empty short answers once. Safe to call on every startup."""
    from .db import _columns, _meta, _set_meta, _tables

    if _meta(conn, SHORT_ANSWER_SEED_KEY) is not None:
        return []
    tables = _tables(conn)
    if "problems" not in tables:
        return []
    if "short_answer" not in _columns(conn, "problems"):
        return []

    priors = _prior_answers()
    filled = 0
    for row in load_short_answer_rows():
        if not row["short_answer"]:
            continue
        known = sorted(priors.get(row["slug"], set()) - {row["short_answer"]})
        if known:
            placeholders = ", ".join("?" for _ in known)
            cur = conn.execute(
                "UPDATE problems SET short_answer = ? "
                "WHERE slug = ? AND ("
                "short_answer IS NULL OR trim(short_answer) = '' "
                f"OR short_answer IN ({placeholders})"
                ")",
                (row["short_answer"], row["slug"], *known),
            )
        else:
            cur = conn.execute(
                "UPDATE problems SET short_answer = ? "
                "WHERE slug = ? AND (short_answer IS NULL OR trim(short_answer) = '')",
                (row["short_answer"], row["slug"]),
            )
        filled += cur.rowcount or 0
    _set_meta(conn, SHORT_ANSWER_SEED_KEY, "done")
    if _meta(conn, SHORT_ANSWER_SEED_V7_KEY) is None:
        _set_meta(conn, SHORT_ANSWER_SEED_V7_KEY, "done")
    if _meta(conn, SHORT_ANSWER_SEED_V6_KEY) is None:
        _set_meta(conn, SHORT_ANSWER_SEED_V6_KEY, "done")
    if _meta(conn, SHORT_ANSWER_SEED_V5_KEY) is None:
        _set_meta(conn, SHORT_ANSWER_SEED_V5_KEY, "done")
    if _meta(conn, SHORT_ANSWER_SEED_V4_KEY) is None:
        _set_meta(conn, SHORT_ANSWER_SEED_V4_KEY, "done")
    if _meta(conn, SHORT_ANSWER_SEED_V3_KEY) is None:
        _set_meta(conn, SHORT_ANSWER_SEED_V3_KEY, "done")
    if _meta(conn, SHORT_ANSWER_SEED_V2_KEY) is None:
        _set_meta(conn, SHORT_ANSWER_SEED_V2_KEY, "done")
    if _meta(conn, SHORT_ANSWER_SEED_V1_KEY) is None:
        _set_meta(conn, SHORT_ANSWER_SEED_V1_KEY, "done")
    if filled:
        return [f"seeded {filled} problem short answers"]
    return []
