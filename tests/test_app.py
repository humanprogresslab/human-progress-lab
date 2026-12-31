import sqlite3

from app import create_app
from app.config import TestConfig
from app.db import init_db
from conftest import ensure_signed_in, query, without_jsonld


def create_problem(client, title="Test problem", **extra):
    ensure_signed_in(client)
    data = {"title": title, "description": "A description", "domain": "Health",
            "status": "Open", "priority": "High"}
    data.update(extra)
    return client.post("/problems", data=data)


def first_problem_id(db_path):
    return query(db_path, "SELECT id FROM problems ORDER BY id LIMIT 1")[0]["id"]


# ---------------------------------------------------------------- basics

def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.get_json() == {"status": "ok", "database": "ok"}


def test_list_view_empty(client):
    r = client.get("/")
    assert r.status_code == 200
    assert b"Problems worth solving" in r.data
    assert b"No problems yet" in r.data


def test_404_page(client):
    r = client.get("/does-not-exist")
    assert r.status_code == 404
    assert b"Not found" in r.data
    assert client.get("/problems/9999").status_code == 404


def test_schema_created(db_path, app):
    tables = {r["name"] for r in query(db_path, "SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"problems", "research_notes", "schema_meta"} <= tables
    cols = {r["name"] for r in query(db_path, "PRAGMA table_info(research_notes)")}
    assert {"id", "problem_id", "title", "note_type", "content", "source_url", "author",
            "created_at", "updated_at"} <= cols
    fk = query(db_path, "PRAGMA foreign_key_list(research_notes)")
    assert fk and fk[0]["table"] == "problems" and fk[0]["on_delete"] == "CASCADE"


def test_foreign_keys_enforced(app, db_path):
    with app.app_context():
        from app.db import get_db
        db = get_db()
        assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        try:
            db.execute("INSERT INTO research_notes (problem_id, title) VALUES (12345, 'orphan')")
            assert False, "expected FK violation"
        except sqlite3.IntegrityError:
            pass


# ---------------------------------------------------------------- problems

def test_create_problem_and_detail(client, db_path):
    r = create_problem(client, "Clean water")
    assert r.status_code == 302
    pid = first_problem_id(db_path)
    assert r.headers["Location"].endswith(f"/problems/{pid}")

    listing = client.get("/")
    assert b"Clean water" in listing.data
    # Catalog cards link to the readable slug URL.
    assert b'href="/problems/clean-water"' in listing.data
    assert f'href="/problems/{pid}"'.encode() not in listing.data

    detail = client.get(f"/problems/{pid}")
    assert detail.status_code == 200
    for text in (b"Clean water", b"A description", b"Health", b"High priority", b"Back to catalog"):
        assert text in detail.data
    row = query(db_path, "SELECT slug, created_at, updated_at FROM problems WHERE id = ?", (pid,))[0]
    assert row["slug"] == "clean-water" and row["created_at"] and row["updated_at"]


def test_create_problem_validation(client, db_path):
    r = create_problem(client, "   ")
    assert r.status_code == 302
    r = create_problem(client, "Bad status", status="Nope")
    assert r.status_code == 302
    assert query(db_path, "SELECT COUNT(*) AS c FROM problems")[0]["c"] == 0
    page = client.get("/")
    assert b"Title is required" in page.data


def test_duplicate_titles_get_unique_slugs(client, db_path):
    create_problem(client, "Same title")
    create_problem(client, "Same title")
    slugs = [r["slug"] for r in query(db_path, "SELECT slug FROM problems ORDER BY id")]
    assert slugs == ["same-title", "same-title-2"]


def test_update_problem(client, db_path):
    create_problem(client, "Old title")
    pid = first_problem_id(db_path)
    ensure_signed_in(client)
    r = client.post(f"/problems/{pid}/edit", data={
        "title": "New title", "description": "Updated", "domain": "Energy",
        "status": "In Progress", "priority": "Critical"})
    assert r.status_code == 302
    row = query(db_path, "SELECT * FROM problems WHERE id = ?", (pid,))[0]
    assert (row["title"], row["slug"], row["domain"], row["status"], row["priority"]) == \
        ("New title", "new-title", "Energy", "In Progress", "Critical")

    # invalid update leaves data unchanged
    ensure_signed_in(client)
    client.post(f"/problems/{pid}/edit", data={"title": "", "status": "Open", "priority": "Low"})
    assert query(db_path, "SELECT title FROM problems WHERE id = ?", (pid,))[0]["title"] == "New title"


def test_quick_status_update(client, db_path):
    create_problem(client)
    pid = first_problem_id(db_path)
    ensure_signed_in(client)
    client.post(f"/problems/{pid}/status", data={"status": "Solved"})
    assert query(db_path, "SELECT status FROM problems WHERE id = ?", (pid,))[0]["status"] == "Solved"
    ensure_signed_in(client)
    client.post(f"/problems/{pid}/status", data={"status": "Bogus"})
    assert query(db_path, "SELECT status FROM problems WHERE id = ?", (pid,))[0]["status"] == "Solved"
    ensure_signed_in(client)
    assert client.post("/problems/4242/status", data={"status": "Open"}).status_code == 404


def test_list_filters(client):
    create_problem(client, "Alpha water", domain="Water", status="Open")
    create_problem(client, "Beta energy", domain="Energy", status="Solved")
    def titles(path):
        html = client.get(path).data.decode()
        return html.split('<section class="problem-list"')[1].split("</section>")[0]

    t = titles("/?domain=Water")
    assert "Alpha water" in t and "Beta energy" not in t
    t = titles("/?status=Solved")
    assert "Beta energy" in t and "Alpha water" not in t
    t = titles("/?q=energy")
    assert "Beta energy" in t and "Alpha water" not in t
    t = titles("/?q=%25")  # literal % should not match everything
    assert "Alpha water" not in t and "Beta energy" not in t
    t = titles("/?q=_lpha")  # literal _ is not a wildcard
    assert "Alpha water" not in t


def test_html_is_escaped(client, db_path):
    create_problem(client, "<script>alert(1)</script>")
    pid = first_problem_id(db_path)
    for path in ("/", f"/problems/{pid}"):
        html = client.get(path).data
        assert b"<script>alert(1)</script>" not in html
        assert b"&lt;script&gt;" in html


# ---------------------------------------------------------------- notes

def test_add_and_view_notes(client, db_path):
    create_problem(client, "AMR")
    pid = first_problem_id(db_path)
    ensure_signed_in(client)
    r = client.post(f"/problems/{pid}/notes", data={
        "title": "CARB-X portfolio", "note_type": "Organization", "content": "Funds early-stage antibiotics.",
        "source_url": "https://carb-x.org/", "author": "CARB-X"})
    assert r.status_code == 302
    ensure_signed_in(client)
    client.post(f"/problems/{pid}/notes", data={
        "title": "Market bottleneck", "note_type": "Bottleneck", "content": "Low sales volumes."})

    page = client.get(f"/problems/{pid}")
    assert page.status_code == 200
    assert b"CARB-X portfolio" in page.data and b"Market bottleneck" in page.data
    assert b'href="https://carb-x.org/"' in page.data
    assert b"2 research notes" in client.get("/").data

    filtered = client.get(f"/problems/{pid}?type=Bottleneck")
    filtered_html = without_jsonld(filtered.data.decode())
    assert "Market bottleneck" in filtered_html and "CARB-X portfolio" not in filtered_html


def test_note_validation(client, db_path):
    create_problem(client)
    pid = first_problem_id(db_path)
    ensure_signed_in(client)
    client.post(f"/problems/{pid}/notes", data={"title": "", "content": "x"})
    ensure_signed_in(client)
    client.post(f"/problems/{pid}/notes", data={"title": "Bad type", "note_type": "Rumour", "content": "x"})
    ensure_signed_in(client)
    client.post(f"/problems/{pid}/notes", data={"title": "JS link", "content": "x", "source_url": "javascript:alert(1)"})
    ensure_signed_in(client)
    client.post(f"/problems/{pid}/notes", data={"title": "Empty body"})
    assert query(db_path, "SELECT COUNT(*) AS c FROM research_notes")[0]["c"] == 0
    ensure_signed_in(client)
    assert client.post("/problems/999/notes", data={"title": "x", "content": "y"}).status_code == 404


def test_edit_and_delete_note(client, db_path):
    create_problem(client, "One")
    create_problem(client, "Two")
    p1, p2 = [r["id"] for r in query(db_path, "SELECT id FROM problems ORDER BY id")]
    ensure_signed_in(client)
    client.post(f"/problems/{p1}/notes", data={"title": "Draft", "content": "v1"})
    nid = query(db_path, "SELECT id FROM research_notes")[0]["id"]

    page = client.get(f"/problems/{p1}?edit={nid}")
    assert b"Edit note" in page.data and b"Draft" in page.data

    ensure_signed_in(client)
    r = client.post(f"/problems/{p1}/notes/{nid}/edit", data={
        "title": "Final", "note_type": "Paper", "content": "v2", "source_url": "https://example.org/paper"})
    assert r.status_code == 302
    row = query(db_path, "SELECT * FROM research_notes WHERE id = ?", (nid,))[0]
    assert (row["title"], row["note_type"], row["content"]) == ("Final", "Paper", "v2")

    # a note cannot be edited or deleted through a different problem
    ensure_signed_in(client)
    assert client.post(f"/problems/{p2}/notes/{nid}/delete").status_code == 404
    ensure_signed_in(client)
    assert client.post(f"/problems/{p1}/notes/{nid}/delete").status_code == 302
    assert query(db_path, "SELECT COUNT(*) AS c FROM research_notes")[0]["c"] == 0


def test_notes_cascade_on_problem_delete(app, client, db_path):
    create_problem(client)
    pid = first_problem_id(db_path)
    ensure_signed_in(client)
    client.post(f"/problems/{pid}/notes", data={"title": "n", "content": "c"})
    with app.app_context():
        from app.db import get_db
        db = get_db()
        db.execute("DELETE FROM problems WHERE id = ?", (pid,))
        db.commit()
    assert query(db_path, "SELECT COUNT(*) AS c FROM research_notes")[0]["c"] == 0


# ---------------------------------------------------------------- migrations

LEGACY_SCHEMA = """
CREATE TABLE problems (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT,
    category TEXT,
    status TEXT,
    priority TEXT
);
"""


def make_legacy_db(path):
    conn = sqlite3.connect(path)
    conn.executescript(LEGACY_SCHEMA)
    conn.executemany(
        "INSERT INTO problems (title, description, category, status, priority) VALUES (?, ?, ?, ?, ?)",
        [
            ("Legacy problem A", "Old description", "Health", "in progress", "high"),
            ("Legacy problem B", None, None, "done", None),
            ("Legacy problem A", "Duplicate title", "Energy", "weird-status", "urgent"),
        ],
    )
    conn.commit()
    conn.close()


def snapshot(path):
    return [tuple(r) for r in query(path, "SELECT id, title, description, domain, status, priority, slug FROM problems ORDER BY id")]


def test_migration_preserves_legacy_data(db_path):
    make_legacy_db(db_path)
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    rows = snapshot(db_path)
    # The legacy rows are kept; the expanded catalog is added alongside them.
    assert len([r for r in rows if r[1].startswith("Legacy problem")]) == 3
    assert rows[0][1:] == ("Legacy problem A", "Old description", "Health", "In Progress", "High", "legacy-problem-a")
    assert rows[1][1:6] == ("Legacy problem B", "", "General", "Solved", "Medium")
    assert rows[2][3:7] == ("Energy", "Open", "Critical", "legacy-problem-a-2")
    # legacy category column is kept, not dropped
    cols = {r["name"] for r in query(db_path, "PRAGMA table_info(problems)")}
    assert "category" in cols

    # existing problems with no notes get starter notes
    notes = query(db_path, "SELECT problem_id, note_type FROM research_notes WHERE problem_id <= 3")
    assert len(notes) == 3

    client = app.test_client()
    page = client.get("/")
    assert page.status_code == 200 and b"Legacy problem A" in page.data
    assert client.get(f"/problems/{rows[0][0]}").status_code == 200


def test_init_db_is_idempotent(db_path):
    make_legacy_db(db_path)
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    before = snapshot(db_path)
    notes_before = query(db_path, "SELECT COUNT(*) AS c FROM research_notes")[0]["c"]
    with app.app_context():
        for _ in range(3):
            assert init_db() == "no changes"
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    assert snapshot(db_path) == before
    assert query(db_path, "SELECT COUNT(*) AS c FROM research_notes")[0]["c"] == notes_before


def test_fresh_db_seed_and_restart(db_path):
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    problems = query(db_path, "SELECT COUNT(*) AS c FROM problems")[0]["c"]
    notes = query(db_path, "SELECT COUNT(*) AS c FROM research_notes")[0]["c"]
    assert problems >= 5 and notes >= problems
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    assert query(db_path, "SELECT COUNT(*) AS c FROM problems")[0]["c"] == problems
    assert query(db_path, "SELECT COUNT(*) AS c FROM research_notes")[0]["c"] == notes


def test_deleted_notes_are_not_reseeded(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    conn = sqlite3.connect(db_path)
    conn.execute("DELETE FROM research_notes")
    conn.commit()
    conn.close()
    create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    assert query(db_path, "SELECT COUNT(*) AS c FROM research_notes")[0]["c"] == 0


def test_minimal_legacy_table_with_only_title(db_path):
    conn = sqlite3.connect(db_path)
    conn.executescript("CREATE TABLE problem (id INTEGER PRIMARY KEY, title TEXT); INSERT INTO problem (title) VALUES ('Only title');")
    conn.commit()
    conn.close()
    app = create_app(TestConfig, DATABASE=str(db_path))
    row = query(db_path, "SELECT title, status, priority, domain, slug FROM problems")[0]
    assert tuple(row) == ("Only title", "Open", "Medium", "General", "only-title")
    assert app.test_client().get("/").status_code == 200
