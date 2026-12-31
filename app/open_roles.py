"""Open roles pilot: curated boards, server-side fetch, display, signup, tracking."""
from __future__ import annotations

import gzip
import hmac
import json
import re
import threading
import time
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

import click
from flask import (
    Blueprint, abort, current_app, flash, g, jsonify, redirect, render_template, request, url_for,
)
from flask.cli import with_appcontext

from .auth import EMAIL_RE, normalize_email
from .db import IntegrityError, get_db, utcnow
from .metrics import is_bot_or_prefetch, utc_day
from .open_roles_seed import (
    BOARD_URLS,
    FORM_ENERGY_BOARD_URL,
    FORM_ENERGY_LEGACY_BOARD_URL,
    LEGACY_EXCLUDE_KEYWORDS_0CEACFC,
    LEGACY_EXCLUDE_KEYWORDS_8449A07,
    LEGACY_EXCLUDE_KEYWORDS_V2,
    PILOT_PAGES,
    PILOT_SLUGS,
    filters_json_for,
    mapping_filters,
)
from .rate_limit import enforce_rate_limit

bp = Blueprint("open_roles", __name__)

OPPORTUNITY_TYPES = ("role", "funding", "dataset", "event")
TOKEN_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,78}[a-z0-9])?$")
CACHE_FRESH_HOURS = 12
CACHE_STALE_HOURS = 48
RETRY_AFTER_FAILURE_MINUTES = 30
LEASE_SECONDS = 20
DISPLAY_LIMIT = 5
ROLE_TITLE_EXPANSIONS = (
    ("SRO", "Senior Reactor Operator (SRO)"),
    ("FEA", "Finite Element Analysis (FEA)"),
    ("ASME", "American Society of Mechanical Engineers (ASME)"),
    ("FPGA", "Field-Programmable Gate Array (FPGA)"),
)
ROLE_TITLE_DISPLAY = {
    "Senior Structural FEA Engineer": "Senior Structural Engineer (finite element analysis)",
    "Senior Structural Finite Element Analysis (FEA) Engineer": (
        "Senior Structural Engineer (finite element analysis)"
    ),
}
_KEMMERER_WA_RE = re.compile(r"\bKemmerer,\s*WA\b")
PAGE_BUDGET_SECONDS = 2.5
PAGE_FETCH_TIMEOUT = 1.8
CRON_FETCH_TIMEOUT = 10.0
CRON_RETRIES = 1
OPEN_ROLES_SEED_KEY = "open_roles_seed_v1"
OPEN_ROLES_DEFAULTS_V2_KEY = "open_roles_defaults_v2"
OPEN_ROLES_FILTERS_V3_KEY = "open_roles_filters_v3"
FETCH_HOSTS = {
    "greenhouse": "boards-api.greenhouse.io",
    "lever": "api.lever.co",
    "ashby": "api.ashbyhq.com",
}
POSTING_HOSTS = {
    "boards.greenhouse.io",
    "job-boards.greenhouse.io",
    "jobs.lever.co",
    "jobs.ashbyhq.com",
}
INACTIVE_BOARD_MARKERS = (
    "no longer active",
    "job board is no longer",
    "this board is inactive",
)
METRIC_EVENTS = ("page_view", "role_click", "signup", "substack_click", "box_hidden")
CONSENT_VERSION = "open-roles-v1"
SUBSTACK_SUBSCRIBE = "https://humanprogresslab.substack.com"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _parse_ts(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def _age_hours(value: str | None, now: datetime | None = None) -> float | None:
    parsed = _parse_ts(value)
    if parsed is None:
        return None
    moment = now or _now()
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return (moment - parsed).total_seconds() / 3600.0


def enabled() -> bool:
    return bool(current_app.config.get("OPEN_ROLES_ENABLED", True))


def fetch_enabled() -> bool:
    if current_app.config.get("TESTING") and not current_app.config.get("OPEN_ROLES_FETCH", False):
        return False
    return bool(current_app.config.get("OPEN_ROLES_FETCH", True))


def validate_token(token: str) -> str:
    value = (token or "").strip().lower()
    if not TOKEN_RE.match(value):
        raise ValueError("invalid board token")
    return value


def board_url_for(adapter: str, token: str, override: str | None = None) -> str:
    if override:
        clean = _https_url(override)
        if not clean:
            raise ValueError("invalid board url")
        return clean
    template = BOARD_URLS.get(adapter)
    if not template:
        raise ValueError("unknown adapter")
    return template.format(token=validate_token(token))


def fetch_url_for(adapter: str, token: str, *, skip: int = 0, limit: int = 100) -> str:
    clean = validate_token(token)
    if adapter == "greenhouse":
        return f"https://boards-api.greenhouse.io/v1/boards/{clean}/jobs"
    if adapter == "greenhouse_board":
        return f"https://boards-api.greenhouse.io/v1/boards/{clean}"
    if adapter == "lever":
        return f"https://api.lever.co/v0/postings/{clean}?mode=json&limit={int(limit)}&skip={int(skip)}"
    if adapter == "ashby":
        return f"https://api.ashbyhq.com/posting-api/job-board/{clean}"
    raise ValueError("unknown adapter")


def _timeout() -> float:
    try:
        return max(0.5, float(current_app.config.get("OPEN_ROLES_TIMEOUT", 3)))
    except (TypeError, ValueError, RuntimeError):
        return 3.0


def _remaining_seconds(deadline: float | None, timeout: float | None) -> float:
    wait = 3.0 if timeout is None else float(timeout)
    if deadline is None:
        return wait
    left = deadline - time.monotonic()
    if left <= 0.05:
        raise RuntimeError("fetch timed out")
    return min(wait, left)


def _read_response(resp, deadline: float | None) -> bytes:
    chunks = []
    while True:
        if deadline is not None and time.monotonic() >= deadline:
            raise RuntimeError("fetch timed out")
        reader = getattr(resp, "read", None)
        if reader is None:
            break
        try:
            chunk = reader(65536)
        except TypeError:
            chunk = reader()
            if chunk:
                chunks.append(chunk)
            break
        if not chunk:
            break
        chunks.append(chunk)
    return b"".join(chunks)


def fetch_json(url: str, timeout: float | None = None, deadline: float | None = None):
    """GET JSON from a fixed ATS host. Raises on HTTP, timeout, or bad JSON.

    ``timeout`` must be passed when calling from a worker thread. This function
    never reads Flask's ``current_app``. ``deadline`` is a monotonic clock value
    shared by every source on the same page refresh.
    """
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.hostname not in set(FETCH_HOSTS.values()):
        raise ValueError("refusing to fetch a non-ATS URL")
    wait = _remaining_seconds(deadline, timeout)
    req = Request(url, headers={"User-Agent": "HumanProgressLab/1.0", "Accept": "application/json"})
    try:
        with urlopen(req, timeout=wait) as resp:
            raw = _read_response(resp, deadline)
            encoding = (resp.headers.get("Content-Encoding") or "").lower()
            if encoding == "gzip":
                raw = gzip.decompress(raw)
            return json.loads(raw.decode("utf-8"))
    except HTTPError as exc:
        raise RuntimeError(f"HTTP {exc.code}") from exc
    except URLError as exc:
        raise RuntimeError(f"fetch failed: {exc.reason}") from exc
    except TimeoutError as exc:
        raise RuntimeError("fetch timed out") from exc
    except json.JSONDecodeError as exc:
        raise RuntimeError("malformed JSON") from exc


def _https_url(value: str | None) -> str | None:
    raw = (value or "").strip()
    if not raw or len(raw) > 2000:
        return None
    try:
        parts = urlsplit(raw)
    except ValueError:
        return None
    if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
        return None
    return raw


def posting_url_allowed(url: str) -> bool:
    clean = _https_url(url)
    if not clean:
        return False
    host = (urlsplit(clean).hostname or "").lower()
    if host in POSTING_HOSTS:
        return True
    return host.endswith(".greenhouse.io") or host.endswith(".lever.co") or host.endswith(".ashbyhq.com")


def expand_role_title(title: str) -> str:
    """Spell out mapped role acronyms once, whole-word and case-sensitive."""
    text = title or ""
    mapped = ROLE_TITLE_DISPLAY.get(text)
    if mapped is not None:
        return mapped
    for acronym, expansion in ROLE_TITLE_EXPANSIONS:
        if expansion in text:
            continue
        text = re.sub(
            rf"(?<![A-Za-z0-9]){re.escape(acronym)}(?![A-Za-z0-9])",
            expansion,
            text,
            count=1,
        )
    return text


def normalize_role_location(location: str) -> str:
    """Correct Kemmerer, WA to Kemmerer, WY. Other locations stay unchanged."""
    text = (location or "").strip()
    return _KEMMERER_WA_RE.sub("Kemmerer, WY", text)


def parse_greenhouse(payload) -> list[dict]:
    jobs = payload.get("jobs") if isinstance(payload, dict) else None
    if not isinstance(jobs, list):
        raise RuntimeError("greenhouse payload missing jobs")
    parsed = []
    for job in jobs:
        if not isinstance(job, dict):
            continue
        title = str(job.get("title") or "").strip()
        url = _https_url(job.get("absolute_url"))
        external_id = str(job.get("id") or "").strip()
        if not title or not url or not external_id:
            continue
        location = ""
        loc = job.get("location")
        if isinstance(loc, dict):
            location = str(loc.get("name") or "").strip()
        elif loc:
            location = str(loc).strip()
        departments = job.get("departments") or []
        department = ""
        if isinstance(departments, list) and departments:
            first = departments[0]
            if isinstance(first, dict):
                department = str(first.get("name") or "").strip()
        parsed.append({
            "external_id": external_id,
            "title": title[:300],
            "location": location[:200],
            "url": url,
            "department": department[:200],
            "published_at": str(job.get("updated_at") or job.get("created_at") or "") or None,
        })
    return parsed


def parse_lever(payload) -> list[dict]:
    if not isinstance(payload, list):
        raise RuntimeError("lever payload is not a list")
    parsed = []
    for job in payload:
        if not isinstance(job, dict):
            continue
        title = str(job.get("text") or "").strip()
        url = _https_url(job.get("hostedUrl") or job.get("applyUrl"))
        external_id = str(job.get("id") or "").strip()
        if not title or not url or not external_id:
            continue
        cats = job.get("categories") if isinstance(job.get("categories"), dict) else {}
        location = str(cats.get("location") or job.get("workplaceType") or "").strip()
        department = str(cats.get("department") or cats.get("team") or "").strip()
        published = job.get("createdAt")
        published_at = None
        if isinstance(published, (int, float)) and published > 0:
            published_at = datetime.fromtimestamp(published / 1000.0, timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            )
        parsed.append({
            "external_id": external_id,
            "title": title[:300],
            "location": location[:200],
            "url": url,
            "department": department[:200],
            "published_at": published_at,
        })
    return parsed


def parse_ashby(payload) -> list[dict]:
    jobs = payload.get("jobs") if isinstance(payload, dict) else None
    if not isinstance(jobs, list):
        raise RuntimeError("ashby payload missing jobs")
    parsed = []
    for job in jobs:
        if not isinstance(job, dict):
            continue
        if job.get("isListed") is False:
            continue
        title = str(job.get("title") or "").strip()
        url = _https_url(job.get("jobUrl") or job.get("applyUrl"))
        external_id = str(job.get("id") or job.get("jobId") or "").strip()
        if not title or not url or not external_id:
            continue
        location = job.get("location") or ""
        if isinstance(location, dict):
            location = location.get("name") or location.get("location") or ""
        department = str(job.get("department") or job.get("team") or "").strip()
        parsed.append({
            "external_id": external_id,
            "title": title[:300],
            "location": str(location).strip()[:200],
            "url": url,
            "department": department[:200],
            "published_at": str(job.get("publishedAt") or job.get("updatedAt") or "") or None,
        })
    return parsed


def fetch_source_jobs(
    adapter: str,
    token: str,
    fetcher=None,
    timeout: float | None = None,
    deadline: float | None = None,
) -> list[dict]:
    if fetcher is None:
        wait = 3.0 if timeout is None else float(timeout)

        def getter(url):
            remaining = _remaining_seconds(deadline, wait)
            return fetch_json(url, timeout=remaining, deadline=deadline)
    else:
        getter = fetcher
    if adapter == "greenhouse":
        try:
            meta = getter(fetch_url_for("greenhouse_board", token))
        except Exception:
            meta = None
        if isinstance(meta, dict):
            blob = " ".join(
                str(meta.get(key) or "") for key in ("name", "content", "description")
            ).lower()
            if any(marker in blob for marker in INACTIVE_BOARD_MARKERS):
                raise RuntimeError("board marked inactive")
        return parse_greenhouse(getter(fetch_url_for("greenhouse", token)))
    if adapter == "lever":
        jobs = []
        skip = 0
        limit = 100
        while True:
            if deadline is not None and time.monotonic() >= deadline - 0.05:
                raise RuntimeError("fetch timed out")
            page = getter(fetch_url_for("lever", token, skip=skip, limit=limit))
            parsed = parse_lever(page)
            jobs.extend(parsed)
            if not isinstance(page, list) or len(page) < limit:
                break
            skip += limit
            if skip > 5000:
                raise RuntimeError("lever pagination exceeded")
        return jobs
    if adapter == "ashby":
        return parse_ashby(getter(fetch_url_for("ashby", token)))
    raise RuntimeError("unsupported adapter")


def _keyword_hit(text: str, keywords) -> bool:
    haystack = (text or "").lower()
    return any(str(keyword).lower() in haystack for keyword in keywords if str(keyword).strip())


def _exclude_hit(text: str, keywords) -> bool:
    """Match exclusion phrases and whole words, not raw substrings."""
    haystack = (text or "").lower()
    for keyword in keywords:
        needle = str(keyword).lower().strip()
        if not needle:
            continue
        if re.search(rf"(?<![a-z0-9]){re.escape(needle)}(?![a-z0-9])", haystack):
            return True
    return False


def role_matches_filters(role: dict, filters: dict | None) -> bool:
    spec = filters or {}
    title = role.get("title") or ""
    department = role.get("department") or ""
    blob = f"{title} {department}"
    exclude_keywords = spec.get("exclude_keywords") or []
    exclude_departments = spec.get("exclude_departments") or []
    if _exclude_hit(blob, exclude_keywords) or _exclude_hit(department, exclude_departments):
        return False
    include_keywords = spec.get("include_keywords") or []
    include_departments = spec.get("include_departments") or []
    if include_keywords or include_departments:
        return _keyword_hit(blob, include_keywords) or _keyword_hit(department, include_departments)
    return True


def load_filters(raw) -> dict:
    if isinstance(raw, dict):
        return raw
    try:
        data = json.loads(raw or "{}")
    except (TypeError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _table_set(conn) -> set[str]:
    if _is_pg(conn):
        rows = conn.execute(
            "SELECT tablename FROM pg_catalog.pg_tables WHERE schemaname = 'public'"
        ).fetchall()
        return {r[0] for r in rows}
    return {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def _meta_value(conn, key: str):
    if "schema_meta" not in _table_set(conn):
        return None
    row = conn.execute("SELECT value FROM schema_meta WHERE key = ?", (key,)).fetchone()
    return row[0] if row else None


def _set_meta_value(conn, key: str, value: str = "done") -> None:
    conn.execute(
        "INSERT INTO schema_meta(key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )


def _normalize_filters_json(raw) -> str:
    return json.dumps(load_filters(raw), sort_keys=True)


def upgrade_open_roles_defaults_v2(conn) -> list[str]:
    """One-time upgrade of untouched 8449a07/0ceacfc defaults. Never touches curator edits."""
    tables = _table_set(conn)
    needed = {"schema_meta", "opportunity_sources", "problem_opportunity_sources", "problems"}
    if not needed <= tables:
        return []
    if _meta_value(conn, OPEN_ROLES_DEFAULTS_V2_KEY) is not None:
        return []
    actions = []
    source_count = conn.execute("SELECT COUNT(*) FROM opportunity_sources").fetchone()[0]
    map_count = conn.execute("SELECT COUNT(*) FROM problem_opportunity_sources").fetchone()[0]
    if (source_count or map_count) and _meta_value(conn, OPEN_ROLES_SEED_KEY) is None:
        _set_meta_value(conn, OPEN_ROLES_SEED_KEY, "done")
        actions.append("marked open roles seed complete")
    updated_sources = 0
    updated_maps = 0
    form = conn.execute(
        "SELECT id, board_url, organization, token FROM opportunity_sources "
        "WHERE adapter = 'ashby' AND token = 'formenergy'"
    ).fetchone()
    if form is not None:
        board = form["board_url"] if hasattr(form, "keys") else form[1]
        organization = form["organization"] if hasattr(form, "keys") else form[2]
        if board == FORM_ENERGY_LEGACY_BOARD_URL and organization == "Form Energy":
            conn.execute(
                "UPDATE opportunity_sources SET board_url = ? WHERE id = ?",
                (FORM_ENERGY_BOARD_URL, form["id"] if hasattr(form, "keys") else form[0]),
            )
            updated_sources += 1
    pages_by_slug = {page["slug"]: page for page in PILOT_PAGES}
    rows = conn.execute(
        "SELECT m.id, m.filters_json, m.evidence_note, p.slug, s.adapter, s.token "
        "FROM problem_opportunity_sources m "
        "JOIN problems p ON p.id = m.problem_id "
        "JOIN opportunity_sources s ON s.id = m.source_id "
        "WHERE m.opportunity_type = 'role'"
    ).fetchall()
    for row in rows:
        slug = row["slug"] if hasattr(row, "keys") else row[3]
        adapter = row["adapter"] if hasattr(row, "keys") else row[4]
        token = row["token"] if hasattr(row, "keys") else row[5]
        page = pages_by_slug.get(slug)
        if page is None:
            continue
        org = next((item for item in page["orgs"] if item["adapter"] == adapter and item["token"] == token), None)
        if org is None:
            continue
        current = _normalize_filters_json(row["filters_json"] if hasattr(row, "keys") else row[1])
        legacy_8449 = _normalize_filters_json(filters_json_for(org, LEGACY_EXCLUDE_KEYWORDS_8449A07))
        legacy_0cea = _normalize_filters_json(filters_json_for(org, LEGACY_EXCLUDE_KEYWORDS_0CEACFC))
        if current not in {legacy_8449, legacy_0cea}:
            continue
        evidence = row["evidence_note"] if hasattr(row, "keys") else row[2]
        default_evidence = org.get("evidence_note") or ""
        if evidence != default_evidence:
            continue
        conn.execute(
            "UPDATE problem_opportunity_sources SET filters_json = ? WHERE id = ?",
            (filters_json_for(org, LEGACY_EXCLUDE_KEYWORDS_V2), row["id"] if hasattr(row, "keys") else row[0]),
        )
        updated_maps += 1
    _set_meta_value(conn, OPEN_ROLES_DEFAULTS_V2_KEY, "done")
    if updated_sources:
        actions.append(f"updated {updated_sources} opportunity source defaults")
    if updated_maps:
        actions.append(f"updated {updated_maps} problem opportunity mapping defaults")
    return actions


def upgrade_open_roles_filters_v3(conn) -> list[str]:
    """One-time upgrade of untouched defaults_v2 filters. Never touches curator edits."""
    tables = _table_set(conn)
    needed = {"schema_meta", "opportunity_sources", "problem_opportunity_sources", "problems"}
    if not needed <= tables:
        return []
    if _meta_value(conn, OPEN_ROLES_FILTERS_V3_KEY) is not None:
        return []
    actions = []
    updated_maps = 0
    pages_by_slug = {page["slug"]: page for page in PILOT_PAGES}
    rows = conn.execute(
        "SELECT m.id, m.filters_json, m.evidence_note, p.slug, s.adapter, s.token "
        "FROM problem_opportunity_sources m "
        "JOIN problems p ON p.id = m.problem_id "
        "JOIN opportunity_sources s ON s.id = m.source_id "
        "WHERE m.opportunity_type = 'role'"
    ).fetchall()
    for row in rows:
        slug = row["slug"] if hasattr(row, "keys") else row[3]
        adapter = row["adapter"] if hasattr(row, "keys") else row[4]
        token = row["token"] if hasattr(row, "keys") else row[5]
        page = pages_by_slug.get(slug)
        if page is None:
            continue
        org = next((item for item in page["orgs"] if item["adapter"] == adapter and item["token"] == token), None)
        if org is None:
            continue
        current = _normalize_filters_json(row["filters_json"] if hasattr(row, "keys") else row[1])
        defaults_v2 = _normalize_filters_json(filters_json_for(org, LEGACY_EXCLUDE_KEYWORDS_V2))
        if current != defaults_v2:
            continue
        evidence = row["evidence_note"] if hasattr(row, "keys") else row[2]
        default_evidence = org.get("evidence_note") or ""
        if evidence != default_evidence:
            continue
        conn.execute(
            "UPDATE problem_opportunity_sources SET filters_json = ? WHERE id = ?",
            (filters_json_for(org), row["id"] if hasattr(row, "keys") else row[0]),
        )
        updated_maps += 1
    _set_meta_value(conn, OPEN_ROLES_FILTERS_V3_KEY, "done")
    if updated_maps:
        actions.append(f"updated {updated_maps} problem opportunity mapping filters")
    return actions


def seed_open_roles_pilot(conn) -> list[str]:
    """Insert curated sources and mappings once. Later startups never re-insert defaults."""
    tables = _table_set(conn)
    needed = {"problems", "opportunity_sources", "problem_opportunity_sources"}
    if not needed <= tables:
        return []
    actions = upgrade_open_roles_defaults_v2(conn)
    actions.extend(upgrade_open_roles_filters_v3(conn))
    if _meta_value(conn, OPEN_ROLES_SEED_KEY) is not None:
        return actions
    inserted_sources = 0
    inserted_maps = 0
    for page in PILOT_PAGES:
        problem = conn.execute("SELECT id FROM problems WHERE slug = ?", (page["slug"],)).fetchone()
        if problem is None:
            continue
        problem_id = problem[0]
        for org in page["orgs"]:
            adapter = org["adapter"]
            token = validate_token(org["token"])
            board = board_url_for(adapter, token, org.get("board_url"))
            existing = conn.execute(
                "SELECT id FROM opportunity_sources WHERE adapter = ? AND token = ?",
                (adapter, token),
            ).fetchone()
            if existing is None:
                conn.execute(
                    "INSERT INTO opportunity_sources "
                    "(organization, adapter, token, board_url, opportunity_type, enabled) "
                    "VALUES (?, ?, ?, ?, 'role', 1)",
                    (org["organization"], adapter, token, board),
                )
                inserted_sources += 1
                source_id = conn.execute(
                    "SELECT id FROM opportunity_sources WHERE adapter = ? AND token = ?",
                    (adapter, token),
                ).fetchone()[0]
            else:
                source_id = existing[0]
            filters_json = json.dumps(mapping_filters(org), sort_keys=True)
            mapped = conn.execute(
                "SELECT id FROM problem_opportunity_sources "
                "WHERE problem_id = ? AND source_id = ? AND opportunity_type = 'role'",
                (problem_id, source_id),
            ).fetchone()
            if mapped is None:
                conn.execute(
                    "INSERT INTO problem_opportunity_sources "
                    "(problem_id, source_id, opportunity_type, filters_json, evidence_note, enabled) "
                    "VALUES (?, ?, 'role', ?, ?, 1)",
                    (problem_id, source_id, filters_json, org.get("evidence_note") or ""),
                )
                inserted_maps += 1
    if inserted_sources:
        actions.append(f"seeded {inserted_sources} opportunity sources")
    if inserted_maps:
        actions.append(f"seeded {inserted_maps} problem opportunity mappings")
    pilot_ready = all(
        conn.execute("SELECT 1 FROM problems WHERE slug = ?", (slug,)).fetchone()
        for slug in PILOT_SLUGS
    )
    if pilot_ready:
        _set_meta_value(conn, OPEN_ROLES_SEED_KEY, "done")
    return actions


def _is_pg(conn) -> bool:
    return conn.__class__.__name__ == "PgConnection"


def _source_needs_refresh(row, now: datetime | None = None) -> bool:
    moment = now or _now()
    success_age = _age_hours(row["last_success_at"], moment)
    if success_age is not None and success_age < CACHE_FRESH_HOURS:
        return False
    attempt_age = _age_hours(row["last_attempt_at"], moment)
    if (
        row["last_error"]
        and attempt_age is not None
        and attempt_age < (RETRY_AFTER_FAILURE_MINUTES / 60.0)
        and (success_age is None or success_age >= CACHE_FRESH_HOURS)
    ):
        return False
    lease_until = _parse_ts(row["refresh_lease_until"])
    if lease_until is not None:
        if lease_until.tzinfo is None:
            lease_until = lease_until.replace(tzinfo=timezone.utc)
        if lease_until > moment:
            return False
    return True


def _acquire_lease(db, source_id: int, now: datetime) -> bool:
    lease_until = (now + timedelta(seconds=LEASE_SECONDS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    now_s = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    cur = db.execute(
        "UPDATE opportunity_sources SET refresh_lease_until = ?, last_attempt_at = ? "
        "WHERE id = ? AND (refresh_lease_until IS NULL OR refresh_lease_until < ?)",
        (lease_until, now_s, source_id, now_s),
    )
    db.commit()
    return bool(cur.rowcount)


def _store_snapshot(db, source, jobs: list[dict], now_s: str) -> None:
    seen = set()
    for job in jobs:
        if not posting_url_allowed(job["url"]):
            continue
        seen.add(job["external_id"])
        title = expand_role_title(job["title"])
        location = normalize_role_location(job.get("location") or "")
        existing = db.execute(
            "SELECT id FROM opportunities WHERE source_id = ? AND external_id = ?",
            (source["id"], job["external_id"]),
        ).fetchone()
        if existing is None:
            db.execute(
                "INSERT INTO opportunities (source_id, external_id, opportunity_type, title, organization, "
                "location, url, department, published_at, first_seen_at, last_seen_at, status, extra_json) "
                "VALUES (?, ?, 'role', ?, ?, ?, ?, ?, ?, ?, ?, 'open', '{}')",
                (
                    source["id"], job["external_id"], title, source["organization"],
                    location, job["url"], job.get("department") or "",
                    job.get("published_at"), now_s, now_s,
                ),
            )
        else:
            db.execute(
                "UPDATE opportunities SET title = ?, organization = ?, location = ?, url = ?, "
                "department = ?, published_at = ?, last_seen_at = ?, status = 'open' WHERE id = ?",
                (
                    title, source["organization"], location, job["url"],
                    job.get("department") or "", job.get("published_at"), now_s, existing[0],
                ),
            )
    open_rows = db.execute(
        "SELECT id, external_id FROM opportunities WHERE source_id = ? AND status = 'open'",
        (source["id"],),
    ).fetchall()
    for row in open_rows:
        if row["external_id"] not in seen:
            db.execute("UPDATE opportunities SET status = 'closed' WHERE id = ?", (row["id"],))
    db.execute(
        "UPDATE opportunity_sources SET last_success_at = ?, last_error = NULL, refresh_lease_until = NULL "
        "WHERE id = ?",
        (now_s, source["id"]),
    )


def _source_dict(row) -> dict:
    return {key: row[key] for key in row.keys()}


def http_status(url: str, timeout: float = 5.0) -> int | None:
    """Return an HTTP status for a public https URL, or None on network failure."""
    clean = _https_url(url)
    if not clean:
        return None
    req = Request(
        clean,
        headers={"User-Agent": "HumanProgressLab/1.0", "Accept": "text/html,application/json"},
        method="GET",
    )
    try:
        with urlopen(req, timeout=timeout) as resp:
            resp.read(64)
            return int(getattr(resp, "status", 200) or 200)
    except HTTPError as exc:
        return int(exc.code)
    except Exception:
        return None


def link_is_missing(url: str, timeout: float = 5.0, checker=None) -> bool:
    status = checker(url) if checker is not None else http_status(url, timeout=timeout)
    return status in (404, 410)


def check_source_links(source, jobs: list[dict], timeout: float = 5.0, checker=None) -> bool:
    """True when the board URL and a sample posting are not 404/410."""
    board = source["board_url"] if not isinstance(source, dict) else source.get("board_url")
    if board and link_is_missing(board, timeout=timeout, checker=checker):
        return False
    sample = next(
        (
            job.get("url")
            for job in jobs
            if job.get("url") and "don't see the job" not in (job.get("title") or "").lower()
        ),
        None,
    )
    if sample and link_is_missing(sample, timeout=timeout, checker=checker):
        return False
    return True


def _mark_links(db, source_id: int, ok: bool) -> None:
    db.execute(
        "UPDATE opportunity_sources SET links_ok = ? WHERE id = ?",
        (1 if ok else 0, source_id),
    )


def _fetch_jobs_with_retry(adapter, token, timeout, retries, fetcher=None, deadline=None):
    last_exc = None
    attempts = 1 + max(0, int(retries))
    for _ in range(attempts):
        try:
            return fetch_source_jobs(
                adapter, token, fetcher=fetcher, timeout=timeout, deadline=deadline
            )
        except Exception as exc:
            last_exc = exc
    raise last_exc


def _refresh_sources(
    db,
    sources,
    *,
    timeout: float,
    budget: float,
    retries: int = 0,
    fetcher=None,
    checker=None,
    check_links: bool = True,
    deadline: float | None = None,
) -> None:
    todo = [_source_dict(row) for row in sources]
    if not todo:
        return
    logger = current_app.logger
    if deadline is None:
        deadline = time.monotonic() + max(0.2, float(budget))
    # Keep a short slice of the page budget for snapshot writes and link checks.
    reserve = 0.2 if budget < 30 else 0.0
    fetch_deadline = min(deadline, deadline - reserve) if reserve else deadline

    def _run(source):
        jobs = _fetch_jobs_with_retry(
            source["adapter"],
            source["token"],
            timeout,
            retries,
            fetcher=fetcher,
            deadline=fetch_deadline,
        )
        return source["id"], jobs

    results = {}
    errors = {}
    workers = []
    for source in todo:
        box = {}

        def _worker(source=source, box=box):
            try:
                box["value"] = _run(source)
            except Exception as exc:
                box["error"] = exc

        thread = threading.Thread(
            target=_worker,
            name=f"open-roles-{source['token']}",
            daemon=True,
        )
        thread.start()
        workers.append((source, thread, box))
    for _source, thread, _box in workers:
        remaining = fetch_deadline - time.monotonic()
        if remaining > 0:
            thread.join(remaining)
    for source, thread, box in workers:
        if thread.is_alive() or ("value" not in box and "error" not in box):
            errors[source["id"]] = (source, RuntimeError("fetch timed out"))
        elif "error" in box:
            errors[source["id"]] = (source, box["error"])
        else:
            _source_id, jobs = box["value"]
            results[source["id"]] = (source, jobs)

    now_s = _now().strftime("%Y-%m-%dT%H:%M:%SZ")
    stored = {}
    for source_id, (source, jobs) in results.items():
        try:
            _store_snapshot(db, source, jobs, now_s)
            db.commit()
            stored[source_id] = (source, jobs)
        except Exception as exc:
            db.rollback()
            errors[source_id] = (source, exc)
    if check_links and stored:
        remaining = deadline - time.monotonic()
        if remaining >= 0.15 or budget >= 30:
            wait = timeout if budget >= 30 else min(0.7, max(0.15, remaining))
            health_workers = []
            for source_id, (source, jobs) in stored.items():
                box = {}

                def _health(source=source, jobs=jobs, box=box):
                    try:
                        box["ok"] = bool(check_source_links(source, jobs, wait, checker))
                    except Exception:
                        box["ok"] = True

                thread = threading.Thread(
                    target=_health,
                    name=f"open-roles-health-{source_id}",
                    daemon=True,
                )
                thread.start()
                health_workers.append((source_id, thread, box))
            for _source_id, thread, _box in health_workers:
                health_left = deadline - time.monotonic()
                if health_left > 0:
                    thread.join(health_left)
            for source_id, thread, box in health_workers:
                if thread.is_alive() or "ok" not in box:
                    continue
                ok = bool(box["ok"])
                _mark_links(db, source_id, ok)
                if not ok:
                    db.execute(
                        "UPDATE opportunity_sources SET last_error = ? WHERE id = ?",
                        ("unhealthy: board or posting returned 404", source_id),
                    )
            db.commit()
    for source_id, (source, exc) in errors.items():
        try:
            db.execute(
                "UPDATE opportunity_sources SET last_error = ?, last_attempt_at = ?, refresh_lease_until = NULL "
                "WHERE id = ?",
                (str(exc)[:300], now_s, source["id"]),
            )
            db.commit()
        except Exception:
            db.rollback()
        logger.warning("Open roles refresh failed for %s: %s", source["organization"], exc)


def refresh_source(db, source, fetcher=None, checker=None) -> None:
    timeout = CRON_FETCH_TIMEOUT
    try:
        timeout = max(timeout, float(current_app.config.get("OPEN_ROLES_CRON_TIMEOUT", CRON_FETCH_TIMEOUT)))
    except (TypeError, ValueError, RuntimeError):
        pass
    check_links = fetcher is None or checker is not None
    _refresh_sources(
        db,
        [source],
        timeout=timeout,
        budget=timeout * (1 + CRON_RETRIES) + 2,
        retries=CRON_RETRIES,
        fetcher=fetcher,
        checker=checker,
        check_links=check_links,
    )


def refresh_sources_for_problem(db, problem_id: int, fetcher=None, checker=None) -> None:
    if not fetch_enabled() and fetcher is None:
        return
    rows = db.execute(
        "SELECT s.* FROM opportunity_sources s "
        "JOIN problem_opportunity_sources m ON m.source_id = s.id "
        "WHERE m.problem_id = ? AND m.enabled = 1 AND s.enabled = 1",
        (problem_id,),
    ).fetchall()
    now = _now()
    todo = []
    for row in rows:
        if _source_needs_refresh(row, now) and _acquire_lease(db, row["id"], now):
            todo.append(row)
    if not todo:
        return
    try:
        budget = float(current_app.config.get("OPEN_ROLES_PAGE_BUDGET", PAGE_BUDGET_SECONDS))
    except (TypeError, ValueError):
        budget = PAGE_BUDGET_SECONDS
    elapsed = 0.0
    try:
        started = g.get("request_started")
        if started is not None:
            elapsed = max(0.0, time.perf_counter() - float(started))
    except RuntimeError:
        elapsed = 0.0
    # The page budget covers both sources together, including work already done
    # on this request, so fusion cannot spend 2.5s on each board.
    remaining_budget = max(0.2, float(budget) - elapsed - 0.22)
    deadline = time.monotonic() + remaining_budget
    timeout = min(PAGE_FETCH_TIMEOUT, max(0.4, remaining_budget))
    check_links = fetcher is None or checker is not None
    _refresh_sources(
        db,
        todo,
        timeout=timeout,
        budget=remaining_budget,
        retries=0,
        fetcher=fetcher,
        checker=checker,
        check_links=check_links,
        deadline=deadline,
    )


def refresh_all_sources(db, fetcher=None, checker=None) -> None:
    rows = db.execute("SELECT * FROM opportunity_sources WHERE enabled = 1").fetchall()
    try:
        timeout = float(current_app.config.get("OPEN_ROLES_CRON_TIMEOUT", CRON_FETCH_TIMEOUT))
    except (TypeError, ValueError, RuntimeError):
        timeout = CRON_FETCH_TIMEOUT
    timeout = max(1.0, timeout)
    check_links = fetcher is None or checker is not None
    _refresh_sources(
        db,
        rows,
        timeout=timeout,
        budget=timeout * (1 + CRON_RETRIES) * 2 + 5,
        retries=CRON_RETRIES,
        fetcher=fetcher,
        checker=checker,
        check_links=check_links,
    )


def _cache_usable(source, now: datetime | None = None) -> bool:
    age = _age_hours(source["last_success_at"], now)
    return age is not None and age <= CACHE_STALE_HOURS


def relevant_roles_for_problem(db, problem_id: int) -> dict:
    mappings = db.execute(
        "SELECT m.*, s.organization, s.adapter, s.token, s.board_url, s.last_success_at, s.last_error, s.links_ok "
        "FROM problem_opportunity_sources m "
        "JOIN opportunity_sources s ON s.id = m.source_id "
        "WHERE m.problem_id = ? AND m.enabled = 1 AND s.enabled = 1 AND m.opportunity_type = 'role'",
        (problem_id,),
    ).fetchall()
    now = _now()
    orgs = []
    roles = []
    checked = []
    for mapping in mappings:
        if not _cache_usable(mapping, now):
            continue
        if mapping["links_ok"] is not None and int(mapping["links_ok"]) == 0:
            continue
        checked.append(mapping["last_success_at"])
        filters = load_filters(mapping["filters_json"])
        open_roles = db.execute(
            "SELECT * FROM opportunities WHERE source_id = ? AND status = 'open' AND opportunity_type = 'role' "
            "ORDER BY published_at DESC, id DESC",
            (mapping["source_id"],),
        ).fetchall()
        matched = [dict(role) for role in open_roles if role_matches_filters(dict(role), filters)]
        orgs.append({
            "organization": mapping["organization"],
            "board_url": mapping["board_url"],
            "count": len(matched),
            "source_id": mapping["source_id"],
        })
        for role in matched:
            role["organization"] = mapping["organization"]
            role["board_url"] = mapping["board_url"]
            role["source_id"] = mapping["source_id"]
            role["title"] = expand_role_title(role.get("title") or "")
            role["location"] = normalize_role_location(role.get("location") or "")
            roles.append(role)
    selected = _pick_display_roles(roles, DISPLAY_LIMIT)
    shown_by_org = {}
    for role in selected:
        shown_by_org[role["organization"]] = shown_by_org.get(role["organization"], 0) + 1
    see_all = []
    for org in orgs:
        shown = shown_by_org.get(org["organization"], 0)
        if org["count"] > shown:
            see_all.append(org)
    last_checked = max(checked) if checked else None
    return {
        "roles": selected,
        "see_all": see_all,
        "orgs": orgs,
        "last_checked": last_checked,
        "visible": bool(selected),
    }


def _pick_display_roles(roles: list[dict], limit: int) -> list[dict]:
    by_org: dict[str, list[dict]] = {}
    for role in roles:
        by_org.setdefault(role["organization"], []).append(role)
    for group in by_org.values():
        group.sort(key=lambda item: (item.get("published_at") or "", item.get("id") or 0), reverse=True)
    org_names = list(by_org)
    picked = []
    index = 0
    while len(picked) < limit and any(by_org[name] for name in org_names):
        name = org_names[index % len(org_names)]
        if by_org[name]:
            picked.append(by_org[name].pop(0))
        index += 1
        if index > limit * max(1, len(org_names)) + 5:
            break
    return picked


def problem_opportunities_context(problem) -> dict:
    empty = {"opportunities": None}
    if not enabled() or problem is None:
        return empty
    slug = problem["slug"] if not isinstance(problem, dict) else problem.get("slug")
    if slug not in PILOT_SLUGS:
        return empty
    db = get_db()
    try:
        refresh_sources_for_problem(db, problem["id"])
    except Exception as exc:
        current_app.logger.warning("Open roles refresh skipped: %s", exc)
        try:
            db.rollback()
        except Exception:
            pass
    try:
        payload = relevant_roles_for_problem(db, problem["id"])
    except Exception as exc:
        current_app.logger.warning("Open roles display failed: %s", exc)
        return empty
    if not payload["visible"]:
        return empty
    payload["problem"] = problem
    payload["signup_action"] = url_for("open_roles.subscribe_roles", problem_ref=slug or problem["id"])
    return {"opportunities": payload}


def record_metric(db, problem_id: int, event: str, opportunity_type: str = "role") -> None:
    if event not in METRIC_EVENTS:
        return
    day = utc_day()
    db.execute(
        "INSERT INTO opportunity_metrics (day, problem_id, opportunity_type, event, count) "
        "VALUES (?, ?, ?, ?, 1) "
        "ON CONFLICT(day, problem_id, opportunity_type, event) DO UPDATE SET count = opportunity_metrics.count + 1",
        (day, problem_id, opportunity_type, event),
    )
    db.commit()


def _is_bot_or_prefetch() -> bool:
    return is_bot_or_prefetch()


def maybe_record_pilot_page_view(problem, box_visible: bool = False) -> None:
    try:
        if not enabled() or problem is None:
            return
        slug = problem["slug"]
        if slug not in PILOT_SLUGS:
            return
        if request.method != "GET" or _is_bot_or_prefetch():
            return
        record_metric(get_db(), problem["id"], "page_view" if box_visible else "box_hidden")
    except Exception as exc:
        try:
            get_db().rollback()
        except Exception:
            pass
        current_app.logger.warning("Open roles page-view log failed: %s", exc)


def collect_open_roles_metrics(db) -> dict:
    pages = []
    totals = {event: 0 for event in METRIC_EVENTS}
    slug_by_id = {}
    if "problems" in _table_names(db):
        for row in db.execute("SELECT id, slug FROM problems").fetchall():
            slug_by_id[row["id"]] = row["slug"]
    counts = {}
    try:
        rows = db.execute(
            "SELECT problem_id, event, SUM(count) AS c FROM opportunity_metrics "
            "WHERE opportunity_type = 'role' GROUP BY problem_id, event"
        ).fetchall()
    except Exception:
        rows = []
    for row in rows:
        counts.setdefault(row["problem_id"], {event: 0 for event in METRIC_EVENTS})
        if row["event"] in METRIC_EVENTS:
            counts[row["problem_id"]][row["event"]] = int(row["c"] or 0)
    for slug in PILOT_SLUGS:
        problem = db.execute("SELECT id FROM problems WHERE slug = ?", (slug,)).fetchone()
        problem_id = problem[0] if problem else None
        page_counts = counts.get(problem_id, {event: 0 for event in METRIC_EVENTS}) if problem_id else {
            event: 0 for event in METRIC_EVENTS
        }
        views = page_counts["page_view"]
        clicks = page_counts["role_click"]
        pages.append({
            "slug": slug,
            "page_views": views,
            "role_clicks": clicks,
            "click_rate": round((clicks / views), 4) if views else 0,
            "signups": page_counts["signup"],
            "substack_clicks": page_counts["substack_click"],
            "box_hidden": page_counts["box_hidden"],
        })
        for event in METRIC_EVENTS:
            totals[event] += page_counts[event]
    views = totals["page_view"]
    clicks = totals["role_click"]
    return {
        "page_views": views,
        "role_clicks": clicks,
        "click_rate": round((clicks / views), 4) if views else 0,
        "signups": totals["signup"],
        "substack_clicks": totals["substack_click"],
        "box_hidden": totals["box_hidden"],
        "pages": pages,
    }


def _table_names(db) -> set[str]:
    try:
        if _is_pg(db):
            rows = db.execute(
                "SELECT tablename FROM pg_catalog.pg_tables WHERE schemaname = 'public'"
            ).fetchall()
            return {r[0] for r in rows}
        return {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    except Exception:
        return set()


def _pilot_problem_or_404(problem_ref):
    from .problems import resolve_problem_or_404

    problem = resolve_problem_or_404(problem_ref)
    if problem["slug"] not in PILOT_SLUGS:
        abort(404)
    return problem


@bp.post("/problems/<problem_ref>/roles/subscribe")
def subscribe_roles(problem_ref):
    problem = _pilot_problem_or_404(problem_ref)
    dest = url_for("main.problem_detail", problem_ref=problem["slug"], _anchor="open-roles")
    if (request.form.get("contact_website") or "").strip():
        return redirect(url_for("open_roles.roles_thanks", problem_ref=problem["slug"]), code=303)
    if _is_bot_or_prefetch():
        return redirect(url_for("open_roles.roles_thanks", problem_ref=problem["slug"]), code=303)
    limited = enforce_rate_limit("open_roles")
    if limited is not None:
        return limited
    email = normalize_email(request.form.get("email"))
    if not email or len(email) > 254 or not EMAIL_RE.match(email):
        flash("Enter a valid email address.", "error")
        return redirect(dest)
    db = get_db()
    created = False
    try:
        db.execute(
            "INSERT INTO opportunity_subscriptions "
            "(email, problem_id, opportunity_type, consent_version, created_at) "
            "VALUES (?, ?, 'role', ?, ?)",
            (email, problem["id"], CONSENT_VERSION, utcnow()),
        )
        db.commit()
        created = True
    except IntegrityError:
        db.rollback()
    if created:
        try:
            record_metric(db, problem["id"], "signup")
        except Exception:
            db.rollback()
    return redirect(url_for("open_roles.roles_thanks", problem_ref=problem["slug"]), code=303)


@bp.get("/problems/<problem_ref>/roles/thanks")
def roles_thanks(problem_ref):
    problem = _pilot_problem_or_404(problem_ref)
    substack = url_for("open_roles.go_substack", problem=problem["slug"])
    return render_template(
        "open_roles_thanks.html",
        problem=problem,
        substack_url=substack,
        substack_home=SUBSTACK_SUBSCRIBE,
    )


@bp.get("/go/role/<int:opportunity_id>")
def go_role(opportunity_id):
    db = get_db()
    problem_ref = (request.args.get("problem") or "").strip()
    row = db.execute(
        "SELECT o.*, s.organization AS source_org, s.enabled AS source_enabled, "
        "s.last_success_at, s.links_ok FROM opportunities o "
        "JOIN opportunity_sources s ON s.id = o.source_id WHERE o.id = ?",
        (opportunity_id,),
    ).fetchone()
    if row is None:
        abort(404)
    mapping = None
    problem = None
    if problem_ref:
        from .problems import resolve_problem_or_404
        problem = resolve_problem_or_404(problem_ref)
        mapping = db.execute(
            "SELECT m.* FROM problem_opportunity_sources m "
            "WHERE m.problem_id = ? AND m.source_id = ? AND m.enabled = 1",
            (problem["id"], row["source_id"]),
        ).fetchone()
        if mapping is None:
            abort(404)
    else:
        mapping = db.execute(
            "SELECT m.*, p.slug, p.id AS problem_id FROM problem_opportunity_sources m "
            "JOIN problems p ON p.id = m.problem_id "
            "WHERE m.source_id = ? AND m.enabled = 1 ORDER BY m.id LIMIT 1",
            (row["source_id"],),
        ).fetchone()
        if mapping is None:
            abort(404)
        problem = {"id": mapping["problem_id"], "slug": mapping["slug"]}
    target = row["url"]
    if not posting_url_allowed(target):
        abort(404)
    fallback = url_for("main.problem_detail", problem_ref=problem["slug"], _anchor="open-roles")
    hidden = (
        row["status"] != "open"
        or not int(row["source_enabled"] or 0)
        or (row["links_ok"] is not None and int(row["links_ok"]) == 0)
        or not _cache_usable(row)
        or not role_matches_filters(dict(row), load_filters(mapping["filters_json"]))
    )
    if hidden:
        flash("That role is no longer listed.", "error")
        return redirect(fallback)
    if request.method != "HEAD" and not _is_bot_or_prefetch():
        try:
            record_metric(db, problem["id"], "role_click")
        except Exception as exc:
            try:
                db.rollback()
            except Exception:
                pass
            current_app.logger.warning("Open roles click log failed: %s", exc)
    response = redirect(target, code=302)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@bp.get("/go/substack")
def go_substack():
    problem_ref = (request.args.get("problem") or "").strip()
    problem = _pilot_problem_or_404(problem_ref) if problem_ref else None
    if problem is not None and request.method != "HEAD" and not _is_bot_or_prefetch():
        try:
            record_metric(get_db(), problem["id"], "substack_click")
        except Exception as exc:
            try:
                get_db().rollback()
            except Exception:
                pass
            current_app.logger.warning("Open roles Substack click log failed: %s", exc)
    response = redirect(SUBSTACK_SUBSCRIBE, code=302)
    response.headers["Cache-Control"] = "no-store"
    return response


def _cron_secret() -> str:
    return (current_app.config.get("CRON_SECRET") or "").strip()


def _cron_authorized() -> bool:
    secret = _cron_secret()
    if not secret:
        return False
    header = request.headers.get("Authorization") or ""
    expected = f"Bearer {secret}"
    if len(header) != len(expected):
        return False
    return hmac.compare_digest(header, expected)


@bp.route("/internal/cron/open-roles", methods=["GET", "POST"])
def cron_refresh_open_roles():
    """Daily Vercel Cron target. Requires Authorization: Bearer $CRON_SECRET."""
    if not _cron_secret():
        abort(404)
    if not _cron_authorized():
        abort(403)
    db = get_db()
    refresh_all_sources(db)
    return jsonify({"ok": True})


@click.command("refresh-open-roles")
@with_appcontext
def refresh_open_roles_command():
    """Fetch every enabled Open roles board and store a fresh snapshot."""
    db = get_db()
    refresh_all_sources(db)
    click.echo("Open roles boards refreshed.")


def init_app(app) -> None:
    app.cli.add_command(refresh_open_roles_command)
