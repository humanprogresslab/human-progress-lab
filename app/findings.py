"""Finding of the day: load dated JSON files, show the current finding, signup, redirects."""
from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

from flask import (
    Blueprint, abort, current_app, flash, redirect, render_template, request, url_for,
)

from .auth import EMAIL_RE, normalize_email
from .db import IntegrityError, get_db, utcnow
from .metrics import BOT_UA_MARKERS, utc_day
from .rate_limit import enforce_rate_limit

bp = Blueprint("findings", __name__)

FINDING_FIELDS = (
    "headline",
    "context",
    "caveat",
    "source_name",
    "source_url",
    "date",
    "problem_slug",
)
HEADLINE_MAX = 120
CONTEXT_MAX = 400
CAVEAT_MAX = 500
SOURCE_NAME_MAX = 200
SOURCE_URL_MAX = 2000
SLUG_MAX = 200
SIGNUP_SOURCE = "finding_of_the_day"
CONSENT_VERSION = "finding-of-the-day-v1"
SUBSTACK_SUBSCRIBE = "https://humanprogresslab.substack.com"
METRIC_EVENTS = (
    "homepage_view",
    "source_click",
    "problem_click",
    "signup",
    "substack_click",
)
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
FILENAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})\.json$")
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
DOI_RE = re.compile(r"^10\.\d{4,9}/[-._;()/:A-Za-z0-9]+$")
ART_FALLBACK = timezone(timedelta(hours=-3), name="ART")


def art_zone():
    """America/Buenos_Aires, with a fixed UTC-3 fallback when tzdata is missing."""
    try:
        from zoneinfo import ZoneInfo

        return ZoneInfo("America/Buenos_Aires")
    except Exception:
        return ART_FALLBACK


def art_today(when: datetime | None = None) -> date:
    moment = when or datetime.now(timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(art_zone()).date()


def findings_dir() -> Path:
    configured = current_app.config.get("FINDINGS_DIR")
    if configured:
        return Path(configured)
    from .config import BASE_DIR

    return BASE_DIR / "data" / "findings"


def parse_doi(value: str | None) -> str | None:
    raw = (value or "").strip()
    if not raw:
        return None
    lowered = raw.lower()
    if lowered.startswith("doi:"):
        raw = raw[4:].strip()
    elif lowered.startswith("https://doi.org/"):
        raw = raw[16:]
    elif lowered.startswith("http://doi.org/"):
        raw = raw[15:]
    elif lowered.startswith("https://dx.doi.org/"):
        raw = raw[19:]
    elif lowered.startswith("http://dx.doi.org/"):
        raw = raw[18:]
    if DOI_RE.match(raw):
        return raw
    return None


def public_source_url(value: str | None) -> str | None:
    """Return the URL a visitor should open. DOIs become https://doi.org/..."""
    raw = (value or "").strip()
    if not raw or len(raw) > SOURCE_URL_MAX:
        return None
    doi = parse_doi(raw)
    host = ""
    try:
        host = (urlsplit(raw).hostname or "").lower()
    except ValueError:
        host = ""
    if doi and (
        not raw.lower().startswith(("http://", "https://"))
        or host in {"doi.org", "dx.doi.org"}
    ):
        return f"https://doi.org/{doi}"
    try:
        parts = urlsplit(raw)
    except ValueError:
        return None
    if parts.scheme.lower() not in ("http", "https") or not parts.hostname:
        return None
    if parts.username or parts.password:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in raw):
        return None
    try:
        raw.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return raw


def _reject_unsafe_text(value: str, field: str) -> None:
    if "\x00" in value:
        raise ValueError(f"{field} contains a NUL character")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError(f"{field} contains an unpaired surrogate") from exc


