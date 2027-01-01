"""Community notes stay pending until a reviewer approves them."""
import sqlite3

from app import create_app
from app.config import TestConfig
from conftest import query

TOKEN = "review-test-token"
SENT = "Sent for review"
COMMENT_PENDING = "Thanks. A reviewer checks comments before they appear."


def make_app(db_path, **kw):
    kw.setdefault("SEED_SAMPLE_DATA", True)
    kw.setdefault("ADMIN_HANDLES", "editor")
    return create_app(TestConfig, DATABASE=str(db_path), **kw)


def signup(client, handle):
    return client.post("/signup", data={
        "email": f"{handle}@example.org",
        "handle": handle,
        "display_name": handle.title(),
        "role_type": "researcher",
        "password": "password123",
        "password_confirm": "password123",
    })


def sign_in_handle(app, handle):
    from app.db import connect

    with app.app_context():
        conn = connect(app.config["DATABASE"])
        try:
            row = conn.execute("SELECT id FROM users WHERE handle = ?", (handle,)).fetchone()
            if row is None:
                cur = conn.execute(
                    "INSERT INTO users (email, handle, display_name, password_hash, role_type) "
                    "VALUES (?, ?, ?, 'unused', 'researcher')",
                    (f"{handle}@example.org", handle, handle.title()),
                )
                conn.commit()
                user_id = cur.lastrowid
            else:
                user_id = row["id"]
        finally:
            conn.close()
    client = app.test_client()
    with client.session_transaction() as sess:
        sess["user_id"] = user_id
    return client


def problem_id(db_path, slug="antimicrobial-resistance"):
    return query(db_path, "SELECT id FROM problems WHERE slug = ?", (slug,))[0]["id"]


def post_note(client, pid, title="Pending clinic note", body="A sourced note that should wait for review."):
    response = client.post(f"/problems/{pid}/threads", data={
        "thread_type": "discussion",
        "title": title,
        "body": body,
        "source_url": "https://example.org/clinic-note",
    }, follow_redirects=True)
    assert response.status_code == 200
    return response


def review_id_for(db_path, item_type, item_id):
    return query(
        db_path,
        "SELECT id FROM community_reviews WHERE item_type = ? AND item_id = ?",
        (item_type, item_id),
    )[0]["id"]


def auth_header(token=TOKEN):
    return {"Authorization": f"Bearer {token}"}


def test_pending_note_is_hidden_on_public_surfaces_and_visible_to_author(db_path):
    app = make_app(db_path)
    author = app.test_client()
    signup(author, "authorone")
    pid = problem_id(db_path)
    before = app.test_client().get("/api/metrics").get_json()
    posted = post_note(author, pid)
    html = posted.get_data(as_text=True)
    assert html.count(SENT) == 1
    assert "growth-confirm" not in html
    assert "Usually within a few hours" in html
    assert "Pending review" in html
    assert "Pending clinic note" in html
    assert "Only you can see this until a reviewer approves it." in html
    card = html.split('class="sent-card"', 1)[1].split("</section>", 1)[0]
    assert SENT in card
    assert "Help put this bottleneck on more people's radar." not in card
    assert "Post to X" not in card
    assert "All (" in html

    thread = query(db_path, "SELECT id, review_status FROM threads WHERE title = ?", ("Pending clinic note",))[0]
    assert thread["review_status"] == "pending"
    tid = thread["id"]

    stranger = app.test_client()
    public_pages = [
        "/",
        f"/problems/{pid}",
        "/problems/antimicrobial-resistance",
        "/?q=clinic",
        "/open-questions",
        "/open-questions?q=clinic",
        "/sitemap.xml",
        "/robots.txt",
        "/llms.txt",
        "/api/metrics",
        f"/problems/{pid}/threads/{tid}",
    ]
    for path in public_pages:
        response = stranger.get(path)
        body = response.get_data(as_text=True)
        assert "Pending clinic note" not in body, path
        assert "should wait for review" not in body, path
    assert stranger.get(f"/problems/{pid}/threads/{tid}").status_code == 404
    after = stranger.get("/api/metrics").get_json()
    assert after["total_threads"] == before["total_threads"]
    problem_html = stranger.get(f"/problems/{pid}").get_data(as_text=True)
    assert "og:" in problem_html
    assert "Pending clinic note" not in problem_html

    own = author.get(f"/problems/{pid}/threads/{tid}").get_data(as_text=True)
    assert "Pending review" in own
    assert "Pending clinic note" in own
    assert "Comments open after a reviewer approves this note." in own
    assert "Post comment" not in own
    blocked = author.post(
        f"/problems/{pid}/threads/{tid}/comments",
        data={"body": "Should not land on a pending thread."},
    )
    assert blocked.status_code == 404
    assert query(db_path, "SELECT COUNT(*) AS c FROM comments WHERE body = ?", ("Should not land on a pending thread.",))[0]["c"] == 0

    other = app.test_client()
    signup(other, "othertwo")
    assert other.get(f"/problems/{pid}/threads/{tid}").status_code == 404
    assert "Pending clinic note" not in other.get(f"/problems/{pid}").get_data(as_text=True)


