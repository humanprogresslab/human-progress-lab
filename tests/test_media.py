"""Problem media: YouTube parsing, URL validation, attach/remove, display, seed format."""
import sqlite3

import pytest

from werkzeug.security import generate_password_hash

from app import create_app
from app.config import TestConfig
from app.db import connect
from app.media import (
    normalize_seed_media, validate_media_url, youtube_id,
)
from conftest import query

YT = "dQw4w9WgXcQ"
IMG = "https://example.com/photos/problem.jpg"


def _token_login(client):
    pass


def sign_in(client, handle="curator"):
    client.post("/signup", data={
        "email": f"{handle}@example.org", "handle": handle, "display_name": handle.title(),
        "role_type": "researcher", "password": "password123", "password_confirm": "password123",
    })
    with client.session_transaction() as sess:
        if not sess.get("user_id"):
            client.post("/login", data={"email": handle, "password": "password123"})


def make_problem(client, title="Media test problem"):
    sign_in(client)
    r = client.post("/problems", data={"title": title, "description": "Why it matters."})
    assert r.status_code in (302, 303)
    return int(r.headers["Location"].rstrip("/").split("/")[-1])


# ------------------------------------------------------------ YouTube parsing

@pytest.mark.parametrize("url", [
    f"https://www.youtube.com/watch?v={YT}",
    f"https://youtube.com/watch?v={YT}&t=30s",
    f"http://m.youtube.com/watch?v={YT}",
    f"https://youtu.be/{YT}",
    f"https://youtu.be/{YT}?si=abc",
    f"https://www.youtube.com/embed/{YT}",
    f"https://www.youtube-nocookie.com/embed/{YT}",
    f"https://www.youtube.com/shorts/{YT}",
])
def test_youtube_id_formats(url):
    assert youtube_id(url) == YT


@pytest.mark.parametrize("url", [
    "https://www.youtube.com/watch?v=short",
    "https://www.youtube.com/watch?v=waytoolongvideoid",
    "https://youtu.be/bad!idchars",
    "https://www.youtube.com/watch?v=",
    "https://vimeo.com/12345678901",
    "https://example.com/watch?v=dQw4w9WgXcQ",
    "https://notyoutube.com/watch?v=dQw4w9WgXcQ",
    "https://youtube.com.evil.example/watch?v=dQw4w9WgXcQ",
    "",
    None,
])
def test_youtube_id_rejects_invalid(url):
    assert youtube_id(url) is None


# ------------------------------------------------------------ URL validation

@pytest.mark.parametrize("url", [
    "https://example.com/a.png",
    "http://example.com/video",
    "HTTPS://Example.com/A.JPG",
    "/static/media/bridge-inspection.jpg",
    "/static/media/diabetic-retinopathy-fundus.png",
])
def test_valid_media_urls(url):
    safe, err = validate_media_url(url)
    assert err is None and safe == url


@pytest.mark.parametrize("url", [
    "javascript:alert(1)",
    "JAVASCRIPT:alert(1)",
    "data:image/png;base64,AAAA",
    "/static/local.png",
    "/static/media/../style.css",
    "/static/media/Bridge-Inspection.jpg",
    "/static/media/foo/bar.jpg",
    "//example.com/a.png",
    "example.com/a.png",
    "ftp://example.com/a.png",
    "https://",
    "https://example.com/a b.png",
    "https://example.com/\"onerror=alert(1)",
    "",
])
def test_invalid_media_urls(url):
    safe, err = validate_media_url(url)
    assert safe is None and err


# ------------------------------------------------------------ seed format

def test_seed_media_list_and_type_alias():
    entries = normalize_seed_media({
        "media": [
            {"media_type": "image", "url": IMG, "caption": "A photo"},
            {"type": "video", "url": f"https://youtu.be/{YT}"},
            {"type": "image", "url": "javascript:alert(1)"},
            {"type": "audio", "url": "https://example.com/a.mp3"},
        ]
    })
    assert [(e["media_type"], e["url"]) for e in entries] == [
        ("image", IMG), ("video", f"https://youtu.be/{YT}"),
    ]
    assert entries[0]["caption"] == "A photo"


def test_seed_flat_shorthand_and_duplicates():
    entries = normalize_seed_media({
        "image_url": IMG,
        "video_url": [f"https://www.youtube.com/watch?v={YT}", "https://vimeo.com/76979871"],
        "media": [{"media_type": "image", "url": IMG}],
    })
    assert [(e["media_type"], e["url"]) for e in entries] == [
        ("image", IMG),
        ("video", f"https://www.youtube.com/watch?v={YT}"),
        ("video", "https://vimeo.com/76979871"),
    ]


