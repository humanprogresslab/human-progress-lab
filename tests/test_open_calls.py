"""Open calls: schema, idempotent seeding, detail-page flow, next= safety, index page."""
import re
import sqlite3
from urllib.parse import parse_qs, unquote, urlparse

import pytest

from app import create_app
from app.config import TestConfig
from app.db import SCHEMA_VERSION, adapt_sql
from app.open_calls_seed import OPEN_CALL_PROMPTS
from conftest import query


def make_app(db_path, **kw):
    kw.setdefault("SEED_SAMPLE_DATA", True)
    return create_app(TestConfig, DATABASE=str(db_path), **kw)


def signup(client, handle="writer"):
    return client.post("/signup", data={
        "email": f"{handle}@example.org", "handle": handle, "display_name": handle.title(),
        "role_type": "researcher", "password": "password123", "password_confirm": "password123",
    })


def calls_for(db_path, slug):
    return query(
        db_path,
        "SELECT oc.* FROM open_calls oc JOIN problems p ON p.id = oc.problem_id WHERE p.slug = ? ORDER BY oc.id",
        (slug,),
    )


def problem_id_for(db_path, slug):
    return query(db_path, "SELECT id FROM problems WHERE slug = ?", (slug,))[0]["id"]


# ------------------------------------------------------------------ schema + seed

def test_schema_version_bumped_to_15():
    assert SCHEMA_VERSION == 15


def test_schema_and_seed(db_path):
    make_app(db_path)
    cols = {r["name"] for r in query(db_path, "PRAGMA table_info(open_calls)")}
    assert {"id", "problem_id", "title", "brief_hint", "status", "claimed_by_user_id",
            "linked_thread_id", "created_at"} <= cols
    indexes = {r["name"] for r in query(db_path, "SELECT name FROM sqlite_master WHERE type = 'index'")}
    assert {"idx_open_calls_problem_status", "idx_open_calls_status_created"} <= indexes
    assert query(db_path, "SELECT value FROM schema_meta WHERE key = 'schema_version'")[0][0] == "15"

    problems = query(db_path, "SELECT id, slug, priority FROM problems")
    assert len(problems) >= 56
    for p in problems:
        rows = query(db_path, "SELECT * FROM open_calls WHERE problem_id = ?", (p["id"],))
        assert 2 <= len(rows) <= 3, p["slug"]
        from app.seed_accepted_catalog_batch_007 import NEW_PROBLEM_SLUGS
        from app.seed_accepted_catalog_obesity_glp1 import (
            NEW_PROBLEM_SLUGS as OBESITY_GLP1_SLUGS,
        )
        from app.seed_accepted_catalog_cancer_vaccines import (
            NEW_PROBLEM_SLUGS as CANCER_VACCINES_SLUGS,
        )
        if (
            p["slug"] in NEW_PROBLEM_SLUGS
            or p["slug"] in OBESITY_GLP1_SLUGS
            or p["slug"] in CANCER_VACCINES_SLUGS
        ):
            assert all(r["status"] == "open" and r["brief_hint"] == "" for r in rows)
        else:
            assert all(r["status"] == "open" and r["brief_hint"] for r in rows)
        assert p["slug"] in OPEN_CALL_PROMPTS


def test_critical_and_high_prompts_are_tailored(db_path):
    make_app(db_path)
    rows = query(db_path, "SELECT slug, priority FROM problems WHERE priority IN ('Critical', 'High')")
    assert len(rows) >= 9
    expectations = {
        "antimicrobial-resistance": "antibiotic",
        "long-duration-energy-storage": "storage",
        "screening-synthetic-dna-orders-to-prevent-the-misuse-of-dangerous-pathogens": "screening",
    }
    for slug, word in expectations.items():
        titles = " ".join(r["title"].lower() for r in calls_for(db_path, slug))
        assert word in titles
    # No bland boilerplate on Critical/High problems.
    for p in rows:
        for r in calls_for(db_path, p["slug"]):
            assert not r["title"].startswith("What is the main bottleneck holding back progress on")


def test_init_db_twice_is_idempotent_and_preserves_answered(db_path):
    app = make_app(db_path)
    before = [tuple(r) for r in query(db_path, "SELECT * FROM open_calls ORDER BY id")]
    conn = sqlite3.connect(db_path)
    conn.execute("UPDATE open_calls SET status = 'answered', claimed_by_user_id = NULL WHERE id = ?", (before[0][0],))
    conn.execute("UPDATE open_calls SET status = 'claimed' WHERE id = ?", (before[1][0],))
    conn.commit()
    conn.close()
    snapshot = [tuple(r) for r in query(db_path, "SELECT * FROM open_calls ORDER BY id")]
    with app.app_context():
        from app.db import init_db
        init_db()
        init_db()
    make_app(db_path)  # a fresh startup also re-runs init_db
    after = [tuple(r) for r in query(db_path, "SELECT * FROM open_calls ORDER BY id")]
    assert after == snapshot
    assert len(after) == len(before)


