"""Load and validate HPL Research JSON: one file per study, plus the hub."""
from __future__ import annotations

import json
import re
from copy import deepcopy
from pathlib import Path

from flask import current_app, has_app_context

from .config import BASE_DIR

RESEARCH_REPO = "https://github.com/humanprogresslab/Research"
STUDY_STATES = (
    "published",
    "pending",
    "check_failed",
    "not_supported",
    "descriptive",
    "correction",
)
PROGRESS_STEPS = ("Plan published", "Analysis", "Independent check", "Published")
CLAIM_STATUSES = (
    "Computed",
    "Checked against source",
    "Rerun by someone outside",
)
CHECK_STATUSES = ("Passed", "Failed", "Pending")
PLACEHOLDER_RE = re.compile(
    r"\[N\]|\[X\]|placeholder|0000000|sha256:0000",
    re.IGNORECASE,
)
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LICENSE_URLS = {
    "CC BY 4.0": "https://creativecommons.org/licenses/by/4.0/",
    "CC BY-SA 3.0": "https://creativecommons.org/licenses/by-sa/3.0/",
    "CC0": "https://creativecommons.org/publicdomain/zero/1.0/",
    "CC0 1.0": "https://creativecommons.org/publicdomain/zero/1.0/",
}


class ResearchDataError(ValueError):
    """Raised when a research JSON file is missing required fields or invalid."""


def research_dir() -> Path:
    if has_app_context():
        configured = current_app.config.get("RESEARCH_DIR")
        if configured:
            return Path(configured)
    return BASE_DIR / "app" / "data" / "research"