def test_approve_publishes_and_reject_keeps_hidden(db_path):
    app = make_app(db_path, REVIEW_API_TOKEN=TOKEN)
    author = app.test_client()
    signup(author, "authorone")
    pid = problem_id(db_path)
    post_note(author, pid, title="Approve me", body="This note should become public.")
    approved = query(db_path, "SELECT id FROM threads WHERE title = ?", ("Approve me",))[0]["id"]
    post_note(author, pid, title="Reject me", body="This note should stay hidden.")
    rejected = query(db_path, "SELECT id FROM threads WHERE title = ?", ("Reject me",))[0]["id"]

    editor = sign_in_handle(app, "editor")
    approve_id = review_id_for(db_path, "thread", approved)
    reject_id = review_id_for(db_path, "thread", rejected)
    assert editor.post(f"/admin/notes/{approve_id}/review", data={"action": "approve"}).status_code == 303
    assert editor.post(
        f"/admin/notes/{reject_id}/review",
        data={"action": "reject", "reason": "Needs a source"},
    ).status_code == 303

    public = app.test_client().get(f"/problems/{pid}").get_data(as_text=True)
    assert "Approve me" in public
    assert "Reject me" not in public
    assert app.test_client().get(f"/problems/{pid}/threads/{approved}").status_code == 200
    assert app.test_client().get(f"/problems/{pid}/threads/{rejected}").status_code == 404

    author_page = author.get(f"/problems/{pid}").get_data(as_text=True)
    assert "Reject me" in author_page
    assert "Needs a source" in author_page
    assert "Reason from the reviewer:" in author_page
    assert "Not published" in author_page
    rejected_thread = author.get(f"/problems/{pid}/threads/{rejected}").get_data(as_text=True)
    assert "A reviewer did not publish this note" in rejected_thread
    assert "Reason from the reviewer:" in rejected_thread
    assert "Write a new note" in rejected_thread
    assert "Comments are closed on notes that were not published." in rejected_thread

    reviewed = editor.get("/admin/notes?status=approved").get_data(as_text=True)
    assert "Approved by" in reviewed
    assert "editor" in reviewed
    assert 'class="nr-pill">note</span>' in reviewed
    assert 'class="nr-pill">thread</span>' not in reviewed
    approved_card = reviewed.split('class="card review-card"', 1)[1].split("</article>", 1)[0]
    assert 'class="rq-when"' in approved_card.split("</div>", 1)[0]
    rejected_page = editor.get("/admin/notes?status=rejected").get_data(as_text=True)
    assert "Rejected by" in rejected_page
    assert "Reason from the reviewer:" in rejected_page
    assert 'class="nr-pill">note</span>' in rejected_page
    assert 'class="nr-pill">thread</span>' not in rejected_page
    rejected_card = rejected_page.split('class="card review-card"', 1)[1].split("</article>", 1)[0]
    assert 'class="rq-when"' in rejected_card.split("</div>", 1)[0]

    audit = query(db_path, "SELECT action, actor, reason FROM review_audit ORDER BY id")
    assert [row["action"] for row in audit] == ["approve", "reject"]
    assert audit[0]["actor"] == "editor"
    assert audit[1]["reason"] == "Needs a source"


