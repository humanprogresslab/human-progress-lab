"""One-time seed of curator-editable problem short answers.

The reviewable source of truth is ``data/short-answers.csv``. The seed fills
only empty ``problems.short_answer`` values. A later marker also replaces
rows that still hold the previous PR seed, so an earlier fill from this
branch can pick up the reviewed CSV without overwriting curator edits.
"""
from __future__ import annotations

import csv
from pathlib import Path

SHORT_ANSWER_SEED_KEY = "seed_short_answers_v2"
SHORT_ANSWER_SEED_V1_KEY = "seed_short_answers_v1"
CSV_PATH = Path(__file__).resolve().parent.parent / "data" / "short-answers.csv"
PREVIOUS_CSV_PATH = Path(__file__).resolve().parent.parent / "data" / "short-answers-v1.csv"


def load_short_answer_rows(path: Path | None = None) -> list[dict]:
    csv_path = path or CSV_PATH
    if not csv_path.is_file():
        return []
    with csv_path.open(newline="", encoding="utf-8") as handle:
        return [
            {
                "slug": (row.get("slug") or "").strip(),
                "short_answer": (row.get("short_answer") or "").strip(),
                "source_fields_used": (row.get("source_fields_used") or "").strip(),
                "changed_vs_previous": (row.get("changed_vs_previous") or "").strip(),
            }
            for row in csv.DictReader(handle)
            if (row.get("slug") or "").strip()
        ]


def _previous_answers() -> dict[str, str]:
    if not PREVIOUS_CSV_PATH.is_file():
        return {}
    with PREVIOUS_CSV_PATH.open(newline="", encoding="utf-8") as handle:
        return {
            (row.get("slug") or "").strip(): (row.get("short_answer") or "").strip()
            for row in csv.DictReader(handle)
            if (row.get("slug") or "").strip()
        }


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

    previous = _previous_answers()
    filled = 0
    for row in load_short_answer_rows():
        if not row["short_answer"]:
            continue
        prior = previous.get(row["slug"], "")
        if prior:
            cur = conn.execute(
                "UPDATE problems SET short_answer = ? "
                "WHERE slug = ? AND ("
                "short_answer IS NULL OR trim(short_answer) = '' OR short_answer = ?"
                ")",
                (row["short_answer"], row["slug"], prior),
            )
        else:
            cur = conn.execute(
                "UPDATE problems SET short_answer = ? "
                "WHERE slug = ? AND (short_answer IS NULL OR trim(short_answer) = '')",
                (row["short_answer"], row["slug"]),
            )
        filled += cur.rowcount or 0
    _set_meta(conn, SHORT_ANSWER_SEED_KEY, "done")
    if _meta(conn, SHORT_ANSWER_SEED_V1_KEY) is None:
        _set_meta(conn, SHORT_ANSWER_SEED_V1_KEY, "done")
    if filled:
        return [f"seeded {filled} problem short answers"]
    return []
