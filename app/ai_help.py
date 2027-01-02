"""Where AI can help: load Research JSON, render problem sections and the index.

Content files live in ``data/ai_help/``. A section is shown only when the
problem slug exists and a matching JSON file is present. Pages without a
file show nothing. Early-idea uses are listed under Open for builders.
"""
from __future__ import annotations

import json
import logging
import re
from pathlib import Path

from flask import Blueprint, render_template, request, url_for

from .db import get_db
from .submissions import DOMAINS

bp = Blueprint("ai_help", __name__)

# First plasma mention on /ai-opportunities only. The fusion problem page
# already explains plasma above its AI section.
INDEX_PLASMA = "plasma (the superheated gas inside fusion machines)"
_PLASMA_RE = re.compile(r"\bplasma\b")

EVIDENCE_LABELS = {
    "In use today": "in_use",
    "Shown in studies": "studies",
    "Early idea": "early",
}
SKILLS = (
    "Machine learning",
    "Data analysis",
    "Computer vision",
    "Language models",
)
SKILL_HELP = {
    "Machine learning": "Machine learning: models that learn patterns from data.",
    "Data analysis": "Data analysis: cleaning, joining and testing data.",
    "Computer vision": "Computer vision: AI that reads images or video.",
    "Language models": "Language models: AI that reads and writes text.",
}
# Problem pages whose text already spells out "artificial intelligence (AI)"
# above the AI section, so the section intro uses the short form there.
AI_EXPANDED_EARLIER = {
    "cutting-fresh-food-waste-in-grocery-supply-chains-with-ai-forecasting",
    "cutting-road-traffic-deaths-in-low-and-middle-income-countries-with-ai-road-safety-audits",
}
# Task wording for the /ai-opportunities index where the problem-page
# wording refers to studies that are only listed on the problem page.
INDEX_COPY = {
    "dementia-lmic-languages": {
        "short_title": "Test AI dementia screening in more countries and groups.",
        "title": "Test AI screening tools for dementia in more countries and groups. Report how accurately they work compared with a diagnosis by a health professional.",
    },
}
PRIORITY_RANK = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
DOI_RE = re.compile(r"^10\.\d{4,9}/[-._;()/:A-Za-z0-9]+$")
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LIMIT_SENTENCE_RE = re.compile(r".+?(?:[.!?](?=\s|$)|$)")
UNKNOWN_LICENSE_LABEL = "License not stated, check source"
UNKNOWN_LICENSES = {
    "unknown",
    "not stated",
    "license not confirmed",
    "license not stated",
}
log = logging.getLogger(__name__)

