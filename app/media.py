"""Problem media helpers: URL validation, YouTube parsing, and media rows.

Media is stored as URLs only (no uploads). External URLs must be absolute
``http://`` or ``https://`` links with a host. Catalog photos may also use a
same-origin path ``/static/media/<safe-filename>``. YouTube links are embedded
through the privacy-enhanced ``youtube-nocookie.com`` player; other video links
are shown as link cards.
"""
from __future__ import annotations

import re
from urllib.parse import parse_qs, urlparse

MEDIA_TYPES = ("image", "video")
MAX_URL = 2000
MAX_CAPTION = 500

YOUTUBE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
LOCAL_MEDIA_RE = re.compile(r"^/static/media/[a-z0-9._-]+$")
_YOUTUBE_HOSTS = {
    "youtube.com", "www.youtube.com", "m.youtube.com",
    "youtube-nocookie.com", "www.youtube-nocookie.com",
}
_YOUTU_BE_HOSTS = {"youtu.be", "www.youtu.be"}
_PATH_PREFIXES = ("embed", "shorts", "live", "v")


def is_local_media_path(url: str | None) -> bool:
    """True for a same-origin catalog image path with a safe filename."""
    value = (url or "").strip()
    return bool(LOCAL_MEDIA_RE.match(value)) and ".." not in value


def validate_media_url(value: str | None) -> tuple[str | None, str | None]:
    """Return ``(url, error)``. Absolute http(s) URLs and local image paths pass.

    Local paths must match ``/static/media/<safe-filename>``. External URLs must
    be ``http://`` or ``https://`` with a host. Rejects ``javascript:``,
    ``data:``, protocol-relative URLs, path traversal, and anything containing
    whitespace, control characters, quotes or angle brackets.
    """
    url = (value or "").strip()
    if not url:
        return None, "Enter an image or video URL."
    if len(url) > MAX_URL:
        return None, f"URL must be {MAX_URL} characters or fewer."
    if any(ch.isspace() or ord(ch) < 0x20 or ord(ch) == 0x7F for ch in url) or any(
        ch in url for ch in '<>"\'`'
    ):
        return None, "URL contains characters that are not allowed."
    if "\\" in url:
        return None, "URL contains characters that are not allowed."
    if url.startswith("/"):
        if is_local_media_path(url):
            return url, None
        return None, "Local media must be a /static/media/<filename> path."
    try:
        parsed = urlparse(url)
        host = parsed.hostname
    except ValueError:
        return None, "Enter a valid http:// or https:// URL."
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc or not host:
        return None, "URL must start with http:// or https://."
    return url, None


def youtube_id(url: str | None) -> str | None:
    """Extract an 11-character YouTube video id, or return None."""
    url = (url or "").strip()
    if not url:
        return None
    candidate_url = url if "://" in url else "https://" + url.lstrip("/")
    try:
        parsed = urlparse(candidate_url)
        host = (parsed.hostname or "").lower()
    except ValueError:
        return None
    if parsed.scheme.lower() not in ("http", "https"):
        return None
    segments = [s for s in parsed.path.split("/") if s]
    candidate = None
    if host in _YOUTU_BE_HOSTS:
        if segments:
            candidate = segments[0]
    elif host in _YOUTUBE_HOSTS:
        if segments and segments[0] == "watch":
            values = parse_qs(parsed.query).get("v") or []
            candidate = values[0] if values else None
        elif len(segments) >= 2 and segments[0] in _PATH_PREFIXES:
            candidate = segments[1]
        elif not segments:
            values = parse_qs(parsed.query).get("v") or []
            candidate = values[0] if values else None
    if candidate and YOUTUBE_ID_RE.match(candidate):
        return candidate
    return None


def youtube_embed_url(video_id: str) -> str:
    return f"https://www.youtube-nocookie.com/embed/{video_id}"


def youtube_thumbnail_url(video_id: str) -> str:
    return f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg"


def describe_media(row) -> dict:
    """Turn a problem_media row into a dict ready for templates."""
    url, err = validate_media_url(row["url"])
    media_type = row["media_type"] if row["media_type"] in MEDIA_TYPES else "image"
    item = {
        "id": row["id"],
        "problem_id": row["problem_id"],
        "media_type": media_type,
        "url": url,  # None if a stored URL is not safe to render
        "caption": (row["caption"] or "").strip(),
        "display_order": row["display_order"],
        "youtube_id": None,
        "embed_url": None,
        "thumbnail_url": None,
        "host": "",
    }
    if url:
        try:
            item["host"] = (urlparse(url).hostname or "").lower()
        except ValueError:
            item["host"] = ""
        if media_type == "image":
            item["thumbnail_url"] = url
        else:
            vid = youtube_id(url)
            if vid:
                item["youtube_id"] = vid
                item["embed_url"] = youtube_embed_url(vid)
                item["thumbnail_url"] = youtube_thumbnail_url(vid)
    if media_type == "image":
        item["kind"] = "image"
    elif item["youtube_id"]:
        item["kind"] = "youtube"
    else:
        item["kind"] = "video_link"
    return item


