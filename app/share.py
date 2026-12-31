"""Growth share helpers: X intent URLs, visitor cookies, and problem endorsements.

Tweet text is built server-side so every Share on X / Post to X link stays
consistent and can be unit-tested. Visitor identity uses a signed HttpOnly
cookie hashed with the app secret; raw cookie values and IP addresses are
never stored.
"""
from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from urllib.parse import quote

from flask import current_app, g, request

from .cite import fetch_top_bottleneck
from .config import DEFAULT_SITE_URL
from .db import get_db, utcnow
from .seo import concise_summary, first_sentence, public_base_url

CANONICAL_ORIGIN = DEFAULT_SITE_URL
X_VIA = "@1000problemsai"
TWEET_TEXT_LIMIT = 220
VISITOR_COOKIE = "hpl_vid"
VISITOR_COOKIE_MAX_AGE = 365 * 24 * 60 * 60
_WS_RE = re.compile(r"\s+")


def canonical_origin() -> str:
    try:
        base = public_base_url()
    except RuntimeError:
        base = ""
    return (base or CANONICAL_ORIGIN).rstrip("/")


def canonical_problem_url(slug: str) -> str:
    clean = quote(str(slug or "").strip(), safe="-._~")
    return f"{canonical_origin()}/problems/{clean}"


def _clean_line(value: str | None) -> str:
    return _WS_RE.sub(" ", str(value or "")).strip()


def bottleneck_line(problem, bottleneck=None) -> str:
    """One-line bottleneck, summary, or first sentence for share text."""
    if bottleneck:
        title = _clean_line(bottleneck.get("title") if isinstance(bottleneck, dict) else bottleneck["title"])
        if title:
            return title
    description = ""
    try:
        description = problem["description"]
    except (KeyError, IndexError, TypeError):
        description = ""
    sentence = _clean_line(first_sentence(description).rstrip("."))
    if sentence:
        return sentence
    try:
        title = _clean_line(problem["title"])
    except (KeyError, IndexError, TypeError):
        title = ""
    return title or "an open bottleneck"


def share_tweet_text(problem, bottleneck=None) -> str:
    """``[Problem Title] — [one-line bottleneck] via @1000problemsai``.

    Truncated on a word boundary so ``len(text)`` stays well under 240
    characters, leaving room for X's 23-character t.co URL.
    """
    try:
        title = _clean_line(problem["title"])
    except (KeyError, IndexError, TypeError):
        title = ""
    title = title or "This problem"
    line = bottleneck_line(problem, bottleneck)
    suffix = f" via {X_VIA}"
    prefix = f"{title} — "
    budget = TWEET_TEXT_LIMIT - len(prefix) - len(suffix)
    if budget < 12:
        # Extremely long titles: keep the via-handle and shrink the title.
        title_budget = max(12, TWEET_TEXT_LIMIT - len(suffix) - 3)
        title = concise_summary(title, title_budget)
        prefix = f"{title} — "
        budget = max(8, TWEET_TEXT_LIMIT - len(prefix) - len(suffix))
    if len(line) > budget:
        line = concise_summary(line, budget)
    text = f"{prefix}{line}{suffix}"
    if len(text) > TWEET_TEXT_LIMIT:
        text = concise_summary(text, TWEET_TEXT_LIMIT)
        if X_VIA not in text:
            text = concise_summary(f"{title} via {X_VIA}", TWEET_TEXT_LIMIT)
    return text


def x_intent_url(problem, bottleneck=None) -> str:
    """Prefill URL for https://x.com/intent/tweet with canonical problem URL."""
    try:
        slug = problem["slug"] or problem["id"]
    except (KeyError, IndexError, TypeError):
        slug = ""
    text = share_tweet_text(problem, bottleneck)
    url = canonical_problem_url(slug)
    return (
        "https://x.com/intent/tweet?text="
        + quote(text, safe="")
        + "&url="
        + quote(url, safe="")
    )


def share_payload(problem, bottleneck=None) -> dict:
    try:
        slug = problem["slug"] or str(problem["id"])
    except (KeyError, IndexError, TypeError):
        slug = ""
    return {
        "text": share_tweet_text(problem, bottleneck),
        "url": canonical_problem_url(slug),
        "intent_url": x_intent_url(problem, bottleneck),
        "signup_next": f"/problems/{slug}",
    }


def _secret_bytes() -> bytes:
    key = current_app.config.get("SECRET_KEY") or ""
    if isinstance(key, bytes):
        return key
    return str(key).encode()


