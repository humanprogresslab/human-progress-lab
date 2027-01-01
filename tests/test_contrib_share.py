"""Add your work, approval notices, share step, and shared-post landing."""
from __future__ import annotations

from app import create_app
from app.config import TestConfig
from app.contrib import share_prefill_text, x_weighted_length
from conftest import query

SLUG = "eliminating-cervical-cancer-through-hpv-vaccination-and-screening"
EXAMPLE_LINK = (
    "https://human-progress-lab.com/problems/"
    "eliminating-cervical-cancer-through-hpv-vaccination-and-screening#post-214"
)
EXAMPLE_TEXT = (
    "I added our HPV self-sampling pilot to the Eliminating cervical cancer with "
    "HPV vaccination, screening, and early treatment page on Human Progress Lab, "
    "a public tracker of where progress on humanity's hardest problems stands. "
    f"{EXAMPLE_LINK} @1000problemsai"
)


def make_app(db_path, **kw):
    kw.setdefault("SEED_SAMPLE_DATA", True)
    kw.setdefault("ADMIN_HANDLES", "editor")
    kw.setdefault("SITE_URL", "https://human-progress-lab.com")
    kw.setdefault("PUBLIC_BASE_URL", "https://human-progress-lab.com")
    return create_app(TestConfig, DATABASE=str(db_path), **kw)