def test_admin_queue_requires_reviewer(db_path):
    app = make_app(db_path)
    anonymous = app.test_client()
    assert anonymous.get("/admin/notes").status_code == 302
    member = app.test_client()
    signup(member, "member")
    assert member.get("/admin/notes").status_code == 403
    editor = sign_in_handle(app, "editor")
    assert editor.get("/admin/notes").status_code == 200


def test_review_api_auth_list_approve_and_reject(db_path):
    disabled = make_app(db_path)
    assert disabled.test_client().get("/api/review/pending").status_code == 503

    app = make_app(db_path, REVIEW_API_TOKEN=TOKEN)
    client = app.test_client()
    assert client.get("/api/review/pending").status_code == 401
    assert client.get("/api/review/pending", headers=auth_header("wrong-token")).status_code == 401

    author = app.test_client()
    signup(author, "authorone")
    pid = problem_id(db_path)
    post_note(author, pid, title="API approve", body="Approve this through the API.")
    post_note(author, pid, title="API reject", body="Reject this through the API.")
    approve_thread = query(db_path, "SELECT id FROM threads WHERE title = ?", ("API approve",))[0]["id"]
    reject_thread = query(db_path, "SELECT id FROM threads WHERE title = ?", ("API reject",))[0]["id"]

    listed = client.get("/api/review/pending", headers=auth_header())
    assert listed.status_code == 200
    payload = listed.get_json()
    assert payload["count"] == 2
    titles = {item["title"] for item in payload["items"]}
    assert titles == {"API approve", "API reject"}
    sample = payload["items"][0]
    for key in ("id", "type", "problem_slug", "problem_title", "author_display_name", "title", "body", "source_url", "created_at"):
        assert key in sample

    approve_id = review_id_for(db_path, "thread", approve_thread)
    reject_id = review_id_for(db_path, "thread", reject_thread)
    approved = client.post(
        f"/api/review/{approve_id}/approve",
        headers=auth_header(),
        json={"reviewer": "review-agent"},
    )
    assert approved.status_code == 200
    rejected = client.post(
        f"/api/review/{reject_id}/reject",
        headers=auth_header(),
        json={"reviewer": "review-agent", "reason": "Off topic"},
    )
    assert rejected.status_code == 200

    public = app.test_client().get(f"/problems/{pid}").get_data(as_text=True)
    assert "API approve" in public
    assert "API reject" not in public
    actors = [row["actor"] for row in query(db_path, "SELECT actor FROM review_audit ORDER BY id")]
    assert actors == ["api:review-agent", "api:review-agent"]
    assert client.get("/api/review/pending", headers=auth_header()).get_json()["count"] == 0


def test_pending_comment_is_hidden_until_approved(db_path):
    app = make_app(db_path)
    author = app.test_client()
    signup(author, "authorone")
    pid = problem_id(db_path)
    post_note(author, pid, title="Published host", body="Host note.")
    tid = query(db_path, "SELECT id FROM threads WHERE title = ?", ("Published host",))[0]["id"]
    editor = sign_in_handle(app, "editor")
    editor.post(f"/admin/notes/{review_id_for(db_path, 'thread', tid)}/review", data={"action": "approve"})

    commenter = app.test_client()
    signup(commenter, "commenter")
    posted = commenter.post(
        f"/problems/{pid}/threads/{tid}/comments",
        data={"body": "A pending reply with evidence."},
        follow_redirects=True,
    )
    assert COMMENT_PENDING in posted.get_data(as_text=True)
    assert "Pending review" in posted.get_data(as_text=True)
    assert "A pending reply with evidence." in posted.get_data(as_text=True)
    assert "A pending reply with evidence." not in app.test_client().get(
        f"/problems/{pid}/threads/{tid}"
    ).get_data(as_text=True)

    cid = query(db_path, "SELECT id FROM comments WHERE body = ?", ("A pending reply with evidence.",))[0]["id"]
    editor.post(f"/admin/notes/{review_id_for(db_path, 'comment', cid)}/review", data={"action": "approve"})
    assert "A pending reply with evidence." in app.test_client().get(
        f"/problems/{pid}/threads/{tid}"
    ).get_data(as_text=True)


