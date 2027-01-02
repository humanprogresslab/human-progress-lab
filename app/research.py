"""Public research hub and findings pages, gated by HPL_RESEARCH_LIVE."""
from __future__ import annotations

from flask import Blueprint, abort, render_template, request

from .research_data import (
    RESEARCH_REPO,
    filter_published,
    hub_themes,
    load_hub,
    load_study,
    research_live_enabled,
)

bp = Blueprint("research", __name__)


def _require_live():
    if not research_live_enabled():
        abort(404)


@bp.get("/research")
def hub():
    _require_live()
    data = load_hub()
    theme = request.args.get("theme")
    published, selected = filter_published(data, theme)
    return render_template(
        "research_hub.html",
        hub=data,
        published=published,
        selected_theme=selected,
        themes=hub_themes(data),
        repo_url=RESEARCH_REPO,
        example=bool(data.get("example")),
        hide_progress_brief=True,
    )


@bp.get("/research/<slug>")
def study(slug):
    _require_live()
    data = load_study(slug)
    if data is None:
        abort(404)
    return render_template(
        "research_study.html",
        study=data,
        example=bool(data.get("example")),
        repo_url=RESEARCH_REPO,
        hide_progress_brief=True,
    )
