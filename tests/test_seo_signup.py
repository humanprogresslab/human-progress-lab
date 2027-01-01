"""Shareability, SEO and signup conversion: OG/Twitter cards, canonicals, slug links,
sitemap/robots, streamlined signup, and catalog/media polish nits."""
import re
import sqlite3
import struct
from pathlib import Path
from xml.etree import ElementTree

from app import create_app
from app.config import TestConfig
from conftest import query

BASE = "https://human-progress-lab.com"
ROOT = Path(__file__).resolve().parent.parent


def default_og_image_url(db_path, base=BASE):
    app = create_app(TestConfig, DATABASE=str(db_path), SITE_URL=base)
    with app.test_request_context("/", base_url=(base or "http://localhost") + "/"):
        from app.seo import default_og_image_url as live_default_og_image_url

        return live_default_og_image_url()


def meta(html, attr, name):
    m = re.search(rf'<meta {attr}="{re.escape(name)}" content="([^"]*)">', html)
    return m.group(1) if m else None


def canonical(html):
    m = re.search(r'<link rel="canonical" href="([^"]*)">', html)
    return m.group(1) if m else None


def make_problem(db_path, title, slug, description="Why it matters.", updated_at="2026-12-01T10:00:00"):
    if not Path(db_path).exists():
        create_app(TestConfig, DATABASE=str(db_path))
    conn = sqlite3.connect(db_path)
    cur = conn.execute(
        "INSERT INTO problems (slug, title, description, domain, status, priority, created_at, updated_at) "
        "VALUES (?, ?, ?, 'Health', 'Open', 'High', ?, ?)",
        (slug, title, description, updated_at, updated_at),
    )
    conn.commit()
    pid = cur.lastrowid
    conn.close()
    return pid


def add_media(db_path, pid, media_type, url, caption="", order=0):
    conn = sqlite3.connect(db_path)
    conn.execute(
        "INSERT INTO problem_media (problem_id, media_type, url, caption, display_order, created_at) "
        "VALUES (?, ?, ?, ?, ?, '2026-12-01T10:00:00')",
        (pid, media_type, url, caption, order),
    )
    conn.commit()
    conn.close()


def public_client(db_path, base=BASE, **overrides):
    app = create_app(TestConfig, DATABASE=str(db_path), SITE_URL=base, **overrides)
    return app.test_client()


# ------------------------------------------------------------ OG / Twitter cards

def test_default_og_image_is_1200x630_png():
    data = (ROOT / "app" / "static" / "og-default.png").read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    width, height = struct.unpack(">II", data[16:24])
    assert (width, height) == (1200, 630)


def test_homepage_share_tags(db_path):
    html = public_client(db_path).get("/").data.decode()
    assert '<meta name="description"' in html
    assert meta(html, "property", "og:site_name") == "Human Progress Lab"
    assert meta(html, "property", "og:type") == "website"
    assert meta(html, "property", "og:title") == "Problems worth solving · Human Progress Lab"
    mission = (
        "Put AI to work on humanity's most pressing problems: track real progress, "
        "and show where funding and talent are needed most."
    )
    assert meta(html, "name", "description") == mission
    assert meta(html, "property", "og:description") == mission
    assert meta(html, "property", "og:url") == f"{BASE}/"
    expected = default_og_image_url(db_path)
    assert expected.startswith(f"{BASE}/og/default.png?v=")
    assert meta(html, "property", "og:image") == expected
    assert "?v=" in meta(html, "property", "og:image")
    assert meta(html, "property", "og:image:width") == "1200"
    assert meta(html, "property", "og:image:height") == "630"
    assert meta(html, "name", "twitter:card") == "summary_large_image"
    assert meta(html, "name", "twitter:title") == meta(html, "property", "og:title")
    assert meta(html, "name", "twitter:description") == meta(html, "property", "og:description")
    assert meta(html, "name", "twitter:image") == expected
    assert canonical(html) == f"{BASE}/"