def signup(client, handle, name=None):
    return client.post("/signup", data={
        "email": f"{handle}@example.org",
        "handle": handle,
        "display_name": name or handle.title(),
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


def problem_id(db_path, slug=SLUG):
    return query(db_path, "SELECT id FROM problems WHERE slug = ?", (slug,))[0]["id"]


def post_note(client, pid, title, body, thread_type="existing_work"):
    return client.post(
        f"/problems/{pid}/threads",
        data={
            "thread_type": thread_type,
            "title": title,
            "body": body,
            "source_url": "https://example.org/hpv-self-sampling-pilot",
        },
        follow_redirects=True,
    )


def approve(app, db_path, thread_id):
    editor = sign_in_handle(app, "editor")
    review_id = query(
        db_path,
        "SELECT id FROM community_reviews WHERE item_type = 'thread' AND item_id = ?",
        (thread_id,),
    )[0]["id"]
    editor.post(f"/admin/notes/{review_id}/review", data={"action": "approve"})


def reject(app, db_path, thread_id, reason):
    editor = sign_in_handle(app, "editor")
    review_id = query(
        db_path,
        "SELECT id FROM community_reviews WHERE item_type = 'thread' AND item_id = ?",
        (thread_id,),
    )[0]["id"]
    editor.post(
        f"/admin/notes/{review_id}/review",
        data={"action": "reject", "reason": reason},
    )


def test_example_share_text_counts_url_as_23():
    assert len(EXAMPLE_LINK) == 114
    assert x_weighted_length(EXAMPLE_TEXT) == 265
    built = share_prefill_text(
        "our HPV self-sampling pilot",
        "Eliminating cervical cancer with HPV vaccination, screening, and early treatment",
        EXAMPLE_LINK,
    )
    assert built == EXAMPLE_TEXT
    assert x_weighted_length(built) == 265


def test_over_limit_prefill_shortens_problem_title_and_keeps_handle():
    long_title = (
        "Eliminating cervical cancer with HPV vaccination, screening, and early treatment "
        "across every district clinic and outreach camp in the region"
    )
    text = share_prefill_text("our HPV self-sampling pilot", long_title, EXAMPLE_LINK)
    assert x_weighted_length(text) <= 280
    assert EXAMPLE_LINK in text
    assert "@1000problemsai" in text
    assert "…" in text
    assert long_title not in text


def test_add_your_work_button_and_empty_state(db_path):
    app = make_app(db_path)
    html = app.test_client().get(f"/problems/{SLUG}").get_data(as_text=True)
    assert 'id="add-your-work"' in html
    assert ">Add your work</a>" in html
    assert "Write it, sign in with one tap, we review it, and it’s credited to you." in html
    assert f'href="/problems/{SLUG}?type=existing_work#new-thread"' in html
    assert "<h2>Add a post</h2>" in html
    empty_slug = query(
        db_path,
        "SELECT p.slug FROM problems p "
        "WHERE NOT EXISTS (SELECT 1 FROM threads t WHERE t.problem_id = p.id AND t.deleted_at IS NULL) "
        "ORDER BY p.id LIMIT 1",
    )[0]["slug"]
    empty = app.test_client().get(f"/problems/{empty_slug}").get_data(as_text=True)
    assert "No posts yet. Be the first to add your work." in empty
    empty_block = empty.split('class="card empty"', 1)[1].split("</div>", 1)[0]
    assert "Add a post" not in empty_block
    assert "Add your work" not in empty_block


def test_existing_work_preset_opens_write_first_form(db_path):
    app = make_app(db_path)
    html = app.test_client().get(
        f"/problems/{SLUG}", query_string={"type": "existing_work"}
    ).get_data(as_text=True)
    form = html.split('id="new-thread"', 1)[1]
    assert "<h2>Add your work</h2>" in form
    assert 'value="existing_work" selected' in form
    assert "Set to Existing work because you chose Add your work. You can change it." in form
    assert ">Add your work</button>" in form
    assert "No account needed to write. Sign in only when you submit." in form


def test_sent_card_says_usually_within_a_few_hours(db_path):
    app = make_app(db_path)
    author = app.test_client()
    signup(author, "amaraokafor", "Amara Okafor")
    pid = problem_id(db_path)
    html = post_note(
        author, pid,
        "Self-sampling kits doubled screening in our district",
        "We gave HPV self-sampling kits to community health workers.",
    ).get_data(as_text=True)
    card = html.split('class="sent-card"', 1)[1].split("</section>", 1)[0]
    assert "Usually within a few hours." in card
    assert "by email" not in card.lower()


def test_approved_banner_share_step_and_dismissal(db_path):
    app = make_app(db_path)
    author = app.test_client()
    signup(author, "amaraokafor", "Amara Okafor")
    pid = problem_id(db_path)
    title = "Self-sampling kits doubled screening in our district"
    post_note(author, pid, title, "Pilot details.")
    tid = query(db_path, "SELECT id FROM threads WHERE title = ?", (title,))[0]["id"]
    approve(app, db_path, tid)

    html = author.get(f"/problems/{SLUG}").get_data(as_text=True)
    assert "Your note is live on" in html
    assert title in html
    assert "Share it" in html
    assert f'href="#post-{tid}"' in html
    assert f'id="post-{tid}"' in html
    assert 'aria-label="Dismiss: your note is live"' in html
    assert "mailto:" not in html

    banner_share = author.get(
        f"/problems/{SLUG}", query_string={"share": str(tid)}
    ).get_data(as_text=True)
    assert "Edit the text if you like, then share it or copy the link." in banner_share

    share = author.get(
        f"/problems/{SLUG}", query_string={"share": "1"}
    ).get_data(as_text=True)
    assert 'id="share"' in share
    assert "Share your note" in share
    assert "Edit the text if you like, then share it or copy the link." in share
    assert "Opened from your email" not in share
    assert "Share on X" in share
    assert "Share on LinkedIn" in share
    assert "Copy link" in share
    assert "/ 280 on X" in share
    assert "https://x.com/intent/post?text=" in share
    assert "linkedin.com/sharing/share-offsite/" in share
    assert f"#post-{tid}" in share
    assert 'property="og:image"' in share
    assert "/og/problems/" in share
    assert "?v=" in share
    assert "https://" in share.split('property="og:image"', 1)[1][:200]

    dismissed = author.post(
        f"/problems/{SLUG}/notes/{tid}/dismiss-notice",
        data={"kind": "approved"},
        follow_redirects=True,
    )
    assert "Your note is live on" not in dismissed.get_data(as_text=True)
    again = author.get(f"/problems/{SLUG}").get_data(as_text=True)
    assert "Your note is live on" not in again


def test_rejected_banner_prefills_new_note(db_path):
    app = make_app(db_path)
    author = app.test_client()
    signup(author, "amaraokafor", "Amara Okafor")
    pid = problem_id(db_path)
    title = "Self-sampling kits doubled screening in our district"
    body = "Pilot details without a district."
    post_note(author, pid, title, body)
    tid = query(db_path, "SELECT id FROM threads WHERE title = ?", (title,))[0]["id"]
    reason = "Please add the source of the figures."
    reject(app, db_path, tid, reason)

    html = author.get(f"/problems/{SLUG}").get_data(as_text=True)
    assert "Your note wasn’t published this time" in html
    assert reason in html
    assert "To fix it: update the title, details, or Source URL, then write a new note." in html
    assert "Write a new note" in html
    assert 'aria-label="Dismiss: your note was not published"' in html

    form = author.get(
        f"/problems/{SLUG}", query_string={"rewrite": tid}
    ).get_data(as_text=True)
    composer = form.split('id="new-thread"', 1)[1]
    assert title in composer
    assert body in composer
    assert "https://example.org/hpv-self-sampling-pilot" in composer

    post_note(author, pid, title + " revised", body + " District A, 2026.")
    rows = query(db_path, "SELECT id, review_status FROM threads WHERE title LIKE ?", (title + "%",))
    assert len(rows) == 2
    assert {row["review_status"] for row in rows} == {"rejected", "pending"}


def test_shared_post_landing_is_public_without_login_wall(db_path):
    app = make_app(db_path)
    author = app.test_client()
    signup(author, "amaraokafor", "Amara Okafor")
    pid = problem_id(db_path)
    title = "Self-sampling kits doubled screening in our district"
    post_note(author, pid, title, "Pilot details.")
    tid = query(db_path, "SELECT id FROM threads WHERE title = ?", (title,))[0]["id"]
    approve(app, db_path, tid)

    visitor = app.test_client()
    html = visitor.get(f"/problems/{SLUG}").get_data(as_text=True)
    assert f'id="post-{tid}"' in html
    assert "Working on this too?" in html
    assert "Add your work →" in html
    post = html.split(f'id="post-{tid}"', 1)[1].split("</article>", 1)[0]
    assert title in post
    assert "Working on this too?" in post
    assert "Amara" in html
    assert "Okafor" in html
    assert 'property="og:image"' in html
    image = html.split('property="og:image" content="', 1)[1].split('"', 1)[0]
    assert image.startswith("https://human-progress-lab.com/og/problems/")
    assert "?v=" in image
    share = visitor.get(
        f"/problems/{SLUG}", query_string={"share": "1"}
    ).get_data(as_text=True)
    assert 'id="share"' not in share
    assert "Share your note" not in share
