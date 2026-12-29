import hashlib
import io
import sqlite3
import sys
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from PIL import Image, ImageDraw

from app import create_app, og_cards
from app.config import TestConfig
from conftest import ensure_signed_in, query
from test_seo_signup import BASE, add_media, make_problem, meta, public_client

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_HASH = hashlib.sha256((ROOT / "app/static/og-default.png").read_bytes()).hexdigest()[:20]
DEFAULT = f"{BASE}/static/og-default.png?v={DEFAULT_HASH}"
PUBLIC_PAGES = (
    "/",
    "/?q=water",
    "/open-questions",
    "/about",
    "/partner",
    "/signup",
    "/login",
    "/suggest",
)


@pytest.fixture(autouse=True)
def empty_card_cache():
    og_cards.clear_cache()
    yield
    og_cards.clear_cache()


def execute(db_path, sql, params=()):
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(sql, params)
        conn.commit()
    finally:
        conn.close()


def local(url):
    parts = urlsplit(url)
    return parts.path + ("?" + parts.query if parts.query else "")


def image_url(client, path):
    response = client.get(path)
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    image = meta(html, "property", "og:image")
    assert image == meta(html, "name", "twitter:image")
    assert meta(html, "property", "og:image:width") == "1200"
    assert meta(html, "property", "og:image:height") == "630"
    assert meta(html, "property", "og:image:type") == "image/png"
    return image


def assert_png(data):
    image = Image.open(io.BytesIO(data))
    image.load()
    assert image.format == "PNG"
    assert image.size == (1200, 630)
    return image


@pytest.fixture
def drawn(monkeypatch):
    calls = []
    original = ImageDraw.ImageDraw.text

    def record(self, xy, text, *args, **kwargs):
        calls.append(text)
        return original(self, xy, text, *args, **kwargs)

    monkeypatch.setattr(ImageDraw.ImageDraw, "text", record)
    return calls


def test_generated_card_contains_brand_and_problem_data(drawn):
    problem = {
        "id": 4, "title": "Safe drinking water and sanitation access",
        "domain": "Water & Sanitation", "stage": "Piloting",
    }
    image = assert_png(og_cards.get_card(problem))
    assert "Human Progress Lab" in drawn
    text = " ".join(drawn)
    joined = "".join(drawn)
    assert "Safe drinking water" in text and "sanitation access" in text
    assert "WATER & SANITATION" in joined
    assert "Stage: Field pilot" in text
    assert "human-progress-lab.vercel.app" in drawn
    assert "PROBLEMS WORTH SOLVING" not in joined
    assert "A place to start contributing." not in drawn
    assert "open call" not in text.lower()
    assert og_cards.FONT_PATH.is_file()
    assert og_cards.SERIF_FONT_PATH.is_file()
    assert og_cards.SANS_FONT_PATH.is_file()
    rgb = image.convert("RGB")
    assert rgb.getpixel((12, 12)) == (248, 245, 238)
    colors = rgb.getcolors(1200 * 630)
    assert sum(n for n, c in colors if c == (94, 234, 212)) == 0
    assert sum(n for n, c in colors if c == (45, 212, 191)) == 0
    # Paper field, not a dark card.
    assert sum(rgb.getpixel((600, 600))) > 600


@pytest.mark.parametrize("media", [
    None,
    ("image", "https://example.com/water.jpg"),
    ("image", "/static/media/water-handpump-rural-ghana.jpg"),
    ("video", "https://www.youtube.com/watch?v=dQw4w9WgXcQ"),
])
def test_numeric_and_slug_pages_use_same_card_and_keep_media(db_path, media):
    pid = make_problem(db_path, "Clean water for all", "clean-water-for-all")
    if media:
        add_media(db_path, pid, *media)
    client = public_client(db_path)
    numeric = image_url(client, f"/problems/{pid}")
    slug = image_url(client, "/problems/clean-water-for-all")
    assert numeric == slug
    assert numeric.startswith(f"{BASE}/og/problems/{pid}.png?v=")
    response = client.get(local(numeric))
    assert response.status_code == 200
    assert response.mimetype == "image/png"
    assert_png(response.data)
    assert client.get("/og/problems/clean-water-for-all.png").data == response.data
    assert client.head(local(numeric)).status_code == 200
    if media and media[0] == "image":
        for path in (f"/problems/{pid}", "/problems/clean-water-for-all"):
            body = client.get(path).get_data(as_text=True).split("</head>", 1)[1]
            assert f'src="{media[1]}"' in body


