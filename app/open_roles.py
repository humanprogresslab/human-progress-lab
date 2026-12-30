"""Open roles pilot: curated boards, server-side fetch, display, signup, tracking."""
from __future__ import annotations

import gzip
import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

import click
from flask import (
    Blueprint, abort, current_app, flash, redirect, render_template, request, url_for,
)
from flask.cli import with_appcontext

from .auth import EMAIL_RE, normalize_email
from .db import IntegrityError, get_db, utcnow
from .metrics import BOT_UA_MARKERS, utc_day
from .open_roles_seed import BOARD_URLS, PILOT_PAGES, PILOT_SLUGS, mapping_filters
from .rate_limit import enforce_rate_limit

bp = Blueprint("open_roles", __name__)

OPPORTUNITY_TYPES = ("role", "funding", "dataset", "event")
TOKEN_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,78}[a-z0-9])?$")
CACHE_FRESH_HOURS = 12
CACHE_STALE_HOURS = 48
RETRY_AFTER_FAILURE_MINUTES = 30
LEASE_SECONDS = 20
DISPLAY_LIMIT = 5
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
METRIC_EVENTS = ("page_view", "role_click", "signup", "substack_click")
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


def board_url_for(adapter: str, token: str) -> str:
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
    except (TypeError, ValueError):
        return 3.0


def fetch_json(url: str, timeout: float | None = None):
    """GET JSON from a fixed ATS host. Raises on HTTP, timeout, or bad JSON."""
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.hostname not in set(FETCH_HOSTS.values()):
        raise ValueError("refusing to fetch a non-ATS URL")
    req = Request(url, headers={"User-Agent": "HumanProgressLab/1.0", "Accept": "application/json"})
    try:
        with urlopen(req, timeout=timeout if timeout is not None else _timeout()) as resp:
            raw = resp.read()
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


def fetch_source_jobs(adapter: str, token: str, fetcher=None) -> list[dict]:
    getter = fetcher or fetch_json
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


def role_matches_filters(role: dict, filters: dict | None) -> bool:
    spec = filters or {}
    title = role.get("title") or ""
    department = role.get("department") or ""
    blob = f"{title} {department}"
    exclude_keywords = spec.get("exclude_keywords") or []
    exclude_departments = spec.get("exclude_departments") or []
    if _keyword_hit(blob, exclude_keywords) or _keyword_hit(department, exclude_departments):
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


