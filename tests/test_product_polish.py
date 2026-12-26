"""Product-sense polish: mission hero, progress framing, and curator gates."""
from app import create_app
from app.config import TestConfig


def _seeded_client(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True, ADMIN_HANDLES="sumit")
    return app.test_client()


def _signup(client, handle):
    return client.post("/signup", data={
        "email": f"{handle}@example.org", "handle": handle, "display_name": handle.title(),
        "role_type": "researcher", "password": "password123", "password_confirm": "password123",
    })


def test_mission_hero_and_progress_framing_render(db_path):
    client = _seeded_client(db_path)
    home = client.get("/")
    assert home.status_code == 200
    assert b"Cataloging and accelerating progress on" in home.data
    assert b"real human problems" in home.data
    assert b"energy, health, food, water, robotics" in home.data
    assert b"Why it matters" in home.data
    assert b"Progress toward solving this" in home.data
    assert b'role="progressbar"' in home.data
    assert b"thread" in home.data  # thread_count is supplied by the listing query

    detail = client.get("/problems/1")
    assert detail.status_code == 200
    assert b"Why this problem matters" in detail.data
    assert b"Progress toward solving this" in detail.data
    assert b"Contribute to this problem" in detail.data
    assert b"I&#39;m working on this" in detail.data


def test_polish_keeps_curator_gates(db_path):
    client = _seeded_client(db_path)
    for path in ("/", "/problems/1"):
        page = client.get(path).data
        assert b'id="new-problem"' not in page
        assert b"Quick status change" not in page
        assert b"Edit problem details" not in page
        assert b"note-actions" not in page

    _signup(client, "visitor")
    for path in ("/", "/problems/1"):
        page = client.get(path).data
        assert b'id="new-problem"' not in page
        assert b"Quick status change" not in page
        assert b"Edit problem details" not in page
        assert b"note-actions" not in page

    curator = _seeded_client(db_path)
    _signup(curator, "sumit")
    home = curator.get("/").data
    assert b'id="new-problem"' in home and b"csrf_token" in home
    detail = curator.get("/problems/1").data
    assert b"Quick status change" in detail
    assert b"Edit problem details" in detail