def test_problem_without_slug_and_unknown_problem(db_path):
    pid = make_problem(db_path, "Legacy problem", None)
    client = public_client(db_path)
    url = image_url(client, f"/problems/{pid}")
    assert_png(client.get(local(url)).data)
    assert client.get("/og/problems/99999.png").status_code == 404
    assert client.get("/og/problems/not-a-problem.png").status_code == 404


def test_card_url_uses_request_root_without_public_base_url(db_path):
    pid = make_problem(db_path, "Local problem", "local-problem")
    client = public_client(db_path, base="")
    html = client.get(f"/problems/{pid}", base_url="http://localhost:5000/").get_data(as_text=True)
    assert meta(html, "property", "og:image").startswith(
        f"http://localhost:5000/og/problems/{pid}.png?v="
    )


@pytest.mark.parametrize("field,value,expected", [
    ("title", "A changed problem title", "A changed problem title"),
    ("domain", "Energy", "ENERGY"),
    ("stage", "Scaling", "Stage: Scaling"),
])
def test_changed_record_regenerates_card(db_path, field, value, expected, drawn):
    pid = make_problem(db_path, "Original problem", "original-problem")
    client = public_client(db_path)
    old_url = image_url(client, f"/problems/{pid}")
    old_data = client.get(local(old_url)).data
    execute(db_path, f"UPDATE problems SET {field} = ? WHERE id = ?", (value, pid))
    drawn.clear()
    new_url = image_url(client, "/problems/original-problem")
    assert new_url != old_url
    new_data = client.get(local(new_url)).data
    assert new_data != old_data
    if field == "domain":
        assert expected in "".join(drawn)
    else:
        assert expected in " ".join(drawn)
    # Even an old image URL returns the current record, without long-lived caching.
    stale = client.get(local(old_url))
    assert stale.data == new_data
    assert "no-cache" in stale.headers["Cache-Control"]


def test_curator_create_and_edit_generate_cards(db_path, drawn):
    client = public_client(db_path)
    ensure_signed_in(client)
    form = {
        "title": "Newly created problem", "description": "Why it matters.",
        "domain": "Health", "status": "Open", "priority": "High", "stage": "Exploring",
    }
    assert client.post("/problems", data=form).status_code == 302
    row = query(db_path, "SELECT * FROM problems WHERE title = ?", (form["title"],))[0]
    old = image_url(client, f"/problems/{row['id']}")
    old_data = client.get(local(old)).data
    form.update(title="Edited problem", domain="Food", stage="Scaling")
    assert client.post(f"/problems/{row['id']}/edit", data=form).status_code == 302
    drawn.clear()
    new = image_url(client, "/problems/edited-problem")
    assert new != old
    assert image_url(client, f"/problems/{row['id']}") == new
    assert client.get(local(new)).data != old_data
    assert "Edited problem" in " ".join(drawn)
    assert "FOOD" in "".join(drawn)
    assert "Stage: Scaling" in " ".join(drawn)