def test_seed_loader_inserts_media_once(db_path, monkeypatch):
    from app import db as dbmod
    from app import seed_data

    problem = dict(seed_data.SAMPLE_PROBLEMS[0])
    problem["media"] = [{"type": "video", "url": f"https://youtu.be/{YT}", "caption": "Explainer"}]
    problem["image_url"] = IMG
    monkeypatch.setattr(seed_data, "SAMPLE_PROBLEMS", [problem] + list(seed_data.SAMPLE_PROBLEMS[1:]))

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    # Only the sample problem's own media (the expanded catalog has its own media backfill).
    sample_only = ("SELECT pm.media_type, pm.url, pm.caption, pm.display_order FROM problem_media pm "
                   "JOIN problems p ON p.id = pm.problem_id WHERE p.title = ? ORDER BY pm.display_order, pm.id")
    sample_title = problem["title"]
    rows = query(db_path, sample_only, (sample_title,))
    assert [(r["media_type"], r["url"]) for r in rows] == [
        ("video", f"https://youtu.be/{YT}"),
        ("image", IMG),
        ("image", "/static/media/antibiotic-susceptibility-test.jpg"),
        ("video", "https://www.youtube.com/watch?v=0LMGQWBdPsI"),
    ]
    assert rows[0]["caption"] == "Explainer"
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = 'seed_media_v1'")[0][0] == "done"

    # Restarting does not duplicate media, and a removed item is not brought back.
    conn = sqlite3.connect(db_path)
    conn.execute(
        "DELETE FROM problem_media WHERE url = ? AND problem_id = "
        "(SELECT id FROM problems WHERE title = ?)",
        (IMG, sample_title),
    )
    conn.commit()
    conn.close()
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    rows = query(db_path, sample_only, (sample_title,))
    assert [r["url"] for r in rows] == [
        f"https://youtu.be/{YT}",
        "/static/media/antibiotic-susceptibility-test.jpg",
        "https://www.youtube.com/watch?v=0LMGQWBdPsI",
    ]
    assert app is not None and dbmod is not None