def test_other_pages_get_clean_defaults(db_path):
    c = public_client(db_path)
    for path in ("/login", "/signup", "/does-not-exist"):
        html = c.get(path).data.decode()
        assert meta(html, "property", "og:site_name") == "Human Progress Lab", path
        assert meta(html, "name", "twitter:card") == "summary_large_image", path
        expected = default_og_image_url(db_path)
        assert expected.startswith(f"{BASE}/og/default.png?v="), path
        assert meta(html, "property", "og:image") == expected, path
        assert "?v=" in meta(html, "property", "og:image"), path
        assert meta(html, "property", "og:image:width") == "1200", path
        assert meta(html, "property", "og:image:height") == "630", path
        assert meta(html, "property", "og:url") == f"{BASE}{path}", path
    assert c.get("/static/og-default.png").status_code == 200
    assert c.get("/static/og-default.png").mimetype == "image/png"
    live = c.get("/og/default.png")
    assert live.status_code == 200
    assert live.mimetype == "image/png"


def test_base_url_falls_back_to_request_root(client, db_path):
    html = client.get("/", base_url="http://localhost:5000/").data.decode()
    expected = default_og_image_url(db_path, base="")
    # Empty SITE_URL uses the request root from the live page request.
    assert meta(html, "property", "og:image").startswith("http://localhost:5000/og/default.png?v=")
    assert meta(html, "property", "og:image").split("?v=", 1)[1] == expected.split("?v=", 1)[1]
    assert canonical(html) == "http://localhost:5000/"


def test_invalid_public_base_url_falls_back(db_path):
    c = public_client(db_path, base="not a url")
    html = c.get("/", base_url="http://localhost:5000/").data.decode()
    assert canonical(html) == "http://localhost:5000/"


def test_public_base_url_trailing_slash_is_normalized(db_path):
    c = public_client(db_path, base=BASE + "/")
    assert canonical(c.get("/").data.decode()) == f"{BASE}/"


def test_site_url_alias_public_base_url_still_sets_canonical(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), PUBLIC_BASE_URL=BASE)
    html = app.test_client().get("/").data.decode()
    assert canonical(html) == f"{BASE}/"


def test_problem_share_tags_with_remote_image(db_path):
    pid = make_problem(db_path, "Clean water for all", "clean-water-for-all",
                       "Billions of people\n lack safely managed drinking water. " * 8)
    add_media(db_path, pid, "image", "https://example.com/water.jpg", "Clean water for all")
    c = public_client(db_path)
    for path in ("/problems/clean-water-for-all", f"/problems/{pid}"):
        html = c.get(path).data.decode()
        assert meta(html, "property", "og:type") == "article"
        assert meta(html, "property", "og:title") == "Clean water for all"
        assert meta(html, "name", "twitter:title") == "Clean water for all"
        desc = meta(html, "property", "og:description")
        assert desc.startswith("Billions of people lack safely managed")
        assert "\n" not in desc and len(desc) <= 190
        assert desc.endswith((".", "!", "?"))
        assert "…" not in desc
        assert meta(html, "name", "description") == desc
        assert meta(html, "property", "og:url") == f"{BASE}/problems/clean-water-for-all"
        assert canonical(html) == f"{BASE}/problems/clean-water-for-all"
        assert meta(html, "property", "og:image").startswith(f"{BASE}/og/problems/{pid}.png?v=")
        assert meta(html, "name", "twitter:image") == meta(html, "property", "og:image")
        assert 'src="https://example.com/water.jpg"' in html
        assert meta(html, "name", "twitter:card") == "summary_large_image"


def test_problem_with_local_photo_uses_branded_card(db_path):
    pid = make_problem(db_path, "Low-carbon cement", "low-carbon-cement")
    add_media(db_path, pid, "image", "/static/media/low-carbon-cement.jpg")
    html = public_client(db_path).get("/problems/low-carbon-cement").data.decode()
    assert meta(html, "property", "og:image").startswith(f"{BASE}/og/problems/{pid}.png?v=")
    assert 'src="/static/media/low-carbon-cement.jpg"' in html


def test_problem_with_video_uses_branded_card(db_path):
    pid = make_problem(db_path, "Video only problem", "video-only-problem")
    add_media(db_path, pid, "video", "https://www.youtube.com/watch?v=dQw4w9WgXcQ")
    html = public_client(db_path).get(f"/problems/{pid}").data.decode()
    assert meta(html, "property", "og:image").startswith(f"{BASE}/og/problems/{pid}.png?v=")


def test_problem_without_media_uses_branded_card(db_path):
    pid = make_problem(db_path, "No media problem", "no-media-problem", description="")
    html = public_client(db_path).get(f"/problems/{pid}").data.decode()
    assert meta(html, "property", "og:image").startswith(f"{BASE}/og/problems/{pid}.png?v=")
    assert meta(html, "property", "og:description").startswith("No media problem.")


