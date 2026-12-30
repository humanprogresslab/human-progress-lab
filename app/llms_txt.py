"""Generate ``/llms.txt`` from the live catalog.

The summary uses the site's existing About and homepage copy. Problem lines
use each page's title, absolute URL, and first sentence of the stored
description. Ordering matches the public catalog, with the current featured
problem first.
"""
from __future__ import annotations

from .atlas import CATALOG_SELECT, PRIORITY_ORDER, select_featured_problem
from .seo import SITE_NAME, absolute_url, first_sentence, problem_canonical_url, public_base_url

MEDIA_FIRST = (
    "CASE WHEN EXISTS (SELECT 1 FROM problem_media pm_sort WHERE pm_sort.problem_id = p.id) "
    "THEN 0 ELSE 1 END"
)

ABOUT_SUMMARY = (
    "Human Progress Lab is a public catalog of real human problems, from affordable "
    "housing and clean water to disease prevention and energy. For each problem, the "
    "catalog records why it matters, what already exists, what is blocking progress, "
    "and who is working on it."
)
HOME_DECK = (
    "Aiming AI, science, and builders at real human problems — tracking bottlenecks, "
    "breakthroughs, and where help is needed."
)
HOME_INTRO_TAIL = (
    "Each problem page shows why it matters, what is blocking progress, who is already "
    "working on it, and the open questions that still need sourced answers."
)

MAIN_SECTIONS = (
    ("Problem catalog", "/"),
    ("Open questions", "/open-questions"),
    ("About", "/about"),
    ("Privacy", "/privacy"),
    ("Suggest a problem", "/suggest"),
    ("Partner with the lab", "/partner"),
)


def _home_intro(problem_count: int) -> str:
    noun = "problem" if problem_count == 1 else "problems"
    return (
        f"This is a free, public catalog of {problem_count} real human {noun}. "
        + HOME_INTRO_TAIL
    )


def _one_line(description: str | None) -> str:
    return first_sentence(description) or ""


def _catalog_rows(db):
    return db.execute(
        CATALOG_SELECT
        + f"""
        GROUP BY p.id
        ORDER BY {PRIORITY_ORDER}, {MEDIA_FIRST}, p.updated_at DESC, p.id DESC
        """
    ).fetchall()


def render_llms_txt(db) -> str:
    base = public_base_url()
    problem_count = db.execute("SELECT COUNT(*) FROM problems").fetchone()[0]
    featured = select_featured_problem(db)
    featured_id = featured["id"] if featured else None

    lines = [
        f"# {SITE_NAME}",
        "",
        f"> {ABOUT_SUMMARY}",
        "",
        HOME_DECK,
        "",
        _home_intro(problem_count),
        "",
        "## Main sections",
        "",
    ]
    for name, path in MAIN_SECTIONS:
        lines.append(f"- [{name}]({absolute_url(path)})")
    lines.extend(["", "## Problems", ""])

    rows = list(_catalog_rows(db))
    ordered = []
    if featured_id is not None:
        featured_row = next((row for row in rows if row["id"] == featured_id), None)
        if featured_row is not None:
            ordered.append(featured_row)
        elif featured is not None:
            ordered.append(featured)
    for row in rows:
        if featured_id is not None and row["id"] == featured_id:
            continue
        ordered.append(row)

    for row in ordered:
        title = (row["title"] or "").strip() or "Untitled problem"
        url = problem_canonical_url(row)
        summary = _one_line(row["description"] if "description" in row.keys() else "")
        if summary:
            lines.append(f"- [{title}]({url}): {summary}")
        else:
            lines.append(f"- [{title}]({url})")
    if not ordered:
        lines.append(f"- [{SITE_NAME}]({base + '/' if base else '/'})")
    lines.append("")
    return "\n".join(lines)
