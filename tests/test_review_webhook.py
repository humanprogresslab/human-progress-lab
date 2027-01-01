"""Review webhook: signed payload, exact JSON, and submission isolation."""
from __future__ import annotations

import hashlib
import hmac
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from app import create_app
from app.config import TestConfig
from app.review_webhook import payload_bytes, sign_body
from conftest import query

SLUG = "antimicrobial-resistance"
SECRET = "webhook-test-secret"


class Recorder:
    def __init__(self):
        self.requests = []
        self.status = 200
        self.delay = 0.0
        self.lock = threading.Lock()


def make_handler(recorder: Recorder):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(length)
            if recorder.delay:
                time.sleep(recorder.delay)
            with recorder.lock:
                recorder.requests.append({
                    "body": body,
                    "headers": {k: v for k, v in self.headers.items()},
                    "path": self.path,
                })
            self.send_response(recorder.status)
            self.end_headers()
            self.wfile.write(b"ok")

        def log_message(self, format, *args):
            return

    return Handler


def start_server(recorder: Recorder):
    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(recorder))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address
    return server, f"http://{host}:{port}/hook"


def make_app(db_path, url, **kw):
    kw.setdefault("SEED_SAMPLE_DATA", True)
    kw.setdefault("REVIEW_WEBHOOK_URL", url)
    kw.setdefault("REVIEW_WEBHOOK_SECRET", SECRET)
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


def test_payload_keys_are_exact():
    raw = payload_bytes(12, "note", "2027-01-01T00:00:00Z")
    assert json.loads(raw) == {
        "id": 12,
        "type": "note",
        "created_at": "2027-01-01T00:00:00Z",
    }
    assert list(json.loads(raw).keys()) == ["id", "type", "created_at"]
    signature = sign_body(SECRET, raw)
    expected = hmac.new(SECRET.encode(), raw, hashlib.sha256).hexdigest()
    assert signature == f"sha256={expected}"