def test_seed_without_media_leaves_marker_unset(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    # SAMPLE_PROBLEMS still declare no media, so seed_media_v1 stays unset.
    # The six original problems receive images and videos from the later
    # backfill_missing_problem_media_v1 step.
    from app.seed_data import SAMPLE_PROBLEMS

    titles = [p["title"] for p in SAMPLE_PROBLEMS]
    marks = ",".join("?" for _ in titles)
    sample_media = query(
        db_path,
        f"SELECT COUNT(*) FROM problem_media WHERE problem_id IN (SELECT id FROM problems WHERE title IN ({marks}))",
        tuple(titles),
    )
    assert sample_media[0][0] == 12
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = 'seed_media_v1'") == []
    assert query(
        db_path, "SELECT value FROM schema_meta WHERE key = 'backfill_missing_problem_media_v1'"
    )[0][0] == "done"


def test_migration_adds_media_table_and_keeps_data(client, db_path):
    before = query(db_path, "SELECT COUNT(*) FROM problems")[0][0]
    cols = {r[1] for r in query(db_path, "PRAGMA table_info(problem_media)")}
    assert {"id", "problem_id", "media_type", "url", "caption", "display_order", "created_at"} <= cols
    create_app(TestConfig, DATABASE=str(db_path))
    assert query(db_path, "SELECT COUNT(*) FROM problems")[0][0] == before
    idx = query(db_path, "SELECT name FROM sqlite_master WHERE type='index' AND name='idx_problem_media_order'")
    assert idx


# ------------------------------------------------------------ attach / remove / display

def test_add_and_delete_media_and_render(client, db_path):
    pid = make_problem(client)
    r = client.post(f"/problems/{pid}/media", data={
        "media_type": "image", "url": IMG, "caption": "Field photo",
    })
    assert r.status_code == 302
    r = client.post(f"/problems/{pid}/media", data={
        "media_type": "video", "url": f"https://www.youtube.com/watch?v={YT}", "caption": "Explainer",
    })
    assert r.status_code == 302
    r = client.post(f"/problems/{pid}/media", data={
        "media_type": "video", "url": "https://vimeo.com/76979871", "caption": "External clip",
    })
    assert r.status_code == 302

    page = client.get(f"/problems/{pid}").get_data(as_text=True)
    assert "Media &amp; Visuals" in page
    assert f'<img src="{IMG}"' in page
    assert "Field photo" in page
    assert f"https://www.youtube-nocookie.com/embed/{YT}" in page
    assert 'loading="lazy"' in page
    assert "allowfullscreen" in page
    assert 'referrerpolicy="strict-origin-when-cross-origin"' in page
    assert "https://vimeo.com/76979871" in page
    assert "Watch video" in page

    home = client.get("/").get_data(as_text=True)
    assert "card-thumb" in home
    assert IMG in home  # image is preferred as the card thumbnail
    assert "</span> photo" in home
    assert "</span> videos" in home

    media_id = query(db_path, "SELECT id FROM problem_media WHERE url = ?", (IMG,))[0][0]
    r = client.post(f"/problems/{pid}/media/{media_id}/delete")
    assert r.status_code == 302
    assert query(db_path, "SELECT COUNT(*) FROM problem_media WHERE id = ?", (media_id,))[0][0] == 0

    # With the image gone, the YouTube thumbnail is used and shows a play indicator.
    home = client.get("/").get_data(as_text=True)
    assert f"https://i.ytimg.com/vi/{YT}/hqdefault.jpg" in home
    assert "play-indicator" in home
    assert "</span> photo" not in home


def test_rejects_unsafe_media_url(client, db_path):
    pid = make_problem(client)
    for bad in ("javascript:alert(1)", "data:text/html,hi", "/relative.png"):
        r = client.post(f"/problems/{pid}/media", data={"media_type": "image", "url": bad})
        assert r.status_code == 302
    assert query(db_path, "SELECT COUNT(*) FROM problem_media")[0][0] == 0
    page = client.get(f"/problems/{pid}").get_data(as_text=True)
    assert "javascript:alert" not in page


def test_create_problem_with_optional_media(client, db_path):
    sign_in(client)
    r = client.post("/problems", data={
        "title": "Created with media",
        "image_url": IMG,
        "video_url": f"https://youtu.be/{YT}",
    })
    assert r.status_code == 302
    rows = query(db_path, "SELECT media_type, url FROM problem_media ORDER BY display_order")
    assert [(r_["media_type"], r_["url"]) for r_ in rows] == [("image", IMG), ("video", f"https://youtu.be/{YT}")]

    r = client.post("/problems", data={"title": "Bad media", "image_url": "javascript:alert(1)"})
    assert r.status_code == 302
    assert query(db_path, "SELECT COUNT(*) FROM problems WHERE title = 'Bad media'")[0][0] == 0


def test_cards_without_media_have_no_thumbnail(client):
    make_problem(client, "No media problem")
    home = client.get("/").get_data(as_text=True)
    assert "card-thumb" not in home
    assert "problem-card" in home


def test_delete_media_is_scoped_to_problem(client, db_path):
    pid = make_problem(client, "First problem")
    client.post(f"/problems/{pid}/media", data={"media_type": "image", "url": IMG})
    media_id = query(db_path, "SELECT id FROM problem_media")[0][0]
    r = client.post("/problems", data={"title": "Second problem"})
    other = int(r.headers["Location"].rstrip("/").split("/")[-1])
    r = client.post(f"/problems/{other}/media/{media_id}/delete")
    assert r.status_code == 404
    assert query(db_path, "SELECT COUNT(*) FROM problem_media")[0][0] == 1


# ------------------------------------------------------------ curator gate (deploy repo)

def test_anonymous_cannot_add_or_delete_media(client, db_path):
    pid = make_problem(client)
    client.post(f"/problems/{pid}/media", data={"media_type": "image", "url": IMG})
    media_id = query(db_path, "SELECT id FROM problem_media")[0][0]
    client.post("/logout")
    r = client.post(f"/problems/{pid}/media", data={"media_type": "video", "url": f"https://youtu.be/{YT}"})
    assert r.status_code in (302, 401, 403)
    r = client.post(f"/problems/{pid}/media/{media_id}/delete")
    assert r.status_code in (302, 401, 403)
    assert query(db_path, "SELECT COUNT(*) FROM problem_media")[0][0] == 1
    page = client.get(f"/problems/{pid}").get_data(as_text=True)
    assert "Add media" not in page
    assert "Media &amp; Visuals" in page


def test_non_curator_cannot_change_media(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), ADMIN_HANDLES="editor")
    with app.app_context():
        conn = connect(str(db_path))
        try:
            conn.execute(
                "INSERT INTO users (email, handle, display_name, password_hash, role_type) "
                "VALUES (?, ?, ?, ?, 'researcher')",
                ("editor@example.org", "editor", "Editor", generate_password_hash("password123")),
            )
            conn.commit()
        finally:
            conn.close()
    c = app.test_client()
    assert c.post("/login", data={"email": "editor", "password": "password123"}).status_code == 302
    r = c.post("/problems", data={"title": "Curated problem"})
    pid = int(r.headers["Location"].rstrip("/").split("/")[-1])
    c.post("/logout")
    sign_in(c, "visitor")
    r = c.post(f"/problems/{pid}/media", data={"media_type": "image", "url": IMG})
    assert r.status_code == 403
    assert query(db_path, "SELECT COUNT(*) FROM problem_media")[0][0] == 0
    page = c.get(f"/problems/{pid}").get_data(as_text=True)
    assert "Add media" not in page
    assert "Media &amp; Visuals" not in page