def test_existing_published_rows_survive_migration(tmp_path):
    db_path = tmp_path / "legacy.db"
    conn = sqlite3.connect(db_path)
    conn.executescript(
        """
        CREATE TABLE problems (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            domain TEXT NOT NULL DEFAULT 'Health',
            status TEXT NOT NULL DEFAULT 'Open',
            priority TEXT NOT NULL DEFAULT 'Medium',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL UNIQUE,
            handle TEXT NOT NULL UNIQUE,
            display_name TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            role_type TEXT NOT NULL DEFAULT 'curious',
            affiliation TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE threads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            problem_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            thread_type TEXT NOT NULL DEFAULT 'discussion',
            title TEXT NOT NULL,
            body TEXT NOT NULL DEFAULT '',
            source_url TEXT,
            score INTEGER NOT NULL DEFAULT 0,
            comment_count INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            deleted_at TEXT
        );
        INSERT INTO problems (title, description, domain, status, priority, created_at, updated_at)
        VALUES ('Legacy problem', 'Already public.', 'Health', 'Open', 'Medium', '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z');
        INSERT INTO users (email, handle, display_name, password_hash, role_type, created_at, updated_at)
        VALUES ('legacy@example.org', 'legacy', 'Legacy Author', 'unused', 'researcher', '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z');
        INSERT INTO threads (problem_id, user_id, thread_type, title, body, created_at, updated_at)
        VALUES (1, 1, 'discussion', 'Already published note', 'This was public before review.', '2026-01-01T00:00:00Z', '2026-01-01T00:00:00Z');
        """
    )
    conn.commit()
    conn.close()

    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=False, SEED_DEMO_USERS=False)
    row = query(db_path, "SELECT review_status, title FROM threads WHERE title = ?", ("Already published note",))[0]
    assert row["review_status"] == "published"
    html = app.test_client().get("/problems/1").get_data(as_text=True)
    assert "Already published note" in html
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=False, SEED_DEMO_USERS=False)
    assert query(db_path, "SELECT review_status FROM threads WHERE title = ?", ("Already published note",))[0]["review_status"] == "published"