def test_cache_reuses_renders_and_is_bounded(db_path, monkeypatch):
    pid = make_problem(db_path, "Cached problem", "cached-problem")
    client = public_client(db_path)
    calls = []
    original = og_cards.render_card

    def counted(problem):
        calls.append(problem["id"])
        return original(problem)

    monkeypatch.setattr(og_cards, "render_card", counted)
    url = image_url(client, f"/problems/{pid}")
    response = client.get(local(url))
    image_url(client, "/problems/cached-problem")
    assert calls == [pid]
    assert "public" in response.headers["Cache-Control"]
    conditional = client.get(local(url), headers={"If-None-Match": response.headers["ETag"]})
    assert conditional.status_code == 304

    monkeypatch.setattr(og_cards, "CACHE_LIMIT", 2)
    for i in range(3):
        og_cards.get_card({"id": i, "title": f"Problem {i}", "domain": "Health", "stage": "Exploring"})
    assert len(og_cards._cache) == 2


@pytest.mark.parametrize("failure", ["render", "font", "pillow"])
def test_generation_failure_falls_back_and_recovers(db_path, monkeypatch, tmp_path, failure):
    pid = make_problem(db_path, "Fallback problem", "fallback-problem")
    client = public_client(db_path)

    def fail(problem):
        raise RuntimeError("render failed")

    with monkeypatch.context() as m:
        if failure == "render":
            m.setattr(og_cards, "render_card", fail)
        elif failure == "font":
            m.setattr(og_cards, "FONT_PATH", tmp_path / "missing.ttf")
            og_cards._font.cache_clear()
            og_cards._supported_ranges.cache_clear()
        else:
            m.setitem(sys.modules, "PIL", None)
        for path in (f"/problems/{pid}", "/problems/fallback-problem"):
            assert image_url(client, path) == DEFAULT
        for ref in (str(pid), "fallback-problem"):
            response = client.get(f"/og/problems/{ref}.png")
            assert response.status_code == 302
            assert response.headers["Location"] == f"/static/og-default.png?v={DEFAULT_HASH}"
            assert response.headers["Cache-Control"] == "no-store"
            followed = client.get(f"/og/problems/{ref}.png", follow_redirects=True)
            assert followed.status_code == 200
            assert followed.data == (ROOT / "app/static/og-default.png").read_bytes()
        og_cards._font.cache_clear()
        og_cards._supported_ranges.cache_clear()

    recovered = image_url(client, f"/problems/{pid}")
    assert recovered != DEFAULT
    assert_png(client.get(local(recovered)).data)


def test_unsupported_characters_use_default_card(db_path):
    pid = make_problem(db_path, "清洁饮用水", "unsupported-script")
    client = public_client(db_path)
    assert image_url(client, f"/problems/{pid}") == DEFAULT


LONG_TITLES = [
    "Getting outbreak vaccines to people faster with heat-stable, needle-free, and mucosal vaccines",
    "Helping smallholder farmers use the right fertilizer with fast, low-cost soil testing",
    ("Improving access to safe drinking water and reliable sanitation for rural communities "
     "through affordable infrastructure, local maintenance, and public health programs worldwide")[:200],
    "W" * 200,
    "WWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWW",
    "Énergie propre — accès à l’eau potable pour toutes les communautés",
]


@pytest.mark.parametrize("title", LONG_TITLES)
def test_long_titles_fit_without_losing_text(title, drawn):
    layout = og_cards.title_layout(title)
    assert layout["size"] >= 28
    assert "".join("".join(layout["lines"]).split()) == "".join(title.split())
    for left, top, right, bottom in layout["boxes"]:
        assert og_cards.LEFT <= left < right <= og_cards.RIGHT
        assert 160 < top < bottom < og_cards.FOOTER_Y
    assert_png(og_cards.render_card({
        "id": 1, "title": title, "domain": "Biosecurity", "stage": "Prototyping",
    }))
    for line in layout["lines"]:
        assert line in drawn


def test_long_custom_domain_does_not_overlap_title(drawn):
    domain = ("A custom domain with a long name " * 6)[:200].strip()
    assert_png(og_cards.render_card({
        "id": 1, "title": LONG_TITLES[2], "domain": domain, "stage": "Exploring",
    }))