# Whole sentences selected from Research JSON for page length (1–2 per example).
# Each string must appear unchanged in the source file.
DISPLAY_CUTS = {
    "eliminating-cervical-cancer-through-hpv-vaccination-and-screening": {
        "results": [
            [
                "This was an observational study of how accurately AVE found disease. AVE found 60.1% of women with confirmed cancer or cell changes that can become cancer.",
                "Health workers looking by eye found 36.6% and the HPV test 90.4%; AVE wrongly flagged more women than eye checks, and this was research, not routine use.",
            ],
            [
                "Among 1,832 people who tested positive for HPV, both the HPV group and the AI reading strongly predicted cell changes that can become cancer.",
                "The authors say projects should first show how this works in practice, so this is not yet routine use.",
            ],
            [
                "Within each HPV group, the AI reading gave a more detailed prediction of cell changes that can become cancer.",
                "The authors say the results support the idea that this approach could work in theory.",
            ],
        ],
        "limits": [
            "A 2026 review of seven studies in Africa south of the Sahara found the most frequent barriers to screening.",
            "These were a lack of staff trained in cervical screening, a lack of screening services in health facilities, and long distances to screening centres.",
            "High costs of seeing a health worker were also reported.",
            "WHO reported in November 2026 that three in five women aged 30–49 have never been screened.",
            "An AI tool can help read a photo, but it cannot train staff, open clinics, or pay for a woman's trip or treatment.",
        ],
        "skills": [
            ["Computer vision"],
            ["Language models"],
        ],
    },
    "demonstrating-net-energy-fusion-power-for-clean-firm-electricity": {
        "results": [
            [
                "The AI created and controlled several plasma shapes in the TCV fusion machine, including two separate plasmas held at the same time.",
                "This was a research experiment on one machine.",
            ],
            [
                "On the DIII-D fusion machine, the AI kept the estimated chance of tearing instability under a set limit, including in less favourable conditions.",
            ],
        ],
        "limits": [
            "The US Department of Energy's fusion roadmap lists remaining technical gaps across materials, plasma systems, fuel cycles and plant engineering.",
            "Its six core areas cover materials and other engineering work a power plant still needs.",
            "The roadmap names AI as one way to develop new solutions.",
            "AI cannot by itself build the materials and fuel systems a power plant needs, or prove they are suitable.",
            "The AI results found so far come from experiments on research machines.",
        ],
        "skills": [
            ["Machine learning"],
            ["Data analysis"],
        ],
    },
    "cutting-fresh-food-waste-in-grocery-supply-chains-with-ai-forecasting": {
        "results": [
            [
                "In April 2026, Afresh said its platform was live in more than 12,500 departments across 40 US states.",
                "It reported up to a 25% reduction in shrink, the grocery term for losses such as spoilage, and over 200 million pounds of food waste prevented, though these are the company's own figures.",
            ],
            [
                "ReFED says that, in retail, AI predictions of what shoppers will buy have reportedly prevented an estimated 200 million pounds of food loss across 26 countries.",
                "It notes that much evidence on AI and food waste comes from companies selling these tools, and no one independent has checked those claims.",
            ],
            [
                "Using a wide range of data with these models improved the predictions.",
                "The study reports forecast accuracy, not measured reductions in food waste.",
            ],
        ],
        "limits": [
            "ReFED says getting data ready is the most basic obstacle and that grocery data is notoriously messy.",
            "It also describes stores that put keeping shelves full first, training managers to avoid empty shelves.",
            "It says measures of managers' work often reward keeping products in stock more visibly than reducing waste.",
            "ReFED says AI recommendations are frequently overridden by store managers, regardless of their technical accuracy.",
            "Better forecasts cannot fix incentives that reward full shelves, or data that stores have not cleaned up.",
        ],
        "skills": [
            ["Data analysis"],
            ["Data analysis"],
        ],
    },
    "cutting-road-traffic-deaths-in-low-and-middle-income-countries-with-ai-road-safety-audits": {
        "results": [
            [
                "This check helped guide the choice of Vinh Long and An Giang as focus provinces, where local authorities drew up improvement plans for 18 schools.",
                "The December 2026 report does not say the improvements were built or that deaths fell.",
            ],
        ],
        "limits": [
            "A 2018 practical guide says low- and middle-income countries seldom carry out organized checks of road safety or accept such checks.",
            "Most of these checks are required by international organizations that provide funding.",
            "The checks cover only about 5% of roads.",
            "Even then, road authorities do not always follow the advice.",
            "These checks are usually not done on the roughly 95% of roads that countries fund themselves.",
            "AI can help find dangerous roads, but it cannot fund or carry out the fixes.",
        ],
        "skills": [
            ["Computer vision"],
            ["Computer vision"],
            ["Data analysis"],
        ],
    },
    "screening-for-dementia-early-and-cheaply": {
        "results": [
            [
                "From July 2022 to July 2024, a randomized clinical trial of 5,325 patients assigned clinics by chance to different approaches.",
                "Within 12 months, new dementia diagnoses were 15.4% with questions plus AI and 12.4% with usual care; AI alone had 10.3%, not higher than usual care.",
            ],
            [
                "Among 11,186 participants, 97.5% completed the test in 5.9 minutes on average, and a validation study checked how well it worked with 328 participants.",
                "It separated people with dementia well, but was less accurate for mild memory or thinking problems that can come before dementia.",
            ],
            [
                "A retrospective study of past data from three hospitals tested the model.",
                "It scored 0.927, 0.805 and 0.920 at telling healthy people from people with dementia at the first, second and third hospitals, but was much less accurate at telling dementia types apart.",
            ],
        ],
        "limits": [
            "Alzheimer's Disease International said in 2021 that current ways of diagnosing dementia are notoriously complex.",
            "They involve expensive brain scans of the kinds called PET or MRI, or tests of fluid taken from the spine.",
            "It said the resources for these methods, and the specialists trained to provide them, are in limited supply around the world.",
            "A screening tool can flag people who may need assessment, but confirming a diagnosis and providing care still depend on those scarce services.",
            "In 2020, the US Preventive Services Task Force looked at checking older adults for memory or thinking problems.",
            "It said the evidence was not enough to weigh the benefits and harms of these checks.",
        ],
        "skills": [
            ["Machine learning"],
            ["Data analysis"],
        ],
    },
}