def test_problem_added_later_gets_fallback_prompts(db_path):
    app = make_app(db_path)
    conn = sqlite3.connect(db_path)
    conn.execute(
        "INSERT INTO problems (slug, title, description, domain, status, priority, created_at, updated_at) "
        "VALUES ('brand-new-problem', 'A brand new problem', '', 'Health', 'Open', 'Medium', '2026-01-01', '2026-01-01')"
    )
    conn.commit()
    conn.close()
    with app.app_context():
        from app.db import init_db
        init_db()
    rows = calls_for(db_path, "brand-new-problem")
    assert len(rows) == 2
    assert all("A brand new problem" in r["title"] for r in rows)


def test_open_calls_sql_is_postgres_compatible():
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent / "app"
    for name in ("db.py", "open_calls.py"):
        src = (root / name).read_text()
        for stmt in re.findall(r'"([^"\n]*(?:open_calls)[^"\n]*)"', src):
            adapted = adapt_sql(stmt, "postgres")
            assert "AUTOINCREMENT" not in adapted.upper() or "CREATE TABLE" in adapted.upper()
            assert "INSERT OR REPLACE" not in adapted.upper()
    # Postgres schema uses SERIAL and portable checks.
    db_src = (root / "db.py").read_text()
    pg_block = db_src[db_src.index("PG_SCHEMA_STATEMENTS"):]
    assert "CREATE TABLE IF NOT EXISTS open_calls" in pg_block
    assert "id                 SERIAL PRIMARY KEY" in pg_block


# ------------------------------------------------------------------ detail page + composer

def test_detail_page_renders_open_calls(db_path):
    app = make_app(db_path)
    html = app.test_client().get("/problems/antimicrobial-resistance").data.decode()
    assert "Open questions on this problem" in html
    assert html.index('id="open-calls"') < html.index('id="existing-work"')
    assert html.index('id="existing-work"') < html.index('id="discussions"')
    assert html.index('id="media"') < html.index('id="open-calls"')
    assert html.index('id="cite"') < html.index('id="discussions"')
    for r in calls_for(db_path, "antimicrobial-resistance"):
        assert r["title"] in html
        assert r["brief_hint"] in html
    assert "Answer this question" in html


def test_signed_in_composer_prefills_from_call(db_path):
    app = make_app(db_path)
    client = app.test_client()
    signup(client)
    call = calls_for(db_path, "antimicrobial-resistance")[1]
    html = client.get(f"/problems/antimicrobial-resistance?call_id={call['id']}#new-thread").data.decode()
    assert "Answering open question" in html
    assert f'name="open_call_id" value="{call["id"]}"' in html
    assert f'value="{call["title"]}"' in html
    assert "Clear" in html
    select = html[html.index('id="thread-type-select"'):]
    select = select[:select.index("</select>")]
    selected = re.search(r'<option value="(\w+)" selected>', select)
    assert selected and selected.group(1) == "existing_work"


def test_prefill_ignores_call_from_other_problem_or_answered(db_path):
    app = make_app(db_path)
    client = app.test_client()
    signup(client)
    other = calls_for(db_path, "long-duration-energy-storage")[0]
    html = client.get(f"/problems/antimicrobial-resistance?call_id={other['id']}").data.decode()
    assert "Answering open question" not in html
    assert 'name="open_call_id"' not in html
    html = client.get("/problems/antimicrobial-resistance?call_id=abc").data.decode()
    assert 'name="open_call_id"' not in html


