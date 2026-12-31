"""Open roles display: acronym expansion and Kemmerer location fix."""
from __future__ import annotations

from app.open_roles import expand_role_title, normalize_role_location
from test_open_roles import _app, _insert_role, _source

NUCLEAR_SLUG = "building-advanced-nuclear-reactors-that-are-cheaper-and-safer-to-deploy"


def test_expand_role_title_maps_known_acronyms_once():
    assert expand_role_title("SRO") == "Senior Reactor Operator (SRO)"
    assert (
        expand_role_title("Senior Structural FEA Engineer")
        == "Senior Structural Engineer (finite element analysis)"
    )
    assert (
        expand_role_title("Senior Structural Finite Element Analysis (FEA) Engineer")
        == "Senior Structural Engineer (finite element analysis)"
    )
    assert (
        expand_role_title("ASME Code Quality Program Lead")
        == "American Society of Mechanical Engineers (ASME) Code Quality Program Lead"
    )
    assert (
        expand_role_title("Senior FPGA & Embedded Systems Engineer")
        == "Senior Field-Programmable Gate Array (FPGA) & Embedded Systems Engineer"
    )
    already = "Senior Reactor Operator (SRO)"
    assert expand_role_title(already) == already
    assert expand_role_title("sro") == "sro"
    assert expand_role_title("SRO SRO") == "Senior Reactor Operator (SRO) SRO"
    assert expand_role_title("CLASSROOM") == "CLASSROOM"


def test_normalize_role_location_fixes_kemmerer_washington():
    assert normalize_role_location("Kemmerer, WA") == "Kemmerer, WY"
    assert normalize_role_location("Kemmerer, WA ") == "Kemmerer, WY"
    assert normalize_role_location("Bellevue, WA") == "Bellevue, WA"
    assert normalize_role_location("Kemmerer, WY") == "Kemmerer, WY"


def test_nuclear_roles_box_expands_sro_and_fixes_kemmerer_state(db_path):
    """Reproduce bare SRO and Kemmerer, WA on the nuclear Open roles box."""
    app = _app(db_path)
    client = app.test_client()
    _insert_role(
        db_path,
        "terrapowerllc",
        "sro-kemmerer",
        "SRO",
        "https://job-boards.greenhouse.io/terrapowerllc/jobs/4381310009",
        location="Kemmerer, WA",
        published="2026-12-30T00:00:00Z",
    )
    _insert_role(
        db_path,
        "kairospower",
        "fea-role",
        "Senior Structural FEA Engineer",
        "https://job-boards.greenhouse.io/kairospower/jobs/1",
        location="Alameda, CA or Remote",
        published="2026-12-29T00:00:00Z",
    )
    html = client.get(f"/problems/{NUCLEAR_SLUG}").get_data(as_text=True)
    assert "Senior Reactor Operator (SRO)" in html
    assert ">SRO</a>" not in html
    assert "Kemmerer, WY" in html
    assert "Kemmerer, WA" not in html
    assert "Senior Structural Engineer (finite element analysis)" in html
    assert "Senior Structural Finite Element Analysis (FEA) Engineer" not in html


def test_refresh_stores_expanded_titles_and_corrected_kemmerer_location(db_path):
    app = _app(db_path)
    source = _source(db_path, "terrapowerllc")

    def fetcher(url):
        if url.endswith("/terrapowerllc"):
            return {"name": "TerraPower", "content": "jobs"}
        return {
            "jobs": [
                {
                    "id": 4381310009,
                    "title": "SRO",
                    "absolute_url": "https://job-boards.greenhouse.io/terrapowerllc/jobs/4381310009",
                    "location": {"name": "Kemmerer, WA "},
                    "departments": [{"name": "Operations"}],
                    "updated_at": "2026-12-30T00:00:00Z",
                }
            ]
        }

    with app.app_context():
        from app.db import get_db
        from app.open_roles import refresh_source

        db = get_db()
        row = db.execute(
            "SELECT * FROM opportunity_sources WHERE id = ?", (source["id"],)
        ).fetchone()
        refresh_source(db, row, fetcher=fetcher)

    stored = query_role(db_path, "4381310009")
    assert stored["title"] == "Senior Reactor Operator (SRO)"
    assert stored["location"] == "Kemmerer, WY"


def query_role(db_path, external_id):
    from conftest import query

    return query(
        db_path,
        "SELECT title, location FROM opportunities WHERE external_id = ?",
        (str(external_id),),
    )[0]