TASK_IDS = {
    "eliminating-cervical-cancer-through-hpv-vaccination-and-screening": [
        "cervical-clinic-phones",
        "cervical-follow-up",
    ],
    "demonstrating-net-energy-fusion-power-for-clean-firm-electricity": [
        "fusion-disruption-models",
        "fusion-shared-state",
    ],
    "cutting-fresh-food-waste-in-grocery-supply-chains-with-ai-forecasting": [
        "grocery-waste-evaluation",
        "grocery-store-inventory",
    ],
    "cutting-road-traffic-deaths-in-low-and-middle-income-countries-with-ai-road-safety-audits": [
        "road-data-capture",
        "road-image-labels",
        "road-ranked-fixes",
    ],
    "screening-for-dementia-early-and-cheaply": [
        "dementia-lmic-languages",
        "dementia-care-outcomes",
    ],
    "treating-obesity-and-widening-access-to-glp-1-medicines": [
        "obesity-glp1-response-models",
        "obesity-glp1-medicaid-tracking",
        "obesity-glp1-adherence-support",
    ],
    "making-personalized-mrna-cancer-vaccines-available-to-more-patients-worldwide": [
        "cancer-vaccines-neoantigen-tools",
        "cancer-vaccines-hla-southeast-asia",
        "cancer-vaccines-trial-list",
    ],
}


def ai_help_dir() -> Path:
    from .config import BASE_DIR

    return BASE_DIR / "data" / "ai_help"


def source_href(doi_or_url: str) -> str:
    value = (doi_or_url or "").strip()
    if value.startswith("https://") or value.startswith("http://"):
        return value
    if DOI_RE.match(value):
        return "https://doi.org/" + value
    return ""


def source_label(source: dict) -> str:
    authors = (source.get("authors") or "").strip()
    venue = (source.get("venue") or "").strip()
    year = source.get("year")
    parts = [part for part in (authors, venue, str(year) if year else "") if part]
    return ", ".join(parts)


def _short_titles() -> dict:
    path = ai_help_dir() / "short_titles.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _load_raw(slug: str) -> dict | None:
    if not SLUG_RE.match(slug or ""):
        return None
    path = ai_help_dir() / f"{slug}.json"
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict) or data.get("slug") != slug:
        return None
    return data


def _sources_by_id(raw: dict) -> dict:
    out = {}
    for source in raw.get("sources") or []:
        if isinstance(source, dict) and source.get("id"):
            out[source["id"]] = source
    return out


def _resolved_sources(raw: dict, source_ids) -> list[dict]:
    by_id = _sources_by_id(raw)
    resolved = []
    for source_id in source_ids or []:
        source = by_id.get(source_id)
        if not source:
            continue
        href = source_href(source.get("doi_or_url") or "")
        resolved.append({
            "id": source_id,
            "label": source_label(source),
            "title": (source.get("title") or "").strip(),
            "url": href,
            "doi_or_url": source.get("doi_or_url") or "",
        })
    return resolved


def dataset_access_note(dataset: dict) -> str:
    """Read the stored access note. Prefer a non-empty access_note if both spellings exist."""
    note = dataset.get("access_note")
    if isinstance(note, str) and note.strip():
        return note.strip()
    notes = dataset.get("access_notes")
    if isinstance(notes, str) and notes.strip():
        return notes.strip()
    return ""


def dataset_license_label(dataset: dict) -> str:
    raw = dataset.get("license")
    text = raw.strip() if isinstance(raw, str) else ""
    if not text or text.lower() in UNKNOWN_LICENSES:
        return UNKNOWN_LICENSE_LABEL
    return text


def _builder_datasets(raw: dict) -> list[dict]:
    datasets = []
    for dataset in (raw.get("open_for_builders") or {}).get("datasets") or []:
        if not isinstance(dataset, dict):
            continue
        datasets.append({
            "name": dataset.get("name") or "",
            "url": dataset.get("url") or "",
            "license": dataset_license_label(dataset),
            "access_note": dataset_access_note(dataset),
        })
    return datasets


def summary_sources_for_section(raw: dict) -> list[dict]:
    """Resolve already_working_summary_source_ids against the section sources.

    Skip duplicates and unresolved IDs before numbering. Missing source IDs
    are logged so editors can fix them. An absent field yields no sources.
    """
    source_ids = raw.get("already_working_summary_source_ids")
    if not isinstance(source_ids, list) or not source_ids:
        return []
    by_id = _sources_by_id(raw)
    resolved = []
    seen = set()
    for source_id in source_ids:
        if not source_id or source_id in seen:
            continue
        seen.add(source_id)
        if source_id not in by_id:
            log.warning(
                "Unresolved already_working_summary source id %s on %s",
                source_id,
                raw.get("slug") or "",
            )
            continue
        item = _resolved_sources(raw, [source_id])[0]
        item["number"] = len(resolved) + 1
        resolved.append(item)
    return resolved