def test_submitting_thread_answers_call_and_links_thread(db_path):
    app = make_app(db_path)
    client = app.test_client()
    signup(client)
    pid = problem_id_for(db_path, "antimicrobial-resistance")
    call = calls_for(db_path, "antimicrobial-resistance")[0]
    r = client.post(f"/problems/{pid}/threads", data={
        "thread_type": "progress_update", "title": call["title"],
        "body": "Evidence summary with sources.", "open_call_id": str(call["id"]),
    })
    assert r.status_code == 302
    row = query(db_path, "SELECT * FROM open_calls WHERE id = ?", (call["id"],))[0]
    assert row["status"] != "answered"
    thread = query(db_path, "SELECT id, user_id FROM threads WHERE title = ?", (call["title"],))[0]
    assert row["linked_thread_id"] is None
    assert "/problems/" in r.headers["Location"]
    assert "posted=1" in r.headers["Location"]

    html = client.get("/problems/antimicrobial-resistance").data.decode()
    assert "Pending review" in html
    assert f'/problems/antimicrobial-resistance/threads/{thread["id"]}' in html
    assert "Only you can see this until a reviewer approves it." in html

    review_id = query(db_path, "SELECT id FROM community_reviews WHERE item_type = 'thread' AND item_id = ?", (thread["id"],))[0]["id"]
    from app.review import decide
    app = make_app(db_path)
    with app.app_context():
        ok, _message = decide(review_id, "approve", "editor")
    assert ok
    row = query(db_path, "SELECT * FROM open_calls WHERE id = ?", (call["id"],))[0]
    assert row["status"] == "answered"
    assert row["linked_thread_id"] == thread["id"]
    assert row["claimed_by_user_id"] == thread["user_id"]
    html = client.get("/problems/antimicrobial-resistance").data.decode()
    assert "Read note" in html

    # A second answer is rejected and does not create another thread.
    before = query(db_path, "SELECT COUNT(*) AS c FROM threads")[0]["c"]
    r = client.post(f"/problems/{pid}/threads", data={
        "thread_type": "discussion", "title": "Second try", "body": "Body", "open_call_id": str(call["id"]),
    }, follow_redirects=True)
    assert b"already been answered" in r.data
    assert query(db_path, "SELECT COUNT(*) AS c FROM threads")[0]["c"] == before


def test_call_from_another_problem_is_rejected(db_path):
    app = make_app(db_path)
    client = app.test_client()
    signup(client)
    pid = problem_id_for(db_path, "antimicrobial-resistance")
    other = calls_for(db_path, "long-duration-energy-storage")[0]
    before = query(db_path, "SELECT COUNT(*) AS c FROM threads")[0]["c"]
    r = client.post(f"/problems/{pid}/threads", data={
        "thread_type": "discussion", "title": "Wrong problem", "body": "Body", "open_call_id": str(other["id"]),
    }, follow_redirects=True)
    assert b"could not be found on this problem" in r.data
    assert query(db_path, "SELECT COUNT(*) AS c FROM threads")[0]["c"] == before
    assert query(db_path, "SELECT status FROM open_calls WHERE id = ?", (other["id"],))[0]["status"] == "open"


def test_thread_without_call_still_works(db_path):
    app = make_app(db_path)
    client = app.test_client()
    signup(client)
    pid = problem_id_for(db_path, "antimicrobial-resistance")
    r = client.post(f"/problems/{pid}/threads", data={
        "thread_type": "discussion", "title": "Plain thread", "body": "Body",
    })
    assert r.status_code == 302
    assert query(db_path, "SELECT COUNT(*) AS c FROM open_calls WHERE status = 'answered'")[0]["c"] == 0


# ------------------------------------------------------------------ signed-out flow + next safety

def test_signed_out_write_links_go_to_signup_with_next(db_path):
    app = make_app(db_path)
    client = app.test_client()
    html = client.get("/problems/antimicrobial-resistance").data.decode()
    links = re.findall(r'href="([^"]+)"[^>]*>Answer this question', html)
    assert links
    for link in links:
        parsed = urlparse(link.replace("&amp;", "&"))
        assert parsed.path == "/signup"
        nxt = parse_qs(parsed.query)["next"][0]
        assert nxt.startswith("/problems/antimicrobial-resistance?question_id=")
        assert nxt.endswith("#new-thread")


def _next_from(location):
    return parse_qs(urlparse(location).query).get("next", [None])[0]


def test_signup_returns_to_prefilled_composer(db_path):
    app = make_app(db_path)
    client = app.test_client()
    call = calls_for(db_path, "antimicrobial-resistance")[0]
    target = f"/problems/antimicrobial-resistance?call_id={call['id']}#new-thread"
    page = client.get("/signup", query_string={"next": target}).data.decode()
    assert f'name="next" value="{target}"' in page
    assert "next=" + target.replace("?", "%3F").replace("#", "%23") in page or "next=" in page
    r = client.post("/signup", data={
        "email": "new@example.org", "handle": "newbie", "display_name": "New", "role_type": "builder",
        "password": "password123", "password_confirm": "password123", "next": target,
    })
    assert r.status_code == 302
    assert r.headers["Location"] == target
    html = client.get(target.split("#")[0]).data.decode()
    assert "Answering open question" in html
    assert f'name="open_call_id" value="{call["id"]}"' in html


def test_login_returns_to_prefilled_composer(db_path):
    app = make_app(db_path)
    signup(app.test_client(), "member")
    client = app.test_client()
    call = calls_for(db_path, "long-duration-energy-storage")[0]
    target = f"/problems/long-duration-energy-storage?call_id={call['id']}#new-thread"
    r = client.post("/login", data={"email": "member", "password": "password123", "next": target})
    assert r.status_code == 302
    assert r.headers["Location"] == target


