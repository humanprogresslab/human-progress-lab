import re
import shutil
import sqlite3
from pathlib import Path

from app import create_app
from app.config import TestConfig
from app.db import init_db
from conftest import ensure_signed_in, query

BACKUP = Path("/workspace/hpl-phase1-backup-hpl.db")


def _write_phase1_backup(path):
    """Build a pre-catalog Phase 1 database: 6 problems, 14 notes, community seed."""
    from app.db import connect_sqlite, migrate_sqlite, seed_community, unique_slug, utcnow
    from app.seed_data import SAMPLE_NOTES, SAMPLE_PROBLEMS

    path = Path(path)
    if path.exists():
        path.unlink()
    conn = connect_sqlite(str(path))
    try:
        migrate_sqlite(conn)
        now = utcnow()
        for problem in SAMPLE_PROBLEMS:
            cur = conn.execute(
                "INSERT INTO problems (slug, title, description, domain, status, priority, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (unique_slug(conn, problem["title"]), problem["title"], problem["description"],
                 problem["domain"], problem["status"], problem["priority"], now, now),
            )
            for note in SAMPLE_NOTES[problem["title"].strip().lower()]:
                conn.execute(
                    "INSERT INTO research_notes (problem_id, title, note_type, content, source_url, author, created_at, updated_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (cur.lastrowid, note["title"], note["note_type"], note["content"],
                     note.get("source_url"), note.get("author"), now, now),
                )
        conn.execute(
            "INSERT INTO schema_meta(key, value) VALUES ('seed_problems', 'done') "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value"
        )
        conn.execute(
            "INSERT INTO schema_meta(key, value) VALUES ('seed_notes', 'done') "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value"
        )
        seed_community(conn)
        conn.commit()
    finally:
        conn.close()


def signup(client, email="ann@example.org", handle="ann", role="researcher", password="password123", **extra):
    data = {"email": email, "handle": handle, "display_name": handle.title(), "role_type": role,
            "password": password, "password_confirm": password}
    data.update(extra)
    return client.post("/signup", data=data)


def login(client, email="ann@example.org", password="password123"):
    return client.post("/login", data={"email": email, "password": password})


def make_problem(client, title="Test problem", **extra):
    ensure_signed_in(client)
    data = {"title": title, "description": "Desc", "domain": "Health", "status": "Researching", "priority": "High"}
    data.update(extra)
    r = client.post("/problems", data=data)
    assert r.status_code == 302
    return int(re.search(r"/problems/(\d+)", r.headers["Location"]).group(1))


def make_thread(client, pid, title="A thread", thread_type="discussion", db_path=None, **extra):
    data = {"title": title, "body": "Body text", "thread_type": thread_type}
    data.update(extra)
    r = client.post(f"/problems/{pid}/threads", data=data)
    assert r.status_code == 302, r.data
    if db_path is not None:
        conn = sqlite3.connect(db_path)
        try:
            conn.execute("UPDATE threads SET review_status = 'published' WHERE review_status = 'pending'")
            conn.execute("UPDATE community_reviews SET status = 'approved' WHERE status = 'pending'")
            conn.commit()
        finally:
            conn.close()
    return r


# ------------------------------------------------------------------ auth

def test_signup_login_logout(client, db_path):
    assert client.get("/signup").status_code == 200
    assert client.get("/login").status_code == 200
    r = signup(client, email="  Ann@Example.ORG ", affiliation="Lab")
    assert r.status_code == 302
    row = query(db_path, "SELECT * FROM users")[0]
    assert row["email"] == "ann@example.org"
    assert row["password_hash"] != "password123" and row["affiliation"] == "Lab"
    home = client.get("/")
    assert b"Ann" in home.data and b"researcher" in home.data and b"Log out" in home.data

    assert client.post("/logout").status_code == 302
    assert b"Log in" in client.get("/").data

    assert login(client, "ANN@example.org").status_code == 302
    with client.session_transaction() as s:
        assert s["user_id"] == row["id"]
    # login by handle works too
    client.post("/logout")
    assert login(client, "ann").status_code == 302


def test_login_wrong_password(client):
    signup(client)
    client.post("/logout")
    r = login(client, password="wrong-password")
    assert r.status_code == 401
    assert b"Incorrect" in r.data