def test_share_tags_escape_problem_titles(db_path):
    make_problem(db_path, 'Quoting "danger" <b>', "quoting-danger")
    html = public_client(db_path).get("/problems/quoting-danger").data.decode()
    assert '<meta property="og:title" content="Quoting &#34;danger&#34; &lt;b&gt;">' in html


# ------------------------------------------------------------ slugs, sitemap, robots

def test_catalog_cards_link_to_slugs(db_path):
    pid = make_problem(db_path, "Slug linked problem", "slug-linked-problem")
    html = public_client(db_path).get("/?q=Slug+linked+problem").data.decode()
    assert 'href="/problems/slug-linked-problem"' in html
    assert f'href="/problems/{pid}"' not in html
    assert f'href="/problems/{pid}#' not in html


def test_numeric_problem_urls_still_return_200(db_path):
    pid = make_problem(db_path, "Still numeric", "still-numeric")
    c = public_client(db_path)
    assert c.get(f"/problems/{pid}").status_code == 200
    assert c.get("/problems/still-numeric").status_code == 200


def test_sitemap_lists_home_and_problem_slugs(db_path):
    make_problem(db_path, "Alpha problem", "alpha-problem", updated_at="2026-12-03T08:00:00")
    make_problem(db_path, "Beta problem", "beta-problem", updated_at="2026-12-05T08:00:00")
    r = public_client(db_path).get("/sitemap.xml")
    assert r.status_code == 200
    assert r.headers["Content-Type"] == "application/xml; charset=utf-8"
    root = ElementTree.fromstring(r.data)
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = [e.text for e in root.findall("s:url/s:loc", ns)]
    assert locs[0] == f"{BASE}/"
    assert f"{BASE}/open-questions" in locs
    assert f"{BASE}/open-calls" not in locs
    assert f"{BASE}/about" in locs
    assert f"{BASE}/privacy" in locs
    assert f"{BASE}/suggest" in locs
    assert f"{BASE}/partner" in locs
    assert f"{BASE}/problems/alpha-problem" in locs
    assert f"{BASE}/problems/beta-problem" in locs
    assert len(locs) == len(set(locs))
    by_loc = {e.find("s:loc", ns).text: (e.find("s:lastmod", ns).text if e.find("s:lastmod", ns) is not None else None)
              for e in root.findall("s:url", ns)}
    assert by_loc[f"{BASE}/problems/alpha-problem"] == "2026-12-03"
    assert by_loc[f"{BASE}/problems/beta-problem"] == "2026-12-05"


def test_robots_txt(db_path):
    r = public_client(db_path).get("/robots.txt")
    assert r.status_code == 200
    assert r.headers["Content-Type"] == "text/plain; charset=utf-8"
    body = r.data.decode()
    assert "User-agent: *" in body and "Allow: /" in body
    assert f"Sitemap: {BASE}/sitemap.xml" in body


# ------------------------------------------------------------ streamlined signup

def signup_min(client, **extra):
    data = {"email": "maya@example.org", "display_name": "Maya Chen", "role_type": "builder",
            "password": "password123"}
    data.update(extra)
    return client.post("/signup", data=data)


def test_signup_form_is_streamlined(client):
    html = client.get("/signup").data.decode()
    form = re.search(r'<form class="au-email-form".*?</form>', html, flags=re.S).group(0)
    for field in ("email", "password"):
        assert f'name="{field}"' in form
    for removed in ("password_confirm", "affiliation", 'name="handle"', 'name="display_name"', 'name="role_type"'):
        assert removed not in form
    assert form.count('type="password"') == 1
    assert "Sign in or join" in html
    assert "Continue with email" in html


def test_signup_without_handle_or_confirmation_generates_handle(client, db_path):
    r = signup_min(client)
    assert r.status_code == 302
    row = query(db_path, "SELECT * FROM users WHERE email = 'maya@example.org'")[0]
    assert row["handle"] == "maya_chen"
    assert row["display_name"] == "Maya Chen" and row["role_type"] == "builder"
    assert row["password_hash"] != "password123"
    with client.session_transaction() as sess:
        assert sess["user_id"] == row["id"]
    client.post("/logout")
    assert client.post("/login", data={"email": "maya_chen", "password": "password123"}).status_code == 302