def _use_item(raw: dict, item: dict, result_sentences: list[str], item_id: str) -> dict:
    sources = _resolved_sources(raw, item.get("source_ids"))
    year = None
    if sources:
        src = _sources_by_id(raw).get(item.get("source_ids", [None])[0]) or {}
        year = src.get("year")
    label = item.get("evidence_label") or ""
    return {
        "id": item_id,
        "who": item.get("who") or "",
        "title": item.get("what") or "",
        "year": year,
        "result": " ".join(result_sentences),
        "result_sentences": result_sentences,
        "evidence_label": label,
        "evidence_key": EVIDENCE_LABELS.get(label, ""),
        "sources": sources,
    }


def _split_limit_sentences(text: str) -> list[str]:
    return [part.strip() for part in LIMIT_SENTENCE_RE.findall((text or "").strip()) if part.strip()]


def limits_for_section(raw: dict, slug: str) -> list[str]:
    """Read Where AI won't help lines from the section JSON.

    Prefer an explicit ``limits`` list when present. Otherwise split
    ``where_ai_wont_help.text`` into sentences so the existing bullet markup
    stays the same. Fall back to DISPLAY_CUTS only when the JSON has no text.
    """
    wont = raw.get("where_ai_wont_help")
    if isinstance(wont, dict):
        lines = wont.get("limits")
        if isinstance(lines, list):
            cleaned = [str(item).strip() for item in lines if str(item).strip()]
            if cleaned:
                return cleaned
        text = (wont.get("text") or "").strip()
        if text:
            return _split_limit_sentences(text)
    cuts = DISPLAY_CUTS.get(slug) or {}
    return list(cuts.get("limits") or [])


def load_section(slug: str) -> dict | None:
    raw = _load_raw(slug)
    if raw is None:
        return None
    cuts = DISPLAY_CUTS.get(slug) or {}
    already = []
    early = []
    result_cuts = cuts.get("results") or []
    for index, item in enumerate(raw.get("already_working") or []):
        sentences = result_cuts[index] if index < len(result_cuts) else [item.get("result") or ""]
        prepared = _use_item(raw, item, sentences, f"{slug}-use-{index + 1}")
        if item.get("evidence_label") == "Early idea":
            early.append(prepared)
        else:
            already.append(prepared)
    titles = _short_titles().get(slug) or {}
    use_titles = titles.get("uses") or []
    for index, item in enumerate(already):
        item["short_title"] = use_titles[index] if index < len(use_titles) else item["title"]
    for item in early:
        item["short_title"] = item.get("short_title") or item["title"]
    datasets = _builder_datasets(raw)
    tasks = []
    task_texts = (raw.get("open_for_builders") or {}).get("tasks") or []
    task_ids = TASK_IDS.get(slug) or []
    skill_cuts = cuts.get("skills") or []
    task_titles = titles.get("tasks") or []
    for index, text in enumerate(task_texts):
        task_id = task_ids[index] if index < len(task_ids) else f"{slug}-task-{index + 1}"
        skills = skill_cuts[index] if index < len(skill_cuts) else []
        short_title = task_titles[index] if index < len(task_titles) else text
        tasks.append({
            "id": task_id,
            "title": text,
            "short_title": short_title,
            "prefill_title": f"Task: {short_title}",
            "description": text,
            "datasets": datasets,
            "skills": skills,
            "skill_help": [SKILL_HELP[name] for name in skills if name in SKILL_HELP],
            "status": "open",
        })
    limits = limits_for_section(raw, slug)
    limit_sources = _resolved_sources(
        raw, (raw.get("where_ai_wont_help") or {}).get("source_ids")
    )
    summary = (raw.get("already_working_summary") or "").strip()
    summary_sources = summary_sources_for_section(raw) if summary and not already else []
    if not already and not tasks and not early and not limits and not summary:
        return None
    return {
        "problem_slug": slug,
        "ai_expanded_earlier": slug in AI_EXPANDED_EARLIER,
        "problem_title": raw.get("problem_title") or "",
        "last_reviewed": raw.get("last_reviewed") or "",
        "already_working": already,
        "already_working_summary": summary,
        "summary_sources": summary_sources,
        "early_ideas": early,
        "builder_tasks": tasks,
        "limits": limits,
        "limit_sources": limit_sources,
        "datasets": datasets,
        "raw": raw,
    }