def _plain_text(value, field: str, *, max_len: int, allow_empty: bool = False) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a string")
    _reject_unsafe_text(value, field)
    text = value.strip()
    if not text and not allow_empty:
        raise ValueError(f"{field} is required")
    if len(text) > max_len:
        raise ValueError(f"{field} is longer than {max_len} characters")
    if "\n" in text or "\r" in text:
        raise ValueError(f"{field} must be a single line")
    if "<" in text or ">" in text:
        raise ValueError(f"{field} must be plain text")
    return text


def validate_finding(payload, filename: str) -> dict:
    """Return a cleaned finding dict or raise ValueError."""
    match = FILENAME_RE.match(filename)
    if not match:
        raise ValueError("filename must be YYYY-MM-DD.json")
    file_date = match.group(1)
    if not isinstance(payload, dict):
        raise ValueError("finding must be a JSON object")
    keys = tuple(payload.keys())
    if set(keys) != set(FINDING_FIELDS) or len(keys) != len(FINDING_FIELDS):
        raise ValueError("finding must contain exactly the documented fields")
    headline = _plain_text(payload.get("headline"), "headline", max_len=HEADLINE_MAX)
    context = _plain_text(payload.get("context"), "context", max_len=CONTEXT_MAX)
    caveat = _plain_text(payload.get("caveat"), "caveat", max_len=CAVEAT_MAX)
    source_name = _plain_text(payload.get("source_name"), "source_name", max_len=SOURCE_NAME_MAX)
    source_url = payload.get("source_url")
    if not isinstance(source_url, str):
        raise ValueError("source_url must be a string")
    _reject_unsafe_text(source_url, "source_url")
    source_url = source_url.strip()
    if not public_source_url(source_url):
        raise ValueError("source_url must be an http(s) URL or a DOI")
    finding_date = payload.get("date")
    if not isinstance(finding_date, str):
        raise ValueError("date must be YYYY-MM-DD")
    _reject_unsafe_text(finding_date, "date")
    if not DATE_RE.match(finding_date):
        raise ValueError("date must be YYYY-MM-DD")
    try:
        datetime.strptime(finding_date, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError("date must be a real calendar day") from exc
    if finding_date != file_date:
        raise ValueError("date must match the filename")
    slug = payload.get("problem_slug")
    if not isinstance(slug, str):
        raise ValueError("problem_slug must be a string")
    _reject_unsafe_text(slug, "problem_slug")
    slug = slug.strip()
    if not slug or len(slug) > SLUG_MAX or not SLUG_RE.match(slug):
        raise ValueError("problem_slug must be a catalog slug")
    return {
        "headline": headline,
        "context": context,
        "caveat": caveat,
        "source_name": source_name,
        "source_url": source_url,
        "date": finding_date,
        "problem_slug": slug,
    }


def _row_matches(row, finding: dict) -> bool:
    return all(str(row[key] or "") == str(finding[key] or "") for key in FINDING_FIELDS)


def _read_finding_file(path: Path) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return validate_finding(payload, path.name)


def load_findings(conn, directory: str | Path | None = None) -> list[str]:
    """Upsert valid finding files keyed by date. Files are the source of truth."""
    tables = _table_names(conn)
    if "findings" not in tables:
        return []
    root = Path(directory) if directory is not None else findings_dir()
    logger = current_app.logger
    inserted = 0
    updated = 0
    valid_dates: set[str] = set()
    paths = sorted(root.glob("*.json")) if root.is_dir() else []
    for path in paths:
        try:
            finding = _read_finding_file(path)
        except Exception as exc:
            logger.warning("Skipping invalid finding file %s: %s", path.name, exc)
            continue
        valid_dates.add(finding["date"])
        try:
            existing = conn.execute(
                "SELECT headline, context, caveat, source_name, source_url, date, problem_slug "
                "FROM findings WHERE date = ?",
                (finding["date"],),
            ).fetchone()
            if existing is not None and _row_matches(existing, finding):
                continue
            now = utcnow()
            conn.execute(
                "INSERT INTO findings (date, headline, context, caveat, source_name, source_url, "
                "problem_slug, loaded_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(date) DO UPDATE SET headline = excluded.headline, "
                "context = excluded.context, caveat = excluded.caveat, "
                "source_name = excluded.source_name, source_url = excluded.source_url, "
                "problem_slug = excluded.problem_slug, loaded_at = excluded.loaded_at",
                (
                    finding["date"],
                    finding["headline"],
                    finding["context"],
                    finding["caveat"],
                    finding["source_name"],
                    finding["source_url"],
                    finding["problem_slug"],
                    now,
                ),
            )
            if existing is None:
                inserted += 1
            else:
                updated += 1
        except Exception as exc:
            logger.warning("Skipping invalid finding file %s: %s", path.name, exc)
    removed = 0
    existing_dates = [
        row[0] for row in conn.execute("SELECT date FROM findings").fetchall()
    ]
    for finding_date in existing_dates:
        if finding_date not in valid_dates:
            conn.execute("DELETE FROM findings WHERE date = ?", (finding_date,))
            removed += 1
    actions = []
    if inserted:
        actions.append(f"loaded {inserted} finding{'s' if inserted != 1 else ''}")
    if updated:
        actions.append(f"updated {updated} finding{'s' if updated != 1 else ''}")
    if removed:
        actions.append(f"removed {removed} finding{'s' if removed != 1 else ''}")
    return actions


def _table_names(conn) -> set[str]:
    try:
        if conn.__class__.__name__ == "PgConnection":
            rows = conn.execute(
                "SELECT tablename FROM pg_catalog.pg_tables WHERE schemaname = 'public'"
            ).fetchall()
            return {r[0] for r in rows}
        return {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    except Exception:
        return set()


def current_finding(db, today: date | None = None) -> dict | None:
    """Newest finding with date <= today in America/Buenos_Aires."""
    if "findings" not in _table_names(db):
        return None
    day = (today or art_today()).isoformat()
    row = db.execute(
        "SELECT date, headline, context, caveat, source_name, source_url, problem_slug "
        "FROM findings WHERE date <= ? ORDER BY date DESC LIMIT 1",
        (day,),
    ).fetchone()
    if row is None:
        return None
    finding = {key: row[key] for key in FINDING_FIELDS}
    finding["source_href"] = public_source_url(finding["source_url"])
    problem = None
    if finding["problem_slug"]:
        problem = db.execute(
            "SELECT slug, title FROM problems WHERE slug = ?",
            (finding["problem_slug"],),
        ).fetchone()
    finding["problem_title"] = problem["title"] if problem is not None else None
    finding["problem_slug_known"] = problem is not None
    return finding


def homepage_finding_context() -> dict:
    empty = {"finding": None}
    try:
        finding = current_finding(get_db())
    except Exception as exc:
        current_app.logger.warning("Finding of the day lookup failed: %s", exc)
        return empty
    if finding is None or not finding.get("source_href"):
        return empty
    maybe_record_homepage_view()
    finding["signup_action"] = url_for("findings.subscribe")
    finding["source_track_url"] = url_for("findings.go_source", finding_date=finding["date"])
    if finding["problem_slug_known"]:
        finding["problem_track_url"] = url_for("findings.go_problem", finding_date=finding["date"])
    else:
        finding["problem_track_url"] = None
    return {"finding": finding}


def record_metric(db, event: str) -> None:
    if event not in METRIC_EVENTS:
        return
    day = utc_day()
    db.execute(
        "INSERT INTO finding_metrics (day, event, count) VALUES (?, ?, 1) "
        "ON CONFLICT(day, event) DO UPDATE SET count = finding_metrics.count + 1",
        (day, event),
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


def maybe_record_homepage_view() -> None:
    try:
        if request.method != "GET" or _is_bot_or_prefetch():
            return
        record_metric(get_db(), "homepage_view")
    except Exception as exc:
        try:
            get_db().rollback()
        except Exception:
            pass
        current_app.logger.warning("Finding of the day view log failed: %s", exc)


def collect_finding_metrics(db) -> dict:
    totals = {event: 0 for event in METRIC_EVENTS}
    try:
        rows = db.execute(
            "SELECT event, SUM(count) AS c FROM finding_metrics GROUP BY event"
        ).fetchall()
    except Exception:
        rows = []
    for row in rows:
        if row["event"] in METRIC_EVENTS:
            totals[row["event"]] = int(row["c"] or 0)
    return {
        "homepage_views": totals["homepage_view"],
        "source_clicks": totals["source_click"],
        "problem_clicks": totals["problem_click"],
        "signups": totals["signup"],
        "substack_clicks": totals["substack_click"],
    }


def _finding_or_404(finding_date: str):
    if not DATE_RE.match(finding_date or ""):
        abort(404)
    if finding_date > art_today().isoformat():
        abort(404)
    db = get_db()
    row = db.execute(
        "SELECT date, headline, context, caveat, source_name, source_url, problem_slug "
        "FROM findings WHERE date = ?",
        (finding_date,),
    ).fetchone()
    if row is None:
        abort(404)
    return row


def _safe_redirect(target: str, event: str):
    if request.method != "HEAD" and not _is_bot_or_prefetch():
        try:
            record_metric(get_db(), event)
        except Exception as exc:
            try:
                get_db().rollback()
            except Exception:
                pass
            current_app.logger.warning("Finding of the day click log failed: %s", exc)
    response = redirect(target, code=302)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@bp.post("/finding/subscribe")
def subscribe():
    dest = url_for("main.index")
    finding = current_finding(get_db())
    if finding is None:
        return redirect(dest)
    if (request.form.get("contact_website") or "").strip():
        return redirect(url_for("findings.thanks"), code=303)
    if _is_bot_or_prefetch():
        return redirect(url_for("findings.thanks"), code=303)
    limited = enforce_rate_limit("finding_signup")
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
            "INSERT INTO finding_subscriptions "
            "(email, source, consent_version, created_at) VALUES (?, ?, ?, ?)",
            (email, SIGNUP_SOURCE, CONSENT_VERSION, utcnow()),
        )
        db.commit()
        created = True
    except IntegrityError:
        db.rollback()
    if created:
        try:
            record_metric(db, "signup")
        except Exception:
            db.rollback()
    return redirect(url_for("findings.thanks"), code=303)


@bp.get("/finding/thanks")
def thanks():
    return render_template(
        "finding_thanks.html",
        substack_url=url_for("findings.go_substack"),
        substack_home=SUBSTACK_SUBSCRIBE,
    )


@bp.get("/go/finding/<finding_date>")
def go_source(finding_date):
    row = _finding_or_404(finding_date)
    target = public_source_url(row["source_url"])
    if not target:
        abort(404)
    # Query parameters such as ?url= are ignored. The redirect uses only the stored URL.
    return _safe_redirect(target, "source_click")


@bp.get("/go/finding/<finding_date>/problem")
def go_problem(finding_date):
    row = _finding_or_404(finding_date)
    slug = (row["problem_slug"] or "").strip()
    problem = get_db().execute("SELECT slug FROM problems WHERE slug = ?", (slug,)).fetchone()
    if problem is None:
        abort(404)
    return _safe_redirect(url_for("main.problem_detail", problem_ref=problem["slug"]), "problem_click")


@bp.get("/go/finding/substack")
def go_substack():
    if request.method != "HEAD" and not _is_bot_or_prefetch():
        try:
            record_metric(get_db(), "substack_click")
        except Exception as exc:
            try:
                get_db().rollback()
            except Exception:
                pass
            current_app.logger.warning("Finding of the day Substack click log failed: %s", exc)
    response = redirect(SUBSTACK_SUBSCRIBE, code=302)
    response.headers["Cache-Control"] = "no-store"
    return response