def fetch_media(db, problem_id: int) -> list[dict]:
    rows = db.execute(
        "SELECT * FROM problem_media WHERE problem_id = ? ORDER BY display_order, id",
        (problem_id,),
    ).fetchall()
    return [describe_media(r) for r in rows]


def card_media_fields(image_count, video_count, image_url, youtube_url) -> dict:
    """Thumbnail + counts for a catalog card."""
    thumbnail, is_video = None, False
    if image_url:
        safe, _ = validate_media_url(image_url)
        thumbnail = safe
    if not thumbnail and youtube_url:
        vid = youtube_id(youtube_url)
        if vid:
            thumbnail, is_video = youtube_thumbnail_url(vid), True
    return {
        "image_count": int(image_count or 0),
        "video_count": int(video_count or 0),
        "thumbnail_url": thumbnail,
        "thumbnail_is_video": is_video,
    }


# Catalog list query fragments (correlated subqueries; portable SQLite/Postgres).
LIST_MEDIA_COLUMNS = """
    (SELECT COUNT(*) FROM problem_media pm WHERE pm.problem_id = p.id AND pm.media_type = 'image') AS image_count,
    (SELECT COUNT(*) FROM problem_media pm WHERE pm.problem_id = p.id AND pm.media_type = 'video') AS video_count,
    (SELECT pm.url FROM problem_media pm WHERE pm.problem_id = p.id AND pm.media_type = 'image'
        ORDER BY pm.display_order, pm.id LIMIT 1) AS primary_image_url,
    (SELECT pm.url FROM problem_media pm WHERE pm.problem_id = p.id AND pm.media_type = 'video'
        AND (pm.url LIKE '%youtube.com/%' OR pm.url LIKE '%youtu.be/%' OR pm.url LIKE '%youtube-nocookie.com/%')
        ORDER BY pm.display_order, pm.id LIMIT 1) AS primary_youtube_url
"""


def add_media(db, problem_id: int, media_type: str, url: str, caption: str = "", now: str | None = None) -> int:
    """Insert one media row at the end of the problem's media list."""
    from .db import utcnow

    row = db.execute(
        "SELECT COALESCE(MAX(display_order), -1) FROM problem_media WHERE problem_id = ?", (problem_id,)
    ).fetchone()
    order = int(row[0]) + 1
    cur = db.execute(
        "INSERT INTO problem_media (problem_id, media_type, url, caption, display_order, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (problem_id, media_type, url, caption or "", order, now or utcnow()),
    )
    return cur.lastrowid


def normalize_seed_media(problem: dict) -> list[dict]:
    """Collect media from a seed problem dict.

    Accepts ``"media": [{"media_type"|"type": "image"|"video", "url": ..., "caption": ...}]``
    and flat ``"image_url"``, ``"video_url"`` and ``"youtube_url"`` (a string or a list
    of strings). Invalid URLs and unknown types are skipped. Each URL is kept once
    per problem, so a problem that carries both ``media`` and the flat fields does
    not produce duplicate rows.
    """
    entries: list[dict] = []

    def push(media_type, url, caption=""):
        media_type = str(media_type or "").strip().lower()
        if media_type in ("photo", "img", "picture"):
            media_type = "image"
        if media_type not in MEDIA_TYPES:
            return
        safe, err = validate_media_url(url if isinstance(url, str) else None)
        if err or not safe:
            return
        caption = str(caption or "").strip()[:MAX_CAPTION]
        if any(e["url"] == safe for e in entries):
            return
        entries.append({"media_type": media_type, "url": safe, "caption": caption})

    media = problem.get("media") or []
    if isinstance(media, dict):
        media = [media]
    for m in media:
        if isinstance(m, str):
            push("video" if youtube_id(m) else "image", m)
        elif isinstance(m, dict):
            push(m.get("media_type") or m.get("type"), m.get("url"), m.get("caption"))

    for key, media_type in (("image_url", "image"), ("video_url", "video"), ("youtube_url", "video")):
        value = problem.get(key)
        if not value:
            continue
        values = value if isinstance(value, (list, tuple)) else [value]
        for v in values:
            if isinstance(v, dict):
                push(media_type, v.get("url"), v.get("caption"))
            else:
                push(media_type, v)
    return entries


def insert_seed_media(conn, problem_id: int, problem: dict, now: str | None = None) -> int:
    """Insert normalized seed media for a problem, skipping URLs it already has."""
    from .db import utcnow

    entries = normalize_seed_media(problem)
    if not entries:
        return 0
    existing = {
        r[0]
        for r in conn.execute(
            "SELECT url FROM problem_media WHERE problem_id = ?", (problem_id,)
        ).fetchall()
    }
    inserted = 0
    for e in entries:
        if e["url"] in existing:
            continue
        add_media(conn, problem_id, e["media_type"], e["url"], e["caption"], now or utcnow())
        existing.add(e["url"])
        inserted += 1
    return inserted