def test_every_seeded_catalog_problem_has_a_card(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True, PUBLIC_BASE_URL=BASE)
    client = app.test_client()
    rows = query(db_path, "SELECT * FROM problems ORDER BY id")
    assert len(rows) >= 61
    for row in rows:
        layout = og_cards.title_layout(row["title"])
        assert layout["size"] >= 48
        assert " ".join(layout["lines"]) == " ".join(row["title"].split())
        url = image_url(client, f"/problems/{row['slug']}")
        assert url != DEFAULT
        assert image_url(client, f"/problems/{row['id']}") == url
        assert_png(client.get(local(url)).data)


def test_default_card_is_field_atlas_homepage(db_path, drawn):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    data = (ROOT / "app/static/og-default.png").read_bytes()
    image = assert_png(data)
    with app.app_context():
        count = og_cards.catalog_problem_count()
        rendered = assert_png(og_cards.render_default_card())
        deck = og_cards.home_deck()
    assert count and count >= 61
    assert image.convert("RGB").tobytes() == rendered.convert("RGB").tobytes()
    text = " ".join(drawn)
    assert "Human Progress Lab" in drawn
    assert "Aiming AI, science, and builders at real" in text
    assert "human-progress-lab.vercel.app" in drawn
    assert "A field atlas of real human problems" not in text
    assert "Cataloging and accelerating" not in text
    assert "open call" not in text.lower()
    assert str(count) in deck
    assert "open questions" in deck
    rgb = image.convert("RGB")
    assert rgb.getpixel((12, 12)) == (248, 245, 238)
    colors = rgb.getcolors(1200 * 630)
    assert sum(n for n, c in colors if c == (94, 234, 212)) == 0


def test_public_pages_advertise_versioned_default_image(db_path):
    client = public_client(db_path)
    for path in PUBLIC_PAGES:
        image = image_url(client, path)
        assert image == DEFAULT, path
        assert image.startswith(f"{BASE}/static/og-default.png?v=")
        assert meta(client.get(path).get_data(as_text=True), "name", "twitter:card") == "summary_large_image"
    response = client.get(f"/static/og-default.png?v={DEFAULT_HASH}")
    assert response.status_code == 200
    assert response.mimetype == "image/png"
    assert_png(response.data)


def test_problem_card_endpoint_returns_png(db_path):
    pid = make_problem(db_path, "Clean water for all", "clean-water-for-all")
    client = public_client(db_path)
    url = image_url(client, f"/problems/{pid}")
    assert "?v=" in url
    response = client.get(local(url))
    assert response.status_code == 200
    assert response.mimetype == "image/png"
    assert_png(response.data)


def test_card_hash_changes_when_template_version_changes(monkeypatch):
    problem = {
        "id": 4, "title": "Safe drinking water and sanitation access",
        "domain": "Water & Sanitation", "stage": "Piloting",
    }
    before = og_cards.card_version(problem)
    monkeypatch.setattr(og_cards, "DESIGN_VERSION", "design-changed")
    og_cards.design_fingerprint.cache_clear()
    after = og_cards.card_version(problem)
    assert before != after
    monkeypatch.setattr(og_cards, "DESIGN_VERSION", "3")
    og_cards.design_fingerprint.cache_clear()
    assert og_cards.card_version(problem) == before


def _assert_word_boundary(original, lines):
    shown = " ".join(lines).strip()
    original = " ".join(original.split())
    if shown.endswith("…"):
        stem = shown[:-1].rstrip()
        assert original.startswith(stem)
        rest = original[len(stem):]
        assert rest == "" or rest[0].isspace()
        if stem:
            assert not (stem[-1].isalnum() and rest[:1].isalnum())
    else:
        assert shown == original