def section_for_problem(problem) -> dict | None:
    try:
        slug = problem["slug"]
    except (KeyError, IndexError, TypeError):
        slug = None
    if not slug:
        return None
    return load_section(slug)


def _problem_rows(db) -> dict:
    rows = db.execute(
        "SELECT id, slug, title, domain, priority FROM problems WHERE slug IS NOT NULL"
    ).fetchall()
    return {row["slug"]: dict(row) for row in rows}


def list_index_tasks(db, domain: str = "", skill: str = "", dataset: str = "") -> list[dict]:
    problems = _problem_rows(db)
    tasks = []
    for slug, problem in problems.items():
        section = load_section(slug)
        if not section:
            continue
        for order, task in enumerate(section["builder_tasks"]):
            tasks.append({
                **task,
                **INDEX_COPY.get(task["id"], {}),
                "order": order,
                "problem_slug": slug,
                "problem_title": problem["title"],
                "problem_id": problem["id"],
                "domain": problem["domain"],
                "priority": problem["priority"],
                "problem_url": url_for("main.problem_detail", problem_ref=slug, _anchor="ai-builders"),
                "task_url": url_for(
                    "main.problem_detail",
                    problem_ref=slug,
                    ai_task=task["id"],
                    _anchor=f"ai-task-{task['id']}",
                ),
            })
    if domain:
        tasks = [task for task in tasks if task["domain"] == domain]
    if skill:
        tasks = [task for task in tasks if skill in task["skills"]]
    if dataset == "linked":
        tasks = [task for task in tasks if task["datasets"]]
    domain_rank = {name: index for index, name in enumerate(DOMAINS)}
    tasks.sort(key=lambda task: (
        domain_rank.get(task["domain"], 99),
        PRIORITY_RANK.get(task["priority"], 9),
        task["problem_title"].lower(),
        task["order"],
    ))
    return tasks


def explain_index_plasma(tasks: list[dict]) -> list[dict]:
    """Gloss the first plasma mention in the visible index task list."""
    explained = False
    shown = []
    for task in tasks:
        item = dict(task)
        if not explained:
            for key in ("short_title", "title", "problem_title"):
                value = item.get(key) or ""
                match = _PLASMA_RE.search(value)
                if match:
                    item[key] = value[: match.start()] + INDEX_PLASMA + value[match.end() :]
                    explained = True
                    break
            if not explained:
                datasets = []
                for dataset in item.get("datasets") or []:
                    dataset = dict(dataset)
                    name = dataset.get("name") or ""
                    match = _PLASMA_RE.search(name)
                    if match and not explained:
                        dataset["name"] = name[: match.start()] + INDEX_PLASMA + name[match.end() :]
                        explained = True
                    datasets.append(dataset)
                item["datasets"] = datasets
        shown.append(item)
    return shown


def find_task(section: dict | None, task_id: str) -> dict | None:
    if not section or not task_id:
        return None
    for task in section.get("builder_tasks") or []:
        if task["id"] == task_id:
            return task
    return None


def _filter_url(**kwargs) -> str:
    clean = {key: value for key, value in kwargs.items() if value}
    return url_for("ai_help.ai_opportunities", **clean)


@bp.get("/ai-opportunities")
def ai_opportunities():
    domain = (request.args.get("domain") or "").strip()
    skill = (request.args.get("skill") or "").strip()
    dataset = (request.args.get("dataset") or "").strip()
    if domain and domain not in DOMAINS:
        domain = ""
    if skill and skill not in SKILLS:
        skill = ""
    if dataset not in ("", "linked"):
        dataset = ""
    db = get_db()
    tasks = explain_index_plasma(list_index_tasks(db, domain=domain, skill=skill, dataset=dataset))
    all_tasks = list_index_tasks(db)
    domains_with_tasks = []
    seen = set()
    for task in all_tasks:
        if task["domain"] not in seen:
            seen.add(task["domain"])
            domains_with_tasks.append(task["domain"])
    filtered = bool(domain or skill or dataset)
    return render_template(
        "ai_opportunities.html",
        tasks=tasks,
        total=len(tasks),
        domain=domain,
        skill=skill,
        dataset=dataset,
        domains=domains_with_tasks,
        skills=SKILLS,
        skill_help=SKILL_HELP,
        filtered=filtered,
        domains_with_tasks=domains_with_tasks,
        filter_url=_filter_url,
    )