def test_generated_handles_are_unique_and_valid(client, db_path):
    assert signup_min(client).status_code == 302
    assert signup_min(client, email="maya2@example.org").status_code == 302
    assert signup_min(client, email="maya3@example.org", display_name="Maya  Chen!").status_code == 302
    assert signup_min(client, email="jo@example.org", display_name="Jo").status_code == 302
    assert signup_min(client, email="sym@example.org", display_name="★★★").status_code == 302
    handles = [r["handle"] for r in query(db_path, "SELECT handle FROM users ORDER BY id")]
    assert handles[:3] == ["maya_chen", "maya_chen2", "maya_chen3"]
    assert handles[3] == "jo_member"
    assert handles[4] == "sym"
    for h in handles:
        assert re.fullmatch(r"[a-z0-9_]{3,30}", h), h


def test_posted_handle_is_still_honored(client, db_path):
    assert signup_min(client, handle="Custom_Handle").status_code == 302
    assert query(db_path, "SELECT handle FROM users")[0]["handle"] == "custom_handle"
    dup = signup_min(client, email="other@example.org", handle="custom_handle")
    assert dup.status_code == 400 and b"handle is taken" in dup.data


def test_streamlined_signup_validation(client, db_path):
    assert signup_min(client, email="bad").status_code == 400
    assert signup_min(client, email="nodisplay@example.org", display_name="").status_code == 302
    client.post("/logout")
    assert signup_min(client, role_type="admin").status_code == 400
    assert signup_min(client, password="short").status_code == 400
    assert query(db_path, "SELECT COUNT(*) FROM users")[0][0] == 1
    assert signup_min(client).status_code == 302
    dup = signup_min(client, display_name="Someone Else")
    assert dup.status_code == 400 and b"email already exists" in dup.data


def test_streamlined_signup_requires_csrf_when_enabled(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), CSRF_ENABLED=True)
    c = app.test_client()
    assert signup_min(c).status_code == 400
    page = c.get("/signup").data.decode()
    token = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
    assert signup_min(c, csrf_token=token).status_code == 302


# ------------------------------------------------------------ polish nits

def test_catalog_images_have_descriptive_alt(db_path):
    pid = make_problem(db_path, "Alt text problem", "alt-text-problem")
    add_media(db_path, pid, "image", "https://example.com/a.jpg", "Alt text problem")
    pid2 = make_problem(db_path, "Second problem", "second-problem")
    add_media(db_path, pid2, "image", "https://example.com/b.jpg", "A researcher holding a sample")
    html = public_client(db_path).get("/?q=Alt+text+problem").data.decode()
    assert 'alt=""' not in html
    assert 'src="https://example.com/a.jpg" alt="Alt text problem"' in html


def test_imageless_cards_do_not_repeat_domain(db_path):
    make_problem(db_path, "Plate problem", "plate-problem")
    pid = make_problem(db_path, "Thumb problem", "thumb-problem")
    add_media(db_path, pid, "image", "https://example.com/t.jpg")
    client = public_client(db_path)
    plate_html = client.get("/?q=Plate+problem").data.decode()
    thumb_html = client.get("/?q=Thumb+problem").data.decode()
    plate = next(c for c in re.findall(r'<article class="card problem-card.*?</article>', plate_html, flags=re.S) if "Plate problem" in c)
    thumb = next(c for c in re.findall(r'<article class="card problem-card.*?</article>', thumb_html, flags=re.S) if "Thumb problem" in c)
    assert 'card-plate-domain">Health' in plate
    assert 'class="eyebrow-domain"' not in plate
    assert 'class="eyebrow-domain">Health' in thumb


def test_redundant_media_captions_are_suppressed(db_path):
    pid = make_problem(db_path, "Caption problem", "caption-problem")
    add_media(db_path, pid, "image", "https://example.com/1.jpg", "  caption PROBLEM ", 0)
    add_media(db_path, pid, "image", "https://example.com/2.jpg", "", 1)
    add_media(db_path, pid, "image", "https://example.com/3.jpg", "Field team installing a filter", 2)
    html = public_client(db_path).get(f"/problems/{pid}").data.decode()
    figures = re.findall(r"<figure.*?</figure>", html, flags=re.S)
    assert len(figures) == 3
    assert "<figcaption" not in figures[0]
    assert "<figcaption" not in figures[1]
    assert "Field team installing a filter" in figures[2] and "<figcaption" in figures[2]