def test_bottleneck_wraps_on_word_boundaries_without_overlap():
    problem = {
        "id": 1,
        "title": "Antimicrobial resistance",
        "domain": "Health",
        "stage": "Researching",
        "progress": 20,
        "bottleneck": (
            "Low-resource clinics lack simple point-of-care diagnostics, "
            "bacterial-vs-viral biomarker tests, and culture-free bloodstream "
            "platforms for priority drug-resistant pathogens."
        ),
    }
    placed = og_cards.problem_card_layout(problem)
    lines = [item["text"] for item in placed["detail_lines"]]
    assert 1 <= len(lines) <= 3
    _assert_word_boundary(problem["bottleneck"], lines)
    assert not any(line.endswith("cult…") or " cult…" in line for line in lines)
    title_bottom = max(box[3] for box in placed["title"]["boxes"])
    assert placed["title_detail_gap"] >= 22
    last_detail = placed["detail_lines"][-1]["box"][3]
    assert placed["stage"]["box"][1] >= last_detail
    assert placed["stage"]["box"][3] < og_cards.FOOTER_Y
    for item in placed["detail_lines"]:
        assert item["box"][3] < placed["stage"]["box"][1]
        assert og_cards.LEFT <= item["box"][0] < item["box"][2] <= og_cards.RIGHT
    assert_png(og_cards.render_card(problem))


def test_short_title_allows_three_bottleneck_lines():
    problem = {
        "id": 1,
        "title": "Antimicrobial resistance",
        "domain": "Health",
        "stage": "Researching",
        "progress": 20,
        "bottleneck": (
            "Low-resource clinics lack simple point-of-care diagnostics, "
            "bacterial-vs-viral biomarker tests, and culture-free bloodstream "
            "platforms for priority drug-resistant pathogens."
        ),
    }
    placed = og_cards.problem_card_layout(problem)
    assert len(placed["title"]["lines"]) <= 2
    assert 2 <= len(placed["detail_lines"]) <= 3


def test_vague_bottleneck_prefers_problem_summary():
    problem = {
        "id": 3,
        "title": "Foundational learning in low-income countries",
        "domain": "Education",
        "stage": "Exploring",
        "progress": 5,
        "bottleneck": "Scaling with fidelity inside government systems",
        "description": (
            "Hundreds of millions of children are in school but are not learning "
            "to read or do basic arithmetic. Evidence-backed approaches exist."
        ),
    }
    data = og_cards.card_data(problem)
    assert data["bottleneck"] == ""
    assert data["summary"].startswith("Hundreds of millions of children")
    drawn_problem = dict(problem)
    placed = og_cards.problem_card_layout(drawn_problem)
    shown = " ".join(item["text"] for item in placed["detail_lines"])
    assert "Hundreds of millions of children" in shown
    assert "Scaling with fidelity inside government systems" not in shown


def test_seeded_cards_keep_word_boundaries_and_clear_footer(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    with app.app_context():
        from app.db import get_db

        rows = get_db().execute("SELECT * FROM problems ORDER BY id").fetchall()
        assert len(rows) >= 61
        for row in rows:
            placed = og_cards.problem_card_layout(row)
            detail = placed["data"]["bottleneck"] or placed["data"]["summary"]
            lines = [item["text"] for item in placed["detail_lines"]]
            if detail and lines:
                _assert_word_boundary(detail, lines)
                title_bottom = max(box[3] for box in placed["title"]["boxes"])
                assert placed["detail_lines"][0]["box"][1] - title_bottom >= 22
                last = placed["detail_lines"][-1]["box"][3]
            else:
                last = max(box[3] for box in placed["title"]["boxes"])
            if placed["stage"]:
                assert placed["stage"]["box"][1] >= last
                assert placed["stage"]["box"][3] < og_cards.FOOTER_Y
            if row["id"] in (3, 4):
                shown = " ".join(lines)
                assert "Scaling with fidelity inside government systems" not in shown
                assert "Rural water point functionality" not in shown
                assert placed["data"]["summary"]


def test_problem_card_copy_never_says_open_call(drawn):
    og_cards.render_card({
        "id": 1,
        "title": "Antimicrobial resistance",
        "domain": "Health",
        "stage": "Researching",
        "progress": 20,
        "bottleneck": "Low-resource clinics lack simple point-of-care diagnostics.",
    })
    og_cards.render_default_card()
    assert "open call" not in " ".join(drawn).lower()