def test_comment_approve_waits_until_its_thread_is_published(db_path):
    app = make_app(db_path, REVIEW_API_TOKEN=TOKEN)
    author = app.test_client()
    signup(author, "authorone")
    pid = problem_id(db_path)
    post_note(author, pid, title="Pending host", body="Host note still waiting.")
    tid = query(db_path, "SELECT id FROM threads WHERE title = ?", ("Pending host",))[0]["id"]
    refused = author.post(
        f"/problems/{pid}/threads/{tid}/comments",
        data={"body": "Comment on a pending thread."},
    )
    assert refused.status_code == 404
    assert query(db_path, "SELECT COUNT(*) AS c FROM comments WHERE body = ?", ("Comment on a pending thread.",))[0]["c"] == 0

    from app.db import utcnow
    from app.review import enqueue_review

    now = utcnow()
    with app.app_context():
        from app.db import get_db

        db = get_db()
        author_id = query(db_path, "SELECT user_id FROM threads WHERE id = ?", (tid,))[0]["user_id"]
        cur = db.execute(
            "INSERT INTO comments (thread_id, user_id, parent_id, body, created_at, updated_at, review_status) "
            "VALUES (?, ?, NULL, ?, ?, ?, 'pending')",
            (tid, author_id, "Comment on a pending thread.", now, now),
        )
        cid = cur.lastrowid
        enqueue_review(db, "comment", cid, now)
        db.commit()
    comment_review = review_id_for(db_path, "comment", cid)
    thread_review = review_id_for(db_path, "thread", tid)

    editor = sign_in_handle(app, "editor")
    blocked = editor.post(
        f"/admin/notes/{comment_review}/review",
        data={"action": "approve"},
        follow_redirects=True,
    )
    assert "This comment stays hidden until its thread is approved." in blocked.get_data(as_text=True)
    assert query(db_path, "SELECT status FROM community_reviews WHERE id = ?", (comment_review,))[0]["status"] == "pending"
    assert query(db_path, "SELECT review_status FROM comments WHERE id = ?", (cid,))[0]["review_status"] == "pending"

    api = app.test_client()
    refused = api.post(
        f"/api/review/{comment_review}/approve",
        headers=auth_header(),
        json={"reviewer": "review-agent"},
    )
    assert refused.status_code == 409
    assert refused.get_json()["error"] == "This comment stays hidden until its thread is approved."

    editor.post(f"/admin/notes/{thread_review}/review", data={"action": "reject", "reason": "Not ready"})
    still_blocked = editor.post(
        f"/admin/notes/{comment_review}/review",
        data={"action": "approve"},
        follow_redirects=True,
    )
    assert "This comment stays hidden until its thread is approved." in still_blocked.get_data(as_text=True)

    post_note(author, pid, title="Published host", body="Host note.")
    published = query(db_path, "SELECT id FROM threads WHERE title = ?", ("Published host",))[0]["id"]
    editor.post(f"/admin/notes/{review_id_for(db_path, 'thread', published)}/review", data={"action": "approve"})
    commenter = app.test_client()
    signup(commenter, "commenter")
    commenter.post(
        f"/problems/{pid}/threads/{published}/comments",
        data={"body": "Comment on a published thread."},
    )
    ready = query(db_path, "SELECT id FROM comments WHERE body = ?", ("Comment on a published thread.",))[0]["id"]
    reply = commenter.post(
        f"/problems/{pid}/threads/{published}/comments",
        data={"body": "A reply under that comment.", "parent_id": ready},
    )
    assert reply.status_code in (302, 303)
    waiting = editor.get("/admin/notes").get_data(as_text=True)
    assert "Comment on: Published host" in waiting
    assert "Reply on: Published host" in waiting
    assert "A reply under that comment." in waiting
    approved = editor.post(
        f"/admin/notes/{review_id_for(db_path, 'comment', ready)}/review",
        data={"action": "approve"},
        follow_redirects=True,
    )
    assert "Approved. The note is now public." in approved.get_data(as_text=True)
    assert "Comment on a published thread." in app.test_client().get(
        f"/problems/{pid}/threads/{published}"
    ).get_data(as_text=True)
    editor.post(
        f"/admin/notes/{review_id_for(db_path, 'comment', query(db_path, 'SELECT id FROM comments WHERE body = ?', ('A reply under that comment.',))[0]['id'])}/review",
        data={"action": "approve"},
    )
    approved_tab = editor.get("/admin/notes?status=approved").get_data(as_text=True)
    assert "Comment on: Published host" in approved_tab
    assert "Reply on: Published host" in approved_tab
    assert "A reply under that comment." in approved_tab


def test_rejected_thread_hides_comment_form_from_author(db_path):
    app = make_app(db_path)
    author = app.test_client()
    signup(author, "authorone")
    pid = problem_id(db_path)
    post_note(author, pid, title="Reject this host", body="Host note.")
    tid = query(db_path, "SELECT id FROM threads WHERE title = ?", ("Reject this host",))[0]["id"]
    editor = sign_in_handle(app, "editor")
    editor.post(
        f"/admin/notes/{review_id_for(db_path, 'thread', tid)}/review",
        data={"action": "reject", "reason": "Needs a source"},
    )
    page = author.get(f"/problems/{pid}/threads/{tid}")
    html = page.get_data(as_text=True)
    assert page.status_code == 200
    assert "Reject this host" in html
    assert "Needs a source" in html
    assert "Post comment" not in html
    assert 'class="comment-form"' not in html
    blocked = author.post(
        f"/problems/{pid}/threads/{tid}/comments",
        data={"body": "Should not be accepted."},
    )
    assert blocked.status_code == 404
    assert query(db_path, "SELECT COUNT(*) AS c FROM comments WHERE body = ?", ("Should not be accepted.",))[0]["c"] == 0


