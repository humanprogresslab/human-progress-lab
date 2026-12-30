"""One-time seed of curator-editable problem short answers.

The reviewable source of truth is ``data/short-answers.csv``. The seed fills
only empty ``problems.short_answer`` values and then records a schema_meta
marker so later curator edits are never overwritten.
"""
from __future__ import annotations

import csv
from pathlib import Path

SHORT_ANSWER_SEED_KEY = "seed_short_answers_v1"
CSV_PATH = Path(__file__).resolve().parent.parent / "data" / "short-answers.csv"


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

    filled = 0
    for row in load_short_answer_rows():
        if not row["short_answer"]:
            continue
        cur = conn.execute(
            "UPDATE problems SET short_answer = ? "
            "WHERE slug = ? AND (short_answer IS NULL OR trim(short_answer) = '')",
            (row["short_answer"], row["slug"]),
        )
        filled += cur.rowcount or 0
    _set_meta(conn, SHORT_ANSWER_SEED_KEY, "done")
    if filled:
        return [f"seeded {filled} problem short answers"]
    return []
