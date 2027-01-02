"""Load and validate HPL Research JSON: one file per study, plus the hub."""
from __future__ import annotations

import json
import re
from copy import deepcopy
from pathlib import Path

from flask import current_app, has_app_context

from .config import BASE_DIR
from .research_charts import prepare_chart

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


def validate_chart(chart: dict, path: str) -> None:
    if not isinstance(chart, dict):
        raise ResearchDataError(f"{path}: chart must be an object")
    if not isinstance(chart.get("type"), str) or not chart.get("type"):
        raise ResearchDataError(f"{path}: chart.type is required")
    views = chart.get("views")
    if views is not None:
        if not isinstance(views, list) or not views:
            raise ResearchDataError(f"{path}: chart.views must be a non-empty list")
        for view in views:
            if not isinstance(view, dict) or not view.get("id") or not view.get("label"):
                raise ResearchDataError(f"{path}: each chart view needs id and label")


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
    if progress not in (None, "") and progress not in PROGRESS_STEPS:
        raise ResearchDataError(f"{path}: progress must be one of {PROGRESS_STEPS} or empty before the plan is published")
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
    if data.get("lead_chart"):
        validate_chart(data["lead_chart"], path)
    for finding in data.get("findings") or []:
        if finding.get("chart"):
            validate_chart(finding["chart"], path)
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
        progress = study.get("progress")
        if progress not in (None, "") and progress not in PROGRESS_STEPS:
            raise ResearchDataError(f"{path}: in-progress study progress must be a known step or empty")
        if progress in PROGRESS_STEPS and not study.get("plan_published") and progress != "Plan published":
            raise ResearchDataError(f"{path}: in-progress study needs plan_published once the plan step is reached")
        if progress == "Plan published" and not study.get("plan_published"):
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
        if path.name in ("hub.json", "world-map-paths.json"):
            continue
        slugs.append(path.stem)
    return slugs


def prepare_study(data: dict) -> dict:
    study = deepcopy(data)
    study["repo_url"] = RESEARCH_REPO
    study["progress_steps"] = progress_steps(study.get("progress"))
    study["repo_public"] = bool(study.get("repo_public")) and study.get("state") != "pending"
    if study.get("lead_chart"):
        study["lead_chart"] = _with_license(prepare_chart(study["lead_chart"]))
    findings = []
    for finding in study.get("findings") or []:
        item = dict(finding)
        if item.get("chart"):
            item["chart"] = _with_license(prepare_chart(item["chart"]))
        findings.append(item)
    study["findings"] = findings
    files = []
    for item in study.get("files") or []:
        entry = dict(item)
        entry["license_url"] = item.get("license_url") or LICENSE_URLS.get(item.get("license"), "")
        files.append(entry)
    study["files"] = files
    return study


def _with_license(chart: dict | None) -> dict | None:
    if not chart:
        return chart
    if chart.get("csv_license") and not chart.get("csv_license_url"):
        chart["csv_license_url"] = LICENSE_URLS.get(chart["csv_license"], "")
    return chart


def progress_steps(current: str | None) -> list[dict]:
    steps = []
    seen_current = False
    reached = current in PROGRESS_STEPS
    for label in PROGRESS_STEPS:
        if reached and label == current:
            status = "current"
            seen_current = True
        elif reached and not seen_current:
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