def test_csp_allows_https_images_and_youtube_frames(client):
    csp = client.get("/").headers["Content-Security-Policy"]
    assert "img-src 'self' data: https:" in csp
    assert "frame-src https://www.youtube-nocookie.com" in csp


# ------------------------------------------------------------ youtube_url + import

def test_seed_youtube_url_and_dedupe_by_url():
    video = f"https://www.youtube.com/watch?v={YT}"
    entries = normalize_seed_media({
        "image_url": IMG,
        "youtube_url": video,
        "video_url": video,
        "media": [
            {"media_type": "image", "url": IMG, "caption": "Cover"},
            {"media_type": "video", "url": video, "caption": "Explainer"},
        ],
    })
    assert [(e["media_type"], e["url"]) for e in entries] == [("image", IMG), ("video", video)]
    assert entries[0]["caption"] == "Cover"
    assert entries[1]["caption"] == "Explainer"


def _write_seed(tmp_path, problems):
    import json
    path = tmp_path / "problems.json"
    path.write_text(json.dumps(problems), encoding="utf-8")
    return path


def test_import_problems_cli_is_idempotent(tmp_path, db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=False)
    video = f"https://www.youtube.com/watch?v={YT}"
    path = _write_seed(tmp_path, [
        {
            "title": "Imported problem",
            "slug": "imported-problem",
            "description": "Why it matters.",
            "domain": "Health",
            "status": "In Progress",
            "priority": "High",
            "stage": "Prototyping",
            "progress": 35,
            "image_url": IMG,
            "youtube_url": video,
            "media": [
                {"media_type": "image", "url": IMG, "caption": "Cover"},
                {"media_type": "video", "url": video, "caption": "Explainer"},
            ],
            "research_notes": [
                {"title": "Existing work: Imported problem", "note_type": "Existing Work", "content": "Known work."}
            ],
        }
    ])
    runner = app.test_cli_runner()
    first = runner.invoke(args=["import-problems", str(path)])
    assert first.exit_code == 0, first.output
    assert "1 new" in first.output
    assert "media added 2" in first.output
    second = runner.invoke(args=["import-problems", str(path)])
    assert second.exit_code == 0, second.output
    assert "media added 0" in second.output
    assert query(db_path, "SELECT COUNT(*) FROM problems WHERE slug = 'imported-problem'")[0][0] == 1
    rows = query(db_path, "SELECT media_type, url, caption FROM problem_media ORDER BY display_order, id")
    assert [(r["media_type"], r["url"], r["caption"]) for r in rows] == [
        ("image", IMG, "Cover"),
        ("video", video, "Explainer"),
    ]
    assert query(db_path, "SELECT COUNT(*) FROM research_notes")[0][0] == 1

    page = app.test_client().get("/problems/imported-problem").get_data(as_text=True)
    assert f'<img src="{IMG}"' in page
    assert f"https://www.youtube-nocookie.com/embed/{YT}" in page
    home = app.test_client().get("/").get_data(as_text=True)
    assert "card-thumb" in home
    assert IMG in home


def test_import_attaches_media_to_existing_problem_without_duplicating_notes(client, db_path, tmp_path):
    pid = make_problem(client, "Already cataloged")
    slug = query(db_path, "SELECT slug FROM problems WHERE id = ?", (pid,))[0][0]
    conn = sqlite3.connect(db_path)
    conn.execute(
        "INSERT INTO research_notes (problem_id, title, note_type, content, created_at, updated_at) "
        "VALUES (?, 'Split note', 'Existing Work', 'Known work.', '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z')",
        (pid,),
    )
    conn.commit()
    conn.close()
    path = _write_seed(tmp_path, {
        "problems": [{
            "title": "Already cataloged",
            "slug": slug,
            "youtube_url": f"https://youtu.be/{YT}",
            "research_notes": [{"title": "Existing work: Already cataloged", "content": "Known work."}],
        }]
    })
    from app.media import import_problems, load_problem_file
    from app.db import connect
    conn = connect(str(db_path))
    report = import_problems(conn, load_problem_file(path))
    conn.commit()
    conn.close()
    assert report["created"] == 0
    assert report["unchanged"] == 1
    assert report["notes_added"] == 0
    assert report["media_added"] == 1
    assert query(db_path, "SELECT COUNT(*) FROM research_notes WHERE problem_id = ?", (pid,))[0][0] == 1