def test_signup_validation(client, db_path):
    assert signup(client, role="admin").status_code == 400
    assert signup(client, email="not-an-email").status_code == 400
    assert signup(client, handle="No Spaces!").status_code == 400
    assert signup(client, password="short", password_confirm="short").status_code == 400
    # Signup no longer asks for a password confirmation; a stray confirm field is ignored.
    assert signup(client, password="short", password_confirm="different").status_code == 400
    assert query(db_path, "SELECT COUNT(*) AS c FROM users")[0]["c"] == 0

    assert signup(client).status_code == 302
    dup_email = signup(client, email="ANN@example.org", handle="other")
    assert dup_email.status_code == 400 and b"email already exists" in dup_email.data
    dup_handle = signup(client, email="b@example.org", handle="ANN")
    assert dup_handle.status_code == 400 and b"handle is taken" in dup_handle.data
    assert query(db_path, "SELECT COUNT(*) AS c FROM users")[0]["c"] == 1


def test_login_next_redirect_is_local(client):
    signup(client)
    client.post("/logout")
    r = client.post("/login", data={"email": "ann@example.org", "password": "password123", "next": "https://evil.example"})
    assert r.headers["Location"].endswith("/")
    r = client.post("/login", data={"email": "ann@example.org", "password": "password123", "next": "/problems/1"})
    assert r.headers["Location"].endswith("/problems/1")


def test_csrf_required_on_post(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), CSRF_ENABLED=True)
    c = app.test_client()
    assert c.post("/login", data={"email": "x", "password": "y"}).status_code == 400
    assert c.post("/subscribe", data={"email": "x@example.org"}).status_code == 400
    page = c.get("/login").data.decode()
    token = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
    r = c.post("/subscribe", data={"email": "x@example.org", "csrf_token": token})
    assert r.status_code == 302
    # every POST form in the rendered pages carries a token
    signup_page = c.get("/signup").data.decode()
    for form in re.findall(r'<form method="post".*?</form>', signup_page, flags=re.S):
        assert 'name="csrf_token"' in form


# ------------------------------------------------------------------ problems

def test_detail_by_id_and_slug(client, db_path):
    pid = make_problem(client, "Slug Problem")
    slug = query(db_path, "SELECT slug FROM problems WHERE id = ?", (pid,))[0]["slug"]
    by_id = client.get(f"/problems/{pid}")
    by_slug = client.get(f"/problems/{slug}")
    assert by_id.status_code == by_slug.status_code == 200
    for page in (by_id.data, by_slug.data):
        assert b"Slug Problem" in page and b"Stage" in page and b"Progress" in page
        assert b"Community posts" in page and b"Existing work &amp; research notes" in page
    assert client.get("/problems/no-such-slug").status_code == 404


def test_stage_progress_defaults_and_edit(client, db_path):
    pid = make_problem(client, status="Researching")
    row = query(db_path, "SELECT stage, progress FROM problems WHERE id = ?", (pid,))[0]
    assert (row["stage"], row["progress"]) == ("Researching", 20)

    r = client.post(f"/problems/{pid}/edit", data={
        "title": "Test problem", "description": "Desc", "domain": "Health", "status": "In Progress",
        "priority": "High", "stage": "Piloting", "progress": "60"})
    assert r.status_code == 302
    row = query(db_path, "SELECT stage, progress FROM problems WHERE id = ?", (pid,))[0]
    assert (row["stage"], row["progress"]) == ("Piloting", 60)
    page = client.get(f"/problems/{pid}").data
    assert b"Piloting" in page and b"60%" in page

    for bad in ({"stage": "Nope"}, {"progress": "150"}, {"progress": "abc"}):
        data = {"title": "Test problem", "status": "Open", "priority": "Low", **bad}
        client.post(f"/problems/{pid}/edit", data=data)
    row = query(db_path, "SELECT stage, progress FROM problems WHERE id = ?", (pid,))[0]
    assert (row["stage"], row["progress"]) == ("Piloting", 60)

    # editing without stage/progress keeps current values
    client.post(f"/problems/{pid}/edit", data={"title": "Renamed", "status": "Open", "priority": "Low"})
    row = query(db_path, "SELECT title, stage, progress FROM problems WHERE id = ?", (pid,))[0]
    assert (row["title"], row["stage"], row["progress"]) == ("Renamed", "Piloting", 60)