def seed_open_roles_pilot(conn) -> list[str]:
    """Upsert curated sources and mappings. Never touches catalog rows or updated_at."""
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")} if not _is_pg(conn) else None
    if tables is None:
        rows = conn.execute(
            "SELECT tablename FROM pg_catalog.pg_tables WHERE schemaname = 'public'"
        ).fetchall()
        tables = {r[0] for r in rows}
    needed = {"problems", "opportunity_sources", "problem_opportunity_sources"}
    if not needed <= tables:
        return []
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
            board = board_url_for(adapter, token)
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
                conn.execute(
                    "UPDATE opportunity_sources SET organization = ?, board_url = ?, enabled = 1 "
                    "WHERE id = ?",
                    (org["organization"], board, source_id),
                )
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
            else:
                conn.execute(
                    "UPDATE problem_opportunity_sources SET filters_json = ?, evidence_note = ?, enabled = 1 "
                    "WHERE id = ?",
                    (filters_json, org.get("evidence_note") or "", mapped[0]),
                )
    actions = []
    if inserted_sources:
        actions.append(f"seeded {inserted_sources} opportunity sources")
    if inserted_maps:
        actions.append(f"seeded {inserted_maps} problem opportunity mappings")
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
                    source["id"], job["external_id"], job["title"], source["organization"],
                    job.get("location") or "", job["url"], job.get("department") or "",
                    job.get("published_at"), now_s, now_s,
                ),
            )
        else:
            db.execute(
                "UPDATE opportunities SET title = ?, organization = ?, location = ?, url = ?, "
                "department = ?, published_at = ?, last_seen_at = ?, status = 'open' WHERE id = ?",
                (
                    job["title"], source["organization"], job.get("location") or "", job["url"],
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


def refresh_source(db, source, fetcher=None) -> None:
    now = _now()
    now_s = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        jobs = fetch_source_jobs(source["adapter"], source["token"], fetcher=fetcher)
        _store_snapshot(db, source, jobs, now_s)
        db.commit()
    except Exception as exc:
        db.rollback()
        db.execute(
            "UPDATE opportunity_sources SET last_error = ?, last_attempt_at = ?, refresh_lease_until = NULL "
            "WHERE id = ?",
            (str(exc)[:300], now_s, source["id"]),
        )
        db.commit()
        current_app.logger.warning("Open roles refresh failed for %s: %s", source["organization"], exc)


def refresh_sources_for_problem(db, problem_id: int, fetcher=None) -> None:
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
    timeout = _timeout()
    overall = min(4.0, timeout + 1.0)

    def _run(source):
        return source, fetch_source_jobs(source["adapter"], source["token"], fetcher=fetcher)

    results = {}
    errors = {}
    try:
        with ThreadPoolExecutor(max_workers=min(4, len(todo))) as pool:
            futures = {pool.submit(_run, source): source for source in todo}
            try:
                for future in as_completed(futures, timeout=overall):
                    source = futures[future]
                    try:
                        _, jobs = future.result()
                        results[source["id"]] = (source, jobs)
                    except Exception as exc:
                        errors[source["id"]] = (source, exc)
            except TimeoutError:
                for future, source in futures.items():
                    if source["id"] not in results and source["id"] not in errors:
                        errors[source["id"]] = (source, RuntimeError("fetch timed out"))
    except Exception as exc:
        for source in todo:
            errors[source["id"]] = (source, exc)

    now_s = _now().strftime("%Y-%m-%dT%H:%M:%SZ")
    for source_id, (source, jobs) in results.items():
        try:
            _store_snapshot(db, source, jobs, now_s)
            db.commit()
        except Exception as exc:
            db.rollback()
            errors[source_id] = (source, exc)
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
        current_app.logger.warning("Open roles refresh failed for %s: %s", source["organization"], exc)


def refresh_all_sources(db, fetcher=None) -> None:
    rows = db.execute("SELECT * FROM opportunity_sources WHERE enabled = 1").fetchall()
    for row in rows:
        refresh_source(db, row, fetcher=fetcher)


def _cache_usable(source, now: datetime | None = None) -> bool:
    age = _age_hours(source["last_success_at"], now)
    return age is not None and age <= CACHE_STALE_HOURS


def relevant_roles_for_problem(db, problem_id: int) -> dict:
    mappings = db.execute(
        "SELECT m.*, s.organization, s.adapter, s.token, s.board_url, s.last_success_at, s.last_error "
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
    ua = (request.headers.get("User-Agent") or "").strip()
    if not ua:
        return True
    lowered = ua.lower()
    if any(marker in lowered for marker in BOT_UA_MARKERS):
        return True
    purpose = " ".join(
        filter(None, [request.headers.get("Purpose"), request.headers.get("Sec-Purpose"), request.headers.get("X-Moz")])
    ).lower()
    return "prefetch" in purpose or "preview" in purpose


def maybe_record_pilot_page_view(problem) -> None:
    try:
        if not enabled() or problem is None:
            return
        slug = problem["slug"]
        if slug not in PILOT_SLUGS:
            return
        if request.method != "GET" or _is_bot_or_prefetch():
            return
        record_metric(get_db(), problem["id"], "page_view")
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
        "SELECT o.*, s.organization AS source_org FROM opportunities o "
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
    if row["status"] != "open":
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


@click.command("refresh-open-roles")
@with_appcontext
def refresh_open_roles_command():
    """Fetch every enabled Open roles board and store a fresh snapshot."""
    db = get_db()
    refresh_all_sources(db)
    click.echo("Open roles boards refreshed.")


def init_app(app) -> None:
    app.cli.add_command(refresh_open_roles_command)