def test_pending_note_posts_signed_webhook(db_path):
    recorder = Recorder()
    server, url = start_server(recorder)
    try:
        app = make_app(db_path, url)
        client = app.test_client()
        signup(client, "webhookauthor")
        pid = query(db_path, "SELECT id FROM problems WHERE slug = ?", (SLUG,))[0]["id"]
        response = client.post(
            f"/problems/{pid}/threads",
            data={
                "thread_type": "discussion",
                "title": "Webhook note",
                "body": "Pending body for the webhook.",
            },
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert "Sent for review" in response.get_data(as_text=True)
        assert len(recorder.requests) == 1
        posted = recorder.requests[0]
        payload = json.loads(posted["body"])
        review = query(
            db_path,
            "SELECT id, created_at FROM community_reviews WHERE item_type = 'thread'",
        )[0]
        assert payload == {
            "id": review["id"],
            "type": "note",
            "created_at": review["created_at"],
        }
        assert set(payload) == {"id", "type", "created_at"}
        signature = posted["headers"].get("X-Hub-Signature-256")
        expected = "sha256=" + hmac.new(SECRET.encode(), posted["body"], hashlib.sha256).hexdigest()
        assert signature == expected
        blob = posted["body"].decode()
        assert "webhookauthor" not in blob
        assert "example.org" not in blob
        assert "Pending body" not in blob
    finally:
        server.shutdown()


def test_webhook_timeout_and_http_500_do_not_block_submission(db_path):
    recorder = Recorder()
    recorder.status = 500
    recorder.delay = 3.0
    server, url = start_server(recorder)
    try:
        app = make_app(db_path, url)
        client = app.test_client()
        signup(client, "timeoutauthor")
        pid = query(db_path, "SELECT id FROM problems WHERE slug = ?", (SLUG,))[0]["id"]
        started = time.monotonic()
        response = client.post(
            f"/problems/{pid}/threads",
            data={
                "thread_type": "discussion",
                "title": "Timeout note",
                "body": "Should still be saved.",
            },
            follow_redirects=True,
        )
        elapsed = time.monotonic() - started
        assert response.status_code == 200
        assert "Sent for review" in response.get_data(as_text=True)
        row = query(db_path, "SELECT review_status FROM threads WHERE title = ?", ("Timeout note",))[0]
        assert row["review_status"] == "pending"
        assert elapsed < 2.8
    finally:
        server.shutdown()


def test_unset_webhook_env_does_nothing(db_path):
    recorder = Recorder()
    server, url = start_server(recorder)
    try:
        app = make_app(db_path, "", REVIEW_WEBHOOK_SECRET="")
        client = app.test_client()
        signup(client, "nowebhook")
        pid = query(db_path, "SELECT id FROM problems WHERE slug = ?", (SLUG,))[0]["id"]
        response = client.post(
            f"/problems/{pid}/threads",
            data={
                "thread_type": "discussion",
                "title": "No webhook note",
                "body": "Env is unset.",
            },
            follow_redirects=True,
        )
        assert response.status_code == 200
        time.sleep(0.2)
        assert recorder.requests == []
        assert query(db_path, "SELECT review_status FROM threads WHERE title = ?", ("No webhook note",))[0]["review_status"] == "pending"
    finally:
        server.shutdown()


def test_pending_answer_webhook_type(db_path):
    recorder = Recorder()
    server, url = start_server(recorder)
    try:
        app = make_app(db_path, url)
        client = app.test_client()
        signup(client, "answerauthor")
        pid = query(db_path, "SELECT id FROM problems WHERE slug = ?", (SLUG,))[0]["id"]
        call = query(
            db_path,
            "SELECT id FROM open_calls WHERE problem_id = ? ORDER BY id LIMIT 1",
            (pid,),
        )
        assert call
        response = client.post(
            f"/problems/{pid}/threads",
            data={
                "thread_type": "discussion",
                "title": "Answer note",
                "body": "Pending answer body.",
                "open_call_id": str(call[0]["id"]),
            },
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert recorder.requests
        payload = json.loads(recorder.requests[-1]["body"])
        assert payload["type"] == "answer"
        assert set(payload) == {"id", "type", "created_at"}
    finally:
        server.shutdown()


def test_comment_and_reply_webhook_types(db_path):
    recorder = Recorder()
    server, url = start_server(recorder)
    try:
        app = make_app(db_path, url, ADMIN_HANDLES="editor")
        author = app.test_client()
        signup(author, "hostauthor")
        pid = query(db_path, "SELECT id FROM problems WHERE slug = ?", (SLUG,))[0]["id"]
        author.post(
            f"/problems/{pid}/threads",
            data={"thread_type": "discussion", "title": "Host", "body": "Host body."},
        )
        tid = query(db_path, "SELECT id FROM threads WHERE title = ?", ("Host",))[0]["id"]
        from app.db import connect
        with app.app_context():
            conn = connect(app.config["DATABASE"])
            try:
                row = conn.execute("SELECT id FROM users WHERE handle = ?", ("editor",)).fetchone()
                if row is None:
                    cur = conn.execute(
                        "INSERT INTO users (email, handle, display_name, password_hash, role_type) "
                        "VALUES (?, ?, ?, 'unused', 'researcher')",
                        ("editor@example.org", "editor", "Editor"),
                    )
                    conn.commit()
                    editor_id = cur.lastrowid
                else:
                    editor_id = row["id"]
            finally:
                conn.close()
        editor = app.test_client()
        with editor.session_transaction() as sess:
            sess["user_id"] = editor_id
        review_id = query(
            db_path, "SELECT id FROM community_reviews WHERE item_id = ? AND item_type = 'thread'", (tid,)
        )[0]["id"]
        editor.post(f"/admin/notes/{review_id}/review", data={"action": "approve"})
        recorder.requests.clear()

        commenter = app.test_client()
        signup(commenter, "commenterone")
        commenter.post(
            f"/problems/{pid}/threads/{tid}/comments",
            data={"body": "A pending comment."},
        )
        assert recorder.requests[-1]
        payload = json.loads(recorder.requests[-1]["body"])
        assert payload["type"] == "comment"
        cid = query(db_path, "SELECT id FROM comments WHERE body = ?", ("A pending comment.",))[0]["id"]
        comment_review = query(
            db_path, "SELECT id FROM community_reviews WHERE item_type = 'comment' AND item_id = ?", (cid,)
        )[0]["id"]
        editor.post(f"/admin/notes/{comment_review}/review", data={"action": "approve"})

        commenter.post(
            f"/problems/{pid}/threads/{tid}/comments",
            data={"body": "A pending reply.", "parent_id": str(cid)},
        )
        payload = json.loads(recorder.requests[-1]["body"])
        assert payload["type"] == "reply"
        assert set(payload) == {"id", "type", "created_at"}
    finally:
        server.shutdown()