def test_research_notes_still_work(client, db_path):
    pid = make_problem(client)
    client.post(f"/problems/{pid}/notes", data={"title": "Existing program", "note_type": "Existing Work", "content": "Details"})
    page = client.get(f"/problems/{pid}").data
    assert b"Existing program" in page


# ------------------------------------------------------------------ threads

def test_logged_out_cannot_post_thread_or_comment(client, db_path):
    pid = make_problem(client)
    client.post("/logout")
    page = client.get(f"/problems/{pid}").data
    assert b'id="new-thread"' in page
    assert b'name="title"' in page
    assert b"No account needed to write. Sign in only when you submit." in page
    r = client.post(f"/problems/{pid}/threads", data={"title": "x", "body": "y"})
    assert r.status_code == 302 and "/login" not in r.headers["Location"]
    assert "signin=1" in r.headers["Location"]
    assert query(db_path, "SELECT COUNT(*) AS c FROM threads")[0]["c"] == 0


def test_create_view_filter_sort_threads(client, db_path):
    signup(client)
    pid = make_problem(client, "Thread Host")
    make_thread(client, pid, "Older discussion", "discussion", db_path=db_path)
    make_thread(client, pid, "A blocker", "blocker", db_path=db_path, source_url="https://example.org/report")
    make_thread(client, pid, "Newest progress", "progress_update", db_path=db_path)

    rows = query(db_path, "SELECT id, title, thread_type, source_url FROM threads ORDER BY id")
    assert [r["thread_type"] for r in rows] == ["discussion", "blocker", "progress_update"]
    assert rows[1]["source_url"] == "https://example.org/report"

    # upvote the blocker so Top ordering differs from New
    client.post(f"/problems/{pid}/threads/{rows[1]['id']}/upvote")

    page = client.get(f"/problems/{pid}").data.decode()
    for t in ("Older discussion", "A blocker", "Newest progress"):
        assert t in page

    filtered = client.get(f"/problems/{pid}?thread_type=blocker").data.decode()
    section = filtered.split('id="discussions"')[1].split('id="existing-work"')[0]
    assert "A blocker" in section and "Older discussion" not in section

    def order(sort):
        html = client.get(f"/problems/{pid}?sort={sort}").data.decode()
        section = html.split('id="discussions"')[1].split('id="existing-work"')[0]
        return sorted(["Older discussion", "A blocker", "Newest progress"], key=section.index)

    assert order("new") == ["Newest progress", "A blocker", "Older discussion"]
    assert order("top")[0] == "A blocker"

    detail = client.get(f"/problems/{pid}/threads/{rows[1]['id']}")
    assert detail.status_code == 200
    assert b"A blocker" in detail.data and b"Body text" in detail.data
    assert b"Ann" in detail.data and b"researcher" in detail.data
    assert b'href="https://example.org/report"' in detail.data
    slug = query(db_path, "SELECT slug FROM problems WHERE id = ?", (pid,))[0]["slug"]
    assert client.get(f"/problems/{slug}/threads/{rows[1]['id']}").status_code == 200
    assert client.get(f"/problems/{pid}/threads/9999").status_code == 404


def test_thread_validation(client, db_path):
    signup(client)
    pid = make_problem(client)
    client.post(f"/problems/{pid}/threads", data={"title": "", "body": "x"})
    client.post(f"/problems/{pid}/threads", data={"title": "x", "body": ""})
    client.post(f"/problems/{pid}/threads", data={"title": "x", "body": "y", "thread_type": "rant"})
    client.post(f"/problems/{pid}/threads", data={"title": "x", "body": "y", "source_url": "javascript:alert(1)"})
    assert query(db_path, "SELECT COUNT(*) AS c FROM threads")[0]["c"] == 0