EVIL = ["https://evil.com", "//evil.com", "/\\evil.com", "http://evil.com/x", "\\\\evil.com", "/\t/evil.com", "javascript:alert(1)"]


@pytest.mark.parametrize("evil", EVIL)
def test_open_redirects_rejected_on_signup_and_login(db_path, evil):
    app = make_app(db_path)
    client = app.test_client()
    for path in ("/signup", "/login"):
        page = client.get(path, query_string={"next": evil}).data.decode()
        # The auth form and the signup<->login toggle must not carry an unsafe next.
        # (The footer's newsletter form echoes the current URL as its own next, and
        # /subscribe validates it with safe_next before redirecting.)
        auth_next = re.findall(r'<input type="hidden" name="next" value="([^"]*)">', page)
        assert auth_next and auth_next[0] in ("", "/"), (path, evil, auth_next)  # safe_next maps an empty fallback to "/"
        toggles = re.findall(r'href="(/(?:login|signup)[^"]*)"', page)
        for t in toggles:
            carried = parse_qs(urlparse(t.replace("&amp;", "&")).query).get("next", [""])[0]
            assert carried in ("", "/"), (path, evil, t)
    r = client.post("/signup", data={
        "email": "redir@example.org", "handle": "redir", "display_name": "R", "role_type": "curious",
        "password": "password123", "password_confirm": "password123", "next": evil,
    })
    assert r.status_code == 302
    loc = r.headers["Location"]
    assert "evil" not in loc and not loc.startswith("//") and urlparse(loc).scheme == ""
    client.post("/logout")
    r = client.post("/login", data={"email": "redir", "password": "password123", "next": evil})
    assert r.status_code == 302
    loc = r.headers["Location"]
    assert "evil" not in loc and not loc.startswith("//") and urlparse(loc).scheme == ""


def test_next_passes_between_signup_and_login(db_path):
    app = make_app(db_path)
    client = app.test_client()
    target = "/problems/antimicrobial-resistance?call_id=1#new-thread"
    signup_page = client.get("/signup", query_string={"next": target}).data.decode()
    login_link = re.search(r'href="(/login\?[^"]+)"', signup_page).group(1).replace("&amp;", "&")
    assert unquote(_next_from(login_link)) == target
    login_page = client.get("/login", query_string={"next": target}).data.decode()
    back = re.search(r'href="(/signup\?[^"]+)"', login_page).group(1).replace("&amp;", "&")
    assert unquote(_next_from(back)) == target


# ------------------------------------------------------------------ index page

def test_open_calls_index_and_filters(db_path):
    app = make_app(db_path)
    client = app.test_client()
    r = client.get("/open-questions")
    assert r.status_code == 200
    html = r.data.decode()
    total_open = query(db_path, "SELECT COUNT(*) AS c FROM open_calls WHERE status = 'open'")[0]["c"]
    assert f"{total_open} open question" in html
    assert 'rel="canonical"' in html

    health = query(db_path, "SELECT COUNT(*) AS c FROM open_calls oc JOIN problems p ON p.id = oc.problem_id WHERE p.domain = 'Health'")[0]["c"]
    html = client.get("/open-questions", query_string={"domain": "Health", "status": "all"}).data.decode()
    assert f"{health} question" in html
    shown = set(re.findall(r'<span class="eyebrow-domain">([^<]+)</span>', html))
    assert shown == {"Health"}

    call = calls_for(db_path, "antimicrobial-resistance")[0]
    conn = sqlite3.connect(db_path)
    conn.execute("UPDATE open_calls SET status = 'answered' WHERE id = ?", (call["id"],))
    conn.commit()
    conn.close()
    html = client.get("/open-questions", query_string={"status": "answered"}).data.decode()
    assert call["title"] in html
    assert "1 answered question" in html
    html = client.get("/open-questions").data.decode()
    assert call["title"] not in html
    # Unknown filters fall back safely.
    assert client.get("/open-questions", query_string={"status": "bogus", "domain": "Nope"}).status_code == 200


def test_open_calls_linked_from_nav_footer_and_catalog(db_path):
    app = make_app(db_path)
    html = app.test_client().get("/").data.decode()
    assert html.count('href="/open-questions"') >= 3


def test_detail_pages_do_not_500_for_every_problem(db_path):
    app = make_app(db_path)
    client = app.test_client()
    for r in query(db_path, "SELECT slug FROM problems"):
        assert client.get(f"/problems/{r['slug']}").status_code == 200