def test_admin_queue_labels_times_as_art(db_path):
    from datetime import datetime, timezone

    from app.findings import art_zone

    app = make_app(db_path)
    author = app.test_client()
    signup(author, "authorone")
    post_note(author, problem_id(db_path))
    created = query(db_path, "SELECT created_at FROM threads WHERE title = ?", ("Pending clinic note",))[0]["created_at"]
    dt = datetime.fromisoformat(created.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    local = dt.astimezone(art_zone())
    hour = local.hour % 12 or 12
    ampm = "AM" if local.hour < 12 else "PM"
    stamp = f"{local.strftime('%b')} {local.day}, {local.year}, {hour}:{local.strftime('%M')} {ampm} ART"
    editor = sign_in_handle(app, "editor")
    html = editor.get("/admin/notes").get_data(as_text=True)
    assert stamp in html
    assert "UTC" not in html
    assert "Pending clinic note" in html
    assert "Review queue" in html
    assert "Reason for rejection" in html
    assert "required to reject" in html
    problem_title = query(db_path, "SELECT title FROM problems WHERE slug = ?", ("antimicrobial-resistance",))[0]["title"]
    assert problem_title in html
    problem_line = html.split('class="rq-problem"', 1)[1].split("</p>", 1)[0]
    assert problem_title in problem_line
    assert "researcher" in html
    assert "Progress Brief" not in html
    assert 'class="btn btn-reject' in html
    form = html.split("data-review-form", 1)[1].split("</form>", 1)[0]
    assert form.index(">Approve<") < form.index(">Reject<")
    assert form.index(">Reject<") < form.index("Reason for rejection")
    assert "Confirm rejection" in form
    assert ">Cancel<" in form
    assert "review_queue.js" in html
    assert "data-reject-cancel hidden" in html


def test_problem_page_renders_community_posts_heading_once(db_path):
    import re

    app = make_app(db_path)
    author = app.test_client()
    signup(author, "authorone")
    pid = problem_id(db_path)
    posted = post_note(author, pid)
    sent_html = posted.get_data(as_text=True)
    assert "sent_card.js" in sent_html
    assert 'document.getElementById("sent")' not in sent_html
    html = author.get(f"/problems/{pid}").get_data(as_text=True)
    headings = re.findall(r"<h[1-6]\b[^>]*>\s*Community posts\s*</h[1-6]>", html)
    assert headings == ['<h2 id="threads-heading">Community posts</h2>']
    assert "<h2>Add a post</h2>" in html
    form = html.split('id="new-thread"', 1)[1].split("</form>", 1)[0]
    assert 'class="req"' not in form
    assert "All fields are required unless marked optional." in form
    assert 'name="title" required' in form
    assert 'name="body" rows="5" required' in form
    assert "Source URL <span class=\"muted\">(optional)</span>" in form
    logged_out = app.test_client().get(f"/problems/{pid}").get_data(as_text=True)
    assert re.findall(r"<h[1-6]\b[^>]*>\s*Community posts\s*</h[1-6]>", logged_out) == headings
    sidebar = logged_out.split('id="new-thread"', 1)[1].split("</aside>", 1)[0]
    assert ">Log in to post</a>" not in sidebar
    assert "No account needed to write. Sign in only when you submit." in sidebar
    assert "Continue with email" in sidebar or "No account needed to write" in sidebar
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    css = (root / "app/static/style.css").read_text(encoding="utf-8")
    assert "[hidden] { display: none !important; }" in css
    assert "max-width: 640px" in css
    script = (root / "app/static/review_queue.js").read_text(encoding="utf-8")
    assert 'field.setAttribute("aria-describedby", help.id)' in script
    thread_page = author.get(f"/problems/{pid}/threads/{query(db_path, 'SELECT id FROM threads WHERE title = ?', ('Pending clinic note',))[0]['id']}").get_data(as_text=True)
    assert 'class="muted small note-date"' in thread_page
    assert "ART" in thread_page
    assert "note-date-day" not in thread_page
    assert "note-author" in thread_page
    assert "note-author-end" in thread_page
    assert "white-space: nowrap" in css
    assert ".note-author { white-space: nowrap; }" not in css
    assert "clamp(1.45rem, 5.5vw, 1.6rem)" in css


def test_author_line_keeps_last_name_word_with_role(db_path):
    app = make_app(db_path)
    author = app.test_client()
    signup(author, "longname")
    from app.db import connect

    with app.app_context():
        conn = connect(app.config["DATABASE"])
        try:
            conn.execute(
                "UPDATE users SET display_name = ?, affiliation = ? WHERE handle = ?",
                ("Alexandria Montgomery-Fitzgerald", "Sanitation Research Institute", "longname"),
            )
            conn.commit()
        finally:
            conn.close()
    pid = problem_id(db_path)
    post_note(author, pid, title="Long name note", body="A note from a long display name.")
    tid = query(db_path, "SELECT id FROM threads WHERE title = ?", ("Long name note",))[0]["id"]
    editor = sign_in_handle(app, "editor")
    review_id = review_id_for(db_path, "thread", tid)
    queue_page = editor.get("/admin/notes").get_data(as_text=True)
    editor.post(f"/admin/notes/{review_id}/review", data={"action": "approve"})
    thread_page = app.test_client().get(f"/problems/{pid}/threads/{tid}").get_data(as_text=True)
    problem_page = app.test_client().get(f"/problems/{pid}").get_data(as_text=True)
    expected = (
        '<strong>Alexandria</strong> <span class="note-author-end note-author-end-break"><strong>Montgomery-Fitzgerald</strong> '
        '<span class="badge role role-researcher">researcher</span></span>'
    )
    expected_plain = (
        'Alexandria <span class="note-author-end note-author-end-break">Montgomery-Fitzgerald '
        '<span class="badge role role-researcher">researcher</span></span>'
    )
    assert expected in thread_page
    assert expected_plain in problem_page
    assert expected_plain in queue_page
    assert "note-handle" in thread_page
    assert "Sanitation Research Institute" in thread_page


def test_reject_requires_a_reason_in_admin_and_api(db_path):
    app = make_app(db_path, REVIEW_API_TOKEN=TOKEN)
    author = app.test_client()
    signup(author, "authorone")
    pid = problem_id(db_path)
    post_note(author, pid, title="Needs a reason", body="Reject without a reason.")
    tid = query(db_path, "SELECT id FROM threads WHERE title = ?", ("Needs a reason",))[0]["id"]
    review_id = review_id_for(db_path, "thread", tid)
    editor = sign_in_handle(app, "editor")
    empty = editor.post(f"/admin/notes/{review_id}/review", data={"action": "reject", "reason": "   "})
    assert empty.status_code == 400
    html = empty.get_data(as_text=True)
    assert "Add a reason so the author knows what to change." in html
    assert query(db_path, "SELECT review_status FROM threads WHERE id = ?", (tid,))[0]["review_status"] == "pending"

    api = app.test_client()
    missing = api.post(
        f"/api/review/{review_id}/reject",
        headers=auth_header(),
        json={"reviewer": "review-agent"},
    )
    assert missing.status_code == 400
    blank = api.post(
        f"/api/review/{review_id}/reject",
        headers=auth_header(),
        json={"reviewer": "review-agent", "reason": "  "},
    )
    assert blank.status_code == 400
    assert query(db_path, "SELECT status FROM community_reviews WHERE id = ?", (review_id,))[0]["status"] == "pending"


def test_author_pending_notes_count_in_filter_tabs(db_path):
    app = make_app(db_path)
    author = app.test_client()
    signup(author, "authorone")
    pid = problem_id(db_path)
    before = author.get(f"/problems/{pid}").get_data(as_text=True)
    post_note(author, pid, title="Counted pending note", body="This pending note should count.")
    html = author.get(f"/problems/{pid}").get_data(as_text=True)
    public = app.test_client().get(f"/problems/{pid}").get_data(as_text=True)
    assert "Counted pending note" in html
    assert "Counted pending note" not in public
    import re

    def all_count(page):
        match = re.search(r"All \((\d+)\)", page.split("Filter threads by type", 1)[1])
        assert match
        return int(match.group(1))

    assert all_count(html) == all_count(before) + 1
    assert all_count(public) == all_count(before)


def test_review_api_csrf_exemption_does_not_cover_other_posts(db_path):
    app = make_app(db_path, REVIEW_API_TOKEN=TOKEN, CSRF_ENABLED=True)
    client = app.test_client()
    assert client.post("/api/review/1/approve", headers=auth_header(), json={"reviewer": "review-agent"}).status_code in (404, 409)
    assert client.post("/login", data={"email": "nobody@example.org", "password": "wrong-password"}).status_code == 400