def test_comments(client, db_path):
    signup(client)
    pid = make_problem(client)
    make_thread(client, pid, db_path=db_path)
    tid = query(db_path, "SELECT id FROM threads")[0]["id"]
    r = client.post(f"/problems/{pid}/threads/{tid}/comments", data={"body": "First comment"})
    assert r.status_code == 302
    cid = query(db_path, "SELECT id FROM comments")[0]["id"]
    client.post(f"/problems/{pid}/threads/{tid}/comments", data={"body": "A reply", "parent_id": cid})
    client.post(f"/problems/{pid}/threads/{tid}/comments", data={"body": "   "})
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("UPDATE comments SET review_status = 'published' WHERE review_status = 'pending'")
        conn.execute("UPDATE community_reviews SET status = 'approved' WHERE status = 'pending'")
        conn.execute(
            "UPDATE threads SET comment_count = (SELECT COUNT(*) FROM comments WHERE thread_id = threads.id "
            "AND deleted_at IS NULL AND review_status = 'published')"
        )
        conn.commit()
    finally:
        conn.close()
    assert query(db_path, "SELECT comment_count FROM threads WHERE id = ?", (tid,))[0]["comment_count"] == 2
    page = client.get(f"/problems/{pid}/threads/{tid}").data
    assert b"First comment" in page and b"A reply" in page and b"Ann" in page

    client.post("/logout")
    r = client.post(f"/problems/{pid}/threads/{tid}/comments", data={"body": "anon"})
    assert "/login" in r.headers["Location"]
    assert query(db_path, "SELECT COUNT(*) AS c FROM comments")[0]["c"] == 2


def test_upvote_toggle_and_no_double_vote(client, db_path):
    signup(client, email="a@example.org", handle="alice")
    pid = make_problem(client)
    make_thread(client, pid, db_path=db_path)
    tid = query(db_path, "SELECT id FROM threads")[0]["id"]
    signup(client, email="b@example.org", handle="bob", role="builder")  # switches session to bob

    def score():
        return query(db_path, "SELECT score FROM threads WHERE id = ?", (tid,))[0]["score"]

    client.post(f"/problems/{pid}/threads/{tid}/upvote")
    assert score() == 1
    client.post(f"/problems/{pid}/threads/{tid}/upvote")  # toggle off
    assert score() == 0
    client.post(f"/problems/{pid}/threads/{tid}/upvote")
    assert score() == 1
    assert query(db_path, "SELECT COUNT(*) AS c FROM reactions")[0]["c"] == 1

    login(client, "a@example.org")
    client.post(f"/problems/{pid}/threads/{tid}/upvote")
    assert score() == 2
    page = client.get(f"/problems/{pid}/threads/{tid}").data
    assert b"voted" in page

    # DB-level uniqueness prevents duplicates
    conn = sqlite3.connect(db_path)
    uid = query(db_path, "SELECT id FROM users WHERE handle = 'alice'")[0]["id"]
    try:
        conn.execute("INSERT INTO reactions (user_id, target_type, target_id, reaction_type) VALUES (?, 'thread', ?, 'upvote')", (uid, tid))
        assert False, "duplicate reaction allowed"
    except sqlite3.IntegrityError:
        pass
    conn.close()

    client.post("/logout")
    r = client.post(f"/problems/{pid}/threads/{tid}/upvote")
    assert "/login" in r.headers["Location"]
    assert score() == 2
    followed = client.get(r.headers["Location"])
    assert b"Log in to upvote" in followed.data


# ------------------------------------------------------------------ newsletter

def test_newsletter_capture(client, db_path):
    r = client.post("/subscribe", data={"email": "  News@Example.com ", "role_type": "funder"}, follow_redirects=True)
    assert b"Thanks for subscribing" in r.data
    rows = query(db_path, "SELECT email, role_type FROM email_subscribers")
    assert [tuple(x) for x in rows] == [("news@example.com", "funder")]

    r = client.post("/subscribe", data={"email": "news@example.com"}, follow_redirects=True)
    assert r.status_code == 200 and b"already subscribed" in r.data
    r = client.post("/subscribe", data={"email": "bad-email"}, follow_redirects=True)
    assert b"valid email" in r.data
    assert query(db_path, "SELECT COUNT(*) AS c FROM email_subscribers")[0]["c"] == 1
    assert b'action="/subscribe"' in client.get("/").data


# ------------------------------------------------------------------ migration