def hash_visitor_token(token: str) -> str:
    message = f"matters|{token}".encode()
    return hmac.new(_secret_bytes(), message, hashlib.sha256).hexdigest()[:32]


def fallback_visitor_token() -> str:
    ip = (request.remote_addr or "")[:128]
    ua = (request.headers.get("User-Agent") or "")[:300]
    return f"fallback|{ip}|{ua}"


def current_visitor_token() -> str:
    existing = getattr(g, "hpl_vid", None)
    if existing:
        return existing
    cookie = (request.cookies.get(VISITOR_COOKIE) or "").strip()
    if cookie and len(cookie) <= 128 and cookie.isascii() and all(ch.isalnum() or ch in "-_" for ch in cookie):
        g.hpl_vid = cookie
        g.hpl_vid_issued = False
        return cookie
    token = secrets.token_urlsafe(24)
    g.hpl_vid = token
    g.hpl_vid_issued = True
    return token


def current_visitor_hash() -> str:
    return hash_visitor_token(current_visitor_token())


def cookie_should_be_secure() -> bool:
    if current_app.config.get("PRODUCTION") or current_app.config.get("SESSION_COOKIE_SECURE"):
        return True
    scheme = (request.scheme or "").lower()
    if request.is_secure or scheme == "https":
        return True
    forwarded = (request.headers.get("X-Forwarded-Proto") or "").split(",")[0].strip().lower()
    return forwarded == "https"


def attach_visitor_cookie(response):
    token = getattr(g, "hpl_vid", None)
    issued = getattr(g, "hpl_vid_issued", False)
    if not token:
        return response
    if not issued and request.cookies.get(VISITOR_COOKIE) == token:
        return response
    response.set_cookie(
        VISITOR_COOKIE,
        token,
        max_age=VISITOR_COOKIE_MAX_AGE,
        httponly=True,
        samesite="Lax",
        secure=cookie_should_be_secure(),
        path="/",
    )
    return response


def endorsement_count(db, problem_id: int) -> int:
    row = db.execute(
        "SELECT COUNT(*) AS c FROM problem_endorsements WHERE problem_id = ?",
        (problem_id,),
    ).fetchone()
    return int(row[0] if row is not None else 0)


def visitor_has_endorsed(db, problem_id: int, visitor_hash: str) -> bool:
    row = db.execute(
        "SELECT 1 FROM problem_endorsements WHERE problem_id = ? AND visitor_hash = ?",
        (problem_id, visitor_hash),
    ).fetchone()
    return row is not None


def toggle_endorsement(db, problem_id: int, visitor_hash: str) -> bool:
    """Insert or delete the visitor's endorsement. Returns True when now marked."""
    if visitor_has_endorsed(db, problem_id, visitor_hash):
        db.execute(
            "DELETE FROM problem_endorsements WHERE problem_id = ? AND visitor_hash = ?",
            (problem_id, visitor_hash),
        )
        db.commit()
        return False
    db.execute(
        "INSERT OR IGNORE INTO problem_endorsements (problem_id, visitor_hash, created_at) "
        "VALUES (?, ?, ?)",
        (problem_id, visitor_hash, utcnow()),
    )
    db.commit()
    return True


def matters_label(marked: bool, count: int) -> str:
    if marked:
        base = "Marked · This matters to me"
    else:
        base = "This matters to me"
    if count >= 1:
        return f"{base} · {count}"
    return base


def problem_growth_context(problem, bottleneck=None) -> dict:
    db = get_db()
    visitor_hash = current_visitor_hash()
    count = endorsement_count(db, problem["id"])
    marked = visitor_has_endorsed(db, problem["id"], visitor_hash)
    if bottleneck is None:
        bottleneck = fetch_top_bottleneck(db, problem["id"])
    posted = (request.args.get("posted") or "").strip() == "1"
    matters_just = (request.args.get("matters") or "").strip() == "1"
    show_share = posted or (matters_just and marked)
    return {
        "matters_count": count,
        "matters_marked": marked,
        "matters_label": matters_label(marked, count),
        "x_share": share_payload(problem, bottleneck),
        "show_share_prompt": show_share,
        "posted_confirmation": posted,
    }


def init_app(app) -> None:
    @app.before_request
    def ensure_visitor_cookie():
        path = request.path or ""
        if path.startswith("/static/") or path in ("/health", "/favicon.ico"):
            return
        current_visitor_token()

    @app.after_request
    def set_visitor_cookie(response):
        try:
            return attach_visitor_cookie(response)
        except Exception:
            return response