def _read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ResearchDataError(f"Missing research file: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ResearchDataError(f"Invalid JSON in {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ResearchDataError(f"{path} must contain a JSON object")
    return data


def _walk_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _walk_strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _walk_strings(item)


def find_placeholders(data) -> list[str]:
    found = []
    for text in _walk_strings(data):
        if PLACEHOLDER_RE.search(text):
            found.append(text)
    return found


def _require(data: dict, key: str, kind, path: str):
    if key not in data:
        raise ResearchDataError(f"{path}: missing {key}")
    value = data[key]
    if not isinstance(value, kind):
        raise ResearchDataError(f"{path}: {key} must be {kind}")
    return value


def _fmt_int(value) -> str:
    return f"{int(value):,}"


def _pct(part, whole) -> str:
    if not whole:
        return "0%"
    value = part / whole * 100
    if abs(value - round(value)) < 0.05:
        return f"{int(round(value))}%"
    return f"{value:.1f}%"


def _width(part, whole) -> str:
    if not whole:
        return "0%"
    return f"{part / whole * 100:.2f}%"


def _range_text(stage: dict) -> str:
    rng = stage.get("range")
    if not rng:
        return ""
    return f"({_fmt_int(rng['low'])}–{_fmt_int(rng['high'])})"


def enrich_funnel_view(view: dict) -> dict:
    """Add display fields for one funnel view. Untraceable stay out of the base."""
    out = deepcopy(view)
    stages = out.get("stages") or []
    if len(stages) < 4:
        raise ResearchDataError("funnel view needs four stages")
    proposed = stages[0]
    untraceable = out.get("untraceable") or {}
    untraced_count = int(untraceable.get("count") or 0)
    if untraceable.get("excluded_from_base") is not True:
        raise ResearchDataError("untraceable candidates must be excluded from the base")
    traceable = int(proposed.get("base") or (int(proposed["count"]) - untraced_count))
    proposed_count = int(proposed["count"])
    if traceable + untraced_count != proposed_count:
        raise ResearchDataError("traceable + untraceable must equal proposed count")
    out["traceable"] = traceable
    out["proposed"] = proposed_count
    out["untraceable_count"] = untraced_count
    out["papers"] = int(out.get("papers") or 0)
    traced_w = proposed_count and (traceable / proposed_count * 100) or 0
    untraced_w = proposed_count and (untraced_count / proposed_count * 100) or 0
    out["traced_width"] = f"{traced_w:.2f}%"
    out["untraced_width"] = f"calc({untraced_w:.2f}% - 4px)"
    out["excluded_width"] = f"{untraced_w:.2f}%"
    prev = traceable
    display_stages = []
    for index, stage in enumerate(stages):
        item = deepcopy(stage)
        count = int(stage["count"])
        item["count_label"] = _fmt_int(count)
        item["range_label"] = _range_text(stage)
        if index == 0:
            item["bar_width"] = out["traced_width"]
            item["detail"] = f"{_fmt_int(traceable)} traceable candidates = base for stage 2"
            item["detail_short"] = f"{_fmt_int(traceable)} traceable = base"
            item["pct_label"] = ""
        else:
            width = count / proposed_count * 100 if proposed_count else 0
            if stage.get("id") == "approved" and count > 0:
                width = max(width, 0.50)
            item["bar_width"] = f"{width:.2f}%"
            if index == 1:
                base = int(stage.get("base") or traceable)
                item["pct_label"] = f"{_pct(count, base)} of traceable candidates"
            else:
                item["pct_label"] = f"{_pct(count, prev)} of previous stage"
            item["detail"] = item["pct_label"]
            item["detail_short"] = item["pct_label"]
            prev = count
        display_stages.append(item)
    out["stages"] = display_stages
    out["note"] = (
        f"Every bar is measured against the {_fmt_int(traceable)} traceable candidates. "
        "Percentages on the right compare each stage with the one before."
    )
    out["caption"] = (
        f"Example data from a random sample of {_fmt_int(out['papers'] or 500)} open-access papers, 2019–2022. "
        f"{_fmt_int(proposed_count)} proposed candidates: {_fmt_int(traceable)} traceable and "
        f"{_fmt_int(untraced_count)} that can’t be traced. Bars for traceable candidates are measured "
        f"against the traceable segment of the first stage. Parentheses show ranges. The "
        f"{_fmt_int(untraced_count)} untraceable candidates are excluded from the percentage base; "
        "whether they advanced is unknown. Stage 2 is a percentage of traceable candidates; "
        "stages 3 and 4 are percentages of the previous stage."
    )
    return out


def validate_file_entry(item: dict, path: str) -> None:
    for key in ("name", "description", "license", "source"):
        if not item.get(key):
            raise ResearchDataError(f"{path}: file missing {key}")
    license_name = item["license"]
    if "ChEMBL" in str(item.get("source")) or "chembl" in str(item.get("name")).lower():
        if license_name != "CC BY-SA 3.0":
            raise ResearchDataError(f"{path}: ChEMBL-derived files must be CC BY-SA 3.0")
    if str(item.get("source")) == "OpenAlex" and license_name not in ("CC0", "CC0 1.0", "CC BY 4.0"):
        raise ResearchDataError(f"{path}: OpenAlex files need an open license")


def validate_funnel(funnel: dict, path: str) -> None:
    if not isinstance(funnel, dict):
        raise ResearchDataError(f"{path}: funnel must be an object")
    views = funnel.get("views")
    if not isinstance(views, dict) or "all" not in views or "cancer" not in views:
        raise ResearchDataError(f"{path}: funnel.views must include all and cancer")
    for name, view in views.items():
        stages = view.get("stages")
        if not isinstance(stages, list) or len(stages) != 4:
            raise ResearchDataError(f"{path}: funnel view {name} needs four stages")
        for stage in stages:
            if "count" not in stage:
                raise ResearchDataError(f"{path}: stage missing count")
            if stage.get("id") != "proposed":
                rng = stage.get("range")
                if not isinstance(rng, dict) or "low" not in rng or "high" not in rng:
                    raise ResearchDataError(f"{path}: later stages need range.low/high")
                if "base" not in stage:
                    raise ResearchDataError(f"{path}: stage missing base")
        untraceable = view.get("untraceable")
        if not isinstance(untraceable, dict) or "count" not in untraceable:
            raise ResearchDataError(f"{path}: untraceable count required")
        if untraceable.get("excluded_from_base") is not True:
            raise ResearchDataError(f"{path}: untraceable must be excluded from the base")
        enrich_funnel_view(view)


def validate_study(data: dict, path: str = "study") -> dict:
    slug = _require(data, "slug", str, path)
    if not SLUG_RE.match(slug):
        raise ResearchDataError(f"{path}: invalid slug")
    if "example" not in data or not isinstance(data["example"], bool):
        raise ResearchDataError(f"{path}: example must be a boolean")
    state = _require(data, "state", str, path)
    if state not in STUDY_STATES:
        raise ResearchDataError(f"{path}: unknown state {state}")
    _require(data, "title", str, path)
    theme = data.get("theme")
    related = data.get("related_problem_url")
    if not related:
        if not isinstance(theme, dict) or not theme.get("slug") or not theme.get("label"):
            raise ResearchDataError(f"{path}: theme required when there is no related problem")
        if not SLUG_RE.match(theme["slug"]):
            raise ResearchDataError(f"{path}: invalid theme slug")
    progress = data.get("progress")
    if progress not in PROGRESS_STEPS:
        raise ResearchDataError(f"{path}: progress must be one of {PROGRESS_STEPS}")
    files = data.get("files") or []
    if not isinstance(files, list) or not files:
        raise ResearchDataError(f"{path}: files list required")
    for item in files:
        validate_file_entry(item, path)
    claims = data.get("claims") or []
    if state != "pending":
        if not claims:
            raise ResearchDataError(f"{path}: claims required unless pending")
        for claim in claims:
            if claim.get("status") not in CLAIM_STATUSES:
                raise ResearchDataError(f"{path}: invalid claim status")
            if not claim.get("id"):
                raise ResearchDataError(f"{path}: claim missing id")
    checks = data.get("checks") or []
    if len(checks) != 3:
        raise ResearchDataError(f"{path}: exactly three checks required")
    for check in checks:
        if check.get("status") not in CHECK_STATUSES:
            raise ResearchDataError(f"{path}: invalid check status")
    if data.get("funnel"):
        validate_funnel(data["funnel"], path)
    if data["example"] is False:
        leftovers = find_placeholders(data)
        if leftovers:
            raise ResearchDataError(
                f"{path}: example is false but placeholder tokens remain: {leftovers[0][:80]}"
            )
    return data


def validate_hub(data: dict, path: str = "hub") -> dict:
    if "example" not in data or not isinstance(data["example"], bool):
        raise ResearchDataError(f"{path}: example must be a boolean")
    _require(data, "intro", str, path)
    if not isinstance(data.get("in_progress"), list):
        raise ResearchDataError(f"{path}: in_progress must be a list")
    if not isinstance(data.get("published"), list):
        raise ResearchDataError(f"{path}: published must be a list")
    for study in data["in_progress"]:
        if study.get("progress") not in PROGRESS_STEPS:
            raise ResearchDataError(f"{path}: in-progress study needs a progress step")
        if not study.get("plan_published"):
            raise ResearchDataError(f"{path}: in-progress study needs plan_published")
    if data["example"] is False:
        leftovers = find_placeholders(data)
        if leftovers:
            raise ResearchDataError(
                f"{path}: example is false but placeholder tokens remain: {leftovers[0][:80]}"
            )
    return data


def load_hub() -> dict:
    path = research_dir() / "hub.json"
    data = validate_hub(_read_json(path), str(path))
    return data


def study_path(slug: str) -> Path:
    return research_dir() / f"{slug}.json"


def load_study(slug: str) -> dict | None:
    if not SLUG_RE.match(slug or ""):
        return None
    path = study_path(slug)
    if not path.is_file():
        return None
    data = validate_study(_read_json(path), str(path))
    return prepare_study(data)


def list_study_slugs() -> list[str]:
    folder = research_dir()
    if not folder.is_dir():
        return []
    slugs = []
    for path in sorted(folder.glob("*.json")):
        if path.name == "hub.json":
            continue
        slugs.append(path.stem)
    return slugs


def prepare_study(data: dict) -> dict:
    study = deepcopy(data)
    study["repo_url"] = RESEARCH_REPO
    study["progress_steps"] = progress_steps(study.get("progress"))
    study["repo_public"] = bool(study.get("repo_public")) and study.get("state") != "pending"
    if study.get("funnel"):
        views = {}
        for name, view in study["funnel"]["views"].items():
            views[name] = enrich_funnel_view(view)
        study["funnel"]["views"] = views
        study["funnel_all"] = views["all"]
        study["funnel_cancer"] = views["cancer"]
    files = []
    for item in study.get("files") or []:
        entry = dict(item)
        entry["license_url"] = item.get("license_url") or LICENSE_URLS.get(item.get("license"), "")
        files.append(entry)
    study["files"] = files
    return study


def progress_steps(current: str) -> list[dict]:
    steps = []
    seen_current = False
    for label in PROGRESS_STEPS:
        if label == current:
            status = "current"
            seen_current = True
        elif not seen_current:
            status = "done"
        else:
            status = ""
        steps.append({"label": label, "status": status})
    return steps


def hub_themes(hub: dict) -> list[dict]:
    themes = []
    seen = set()
    for item in hub.get("published") or []:
        theme = item.get("theme") or {}
        slug = theme.get("slug")
        if slug and slug not in seen:
            seen.add(slug)
            themes.append({"slug": slug, "label": theme.get("label") or slug})
    return themes


def filter_published(hub: dict, theme_slug: str | None) -> tuple[list, str]:
    published = list(hub.get("published") or [])
    known = {item.get("theme", {}).get("slug") for item in published}
    selected = (theme_slug or "").strip()
    if not selected or selected not in known:
        return published, "all"
    return [item for item in published if item.get("theme", {}).get("slug") == selected], selected


def research_live_enabled(app=None) -> bool:
    from flask import current_app as flask_app

    cfg = (app or flask_app).config
    return bool(cfg.get("RESEARCH_LIVE"))