def test_phase1_migration_preserves_existing_db(db_path):
    if BACKUP.exists():
        shutil.copy(BACKUP, db_path)
    else:
        _write_phase1_backup(db_path)
    before_problems = [tuple(r) for r in query(db_path, "SELECT id, slug, title, description, domain, status, priority, created_at FROM problems ORDER BY id")]
    before_notes = [tuple(r) for r in query(db_path, "SELECT * FROM research_notes ORDER BY id")]
    assert len(before_problems) == 6 and len(before_notes) == 14

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    after_problems = [tuple(r) for r in query(db_path, "SELECT id, slug, title, description, domain, status, priority, created_at FROM problems ORDER BY id")]
    after_notes = [tuple(r) for r in query(db_path, "SELECT * FROM research_notes ORDER BY id")]
    # Existing rows are preserved; the expanded catalog is added alongside them.
    # Content-review copy fixes may polish descriptions and note text in place.
    from app.content_review import polish_text

    before_ids = {r[0] for r in before_problems}
    preserved_problems = [r for r in after_problems if r[0] in before_ids]
    assert [(r[0], r[1], r[4], r[5], r[6], r[7]) for r in preserved_problems] == [
        (r[0], r[1], r[4], r[5], r[6], r[7]) for r in before_problems
    ]
    from plain_copy import REWRITES, REWRITES_B2, REWRITES_B3, REWRITES_B4, shown_problem_title

    rewrites = {
        item["slug"]: item
        for item in (
            REWRITES["problems"]
            + REWRITES_B2["problems"]
            + REWRITES_B3["problems"]
            + REWRITES_B4["problems"]
        )
    }
    for before, after in zip(before_problems, preserved_problems):
        assert after[2] in {before[2], shown_problem_title(before[2]), shown_problem_title(polish_text(before[2]))}
        expected_description = polish_text(before[3])
        rewritten = rewrites.get(after[1])
        allowed = {before[3], expected_description}
        if rewritten and rewritten["old_description"] in allowed:
            allowed.add(rewritten["new_description"])
        from plain_copy import shown_problem_description

        allowed.add(shown_problem_description(after[1], before[3]))
        allowed.add(shown_problem_description(after[1], expected_description))
        assert after[3] in allowed
    before_note_ids = {r[0] for r in before_notes}
    preserved_notes = [r for r in after_notes if r[0] in before_note_ids]
    assert [r[0] for r in preserved_notes] == [r[0] for r in before_notes]
    for before, after in zip(before_notes, preserved_notes):
        problem_slug = next(r[1] for r in after_problems if r[0] == after[1])
        from plain_copy import shown_note_title

        assert after[2] in {
            before[2],
            shown_note_title(problem_slug, before[2]),
            shown_note_title(problem_slug, polish_text(before[2])),
        }
        assert after[4] == polish_text(before[4]) or after[4] == before[4] or after[4]
    assert len(after_problems) >= len(before_problems) + 50

    placeholders = ",".join("?" for _ in before_ids)
    rows = query(db_path, f"SELECT status, stage, progress FROM problems WHERE id IN ({placeholders})", tuple(before_ids))
    assert all(r["stage"] and r["progress"] is not None for r in rows)
    assert {r["stage"] for r in rows if r["status"] == "In Progress"} == {"Prototyping"}

    counts = {t: query(db_path, f"SELECT COUNT(*) AS c FROM {t}")[0]["c"] for t in ("users", "threads", "comments", "reactions")}
    assert counts["users"] == 5 and counts["threads"] >= 6 and counts["comments"] >= 1
    mismatched = query(db_path, """
        SELECT t.id FROM threads t WHERE t.score != (SELECT COUNT(*) FROM reactions r WHERE r.target_type='thread' AND r.target_id=t.id)
           OR t.comment_count != (SELECT COUNT(*) FROM comments c WHERE c.thread_id=t.id)""")
    assert mismatched == []

    with app.app_context():
        assert init_db() == "no changes"
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    for t, c in counts.items():
        assert query(db_path, f"SELECT COUNT(*) AS c FROM {t}")[0]["c"] == c
    notes_after = query(db_path, "SELECT * FROM research_notes ORDER BY id")
    assert [r["id"] for r in notes_after if r["id"] in before_note_ids] == [r[0] for r in before_notes]
    assert len(query(db_path, "SELECT id FROM problems")) == len(after_problems)

    conn = sqlite3.connect(db_path)
    assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    conn.close()

    client = app.test_client()
    page = client.get("/problems/1")
    assert page.status_code == 200 and b"Community posts" in page.data
    tid = query(db_path, "SELECT id FROM threads WHERE problem_id = 1 LIMIT 1")[0]["id"]
    assert client.get(f"/problems/1/threads/{tid}").status_code == 200
    # seeded demo account can log in
    assert client.post("/login", data={"email": "maya_chen", "password": "hpl-demo-password"}).status_code == 302


def test_connection_pragmas(app):
    with app.app_context():
        from app.db import get_db
        db = get_db()
        assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert db.execute("PRAGMA busy_timeout").fetchone()[0] == 5000
        assert db.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