def load_problem_file(path) -> list[dict]:
    """Read a JSON problem file: a top-level list, or {"problems": [...]}."""
    import json
    from pathlib import Path

    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("problems")
    if not isinstance(data, list):
        raise ValueError("Expected a JSON array of problems, or an object with a 'problems' array.")
    return data


def import_problems(conn, problems: list, update_existing: bool = False) -> dict:
    """Idempotently import problem dicts, their research notes, and their media.

    Problems are matched by slug, then by title (case-insensitive). Existing
    problems are left unchanged unless ``update_existing`` is true, in which case
    description, domain, status, priority, stage and progress are refreshed from
    the file. Research notes are added only when the problem has no research notes yet. Media from ``media``, ``image_url``, ``video_url`` and ``youtube_url``
    is added when the problem does not already have that URL. Nothing is deleted.
    """
    from .db import (
        NOTE_TYPES, PRIORITIES, PROGRESS_FOR_STATUS, STAGE_FOR_STATUS, STAGES, STATUSES,
        slugify, unique_slug, utcnow,
    )

    report = {"created": 0, "updated": 0, "unchanged": 0, "notes_added": 0, "media_added": 0, "skipped": 0}
    now = utcnow()

    def find(slug, title):
        row = None
        if slug:
            row = conn.execute("SELECT * FROM problems WHERE slug = ?", (slug,)).fetchone()
        if row is None and title:
            row = conn.execute(
                "SELECT * FROM problems WHERE LOWER(TRIM(title)) = ?", (title.strip().lower(),)
            ).fetchone()
        return row

    for p in problems:
        if not isinstance(p, dict) or not str(p.get("title") or "").strip():
            report["skipped"] += 1
            continue
        title = str(p["title"]).strip()
        slug = str(p.get("slug") or "").strip().lower() or None
        status = p.get("status") if p.get("status") in STATUSES else "Open"
        priority = p.get("priority") if p.get("priority") in PRIORITIES else "Medium"
        stage = p.get("stage") if p.get("stage") in STAGES else STAGE_FOR_STATUS.get(status, "Exploring")
        try:
            progress = int(p["progress"]) if p.get("progress") is not None else PROGRESS_FOR_STATUS.get(status, 0)
        except (TypeError, ValueError):
            progress = PROGRESS_FOR_STATUS.get(status, 0)
        progress = max(0, min(100, progress))
        domain = str(p.get("domain") or "").strip() or "General"
        description = str(p.get("description") or "").strip()

        row = find(slug, title)
        if row is None:
            if slug and conn.execute("SELECT 1 FROM problems WHERE slug = ?", (slug,)).fetchone():
                slug = unique_slug(conn, slug)
            if not slug:
                slug = unique_slug(conn, title)
            elif slug != slugify(slug):
                slug = unique_slug(conn, slug)
            cur = conn.execute(
                "INSERT INTO problems (slug, title, description, domain, status, priority, stage, progress, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (slug, title, description, domain, status, priority, stage, progress, now, now),
            )
            problem_id = cur.lastrowid
            report["created"] += 1
        else:
            problem_id = row["id"]
            if update_existing:
                conn.execute(
                    "UPDATE problems SET description = ?, domain = ?, status = ?, priority = ?, stage = ?, "
                    "progress = ?, updated_at = ? WHERE id = ?",
                    (description, domain, status, priority, stage, progress, now, problem_id),
                )
                report["updated"] += 1
            else:
                report["unchanged"] += 1

        existing_note_rows = conn.execute(
            "SELECT title, content FROM research_notes WHERE problem_id = ?", (problem_id,)
        ).fetchall()
        # A problem that already has notes keeps them: catalog seeds may split the
        # same existing work into differently titled notes, and re-importing must
        # not add a second copy. Notes are only filled in when there are none.
        skip_notes = row is not None and len(existing_note_rows) > 0
        existing_notes = {(r[0] or "").strip().lower() for r in existing_note_rows}
        for n in ([] if skip_notes else (p.get("research_notes") or [])):
            if not isinstance(n, dict):
                continue
            note_title = str(n.get("title") or "").strip()
            if not note_title or note_title.lower() in existing_notes:
                continue
            note_type = n.get("note_type") if n.get("note_type") in NOTE_TYPES else "Research Note"
            source, _ = validate_media_url(n.get("source_url")) if n.get("source_url") else (None, None)
            conn.execute(
                "INSERT INTO research_notes (problem_id, title, note_type, content, source_url, author, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (problem_id, note_title, note_type, str(n.get("content") or ""), source, n.get("author"), now, now),
            )
            existing_notes.add(note_title.lower())
            report["notes_added"] += 1

        report["media_added"] += insert_seed_media(conn, problem_id, p, now)

    return report
