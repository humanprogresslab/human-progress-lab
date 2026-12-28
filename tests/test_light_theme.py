"""Warm Scientific Editorial light theme: tokens, self-hosted serif, CSP."""
from pathlib import Path

from app import create_app
from app.config import TestConfig

ROOT = Path(__file__).resolve().parent.parent
CSS = (ROOT / "app" / "static" / "style.css").read_text()
BASE_HTML = (ROOT / "app" / "templates" / "base.html").read_text()
SERIF = ROOT / "app" / "static" / "fonts" / "source-serif-4-latin.woff2"
INTER = ROOT / "app" / "static" / "fonts" / "inter-latin.woff2"

TOKENS = (
    "#FBF9F5",
    "#FFFFFF",
    "#E6E2D8",
    "#F3EFE6",
    "#181C20",
    "#525B66",
    "#0F6B63",
    "#0B524C",
    "#E6F3F1",
    "#B42318",
    "#FEF3F2",
    "#B54708",
    "#FFFAEB",
)

DARK_LEFTOVERS = (
    "color-scheme: dark",
    "#0a0c10",
    "#0A0C10",
    "#5eead4",
    "#5EEAD4",
    "#2dd4bf",
    "#2DD4BF",
    "#0a0d12",
    "#11151b",
    "fonts.googleapis.com",
    "fonts.gstatic.com",
)


def test_light_theme_tokens_and_self_hosted_serif_are_declared():
    for token in TOKENS:
        assert token in CSS, token
    assert "color-scheme: light" in CSS
    assert 'font-family: "Source Serif 4"' in CSS
    assert 'url("fonts/source-serif-4-latin.woff2")' in CSS
    assert 'url("fonts/inter-latin.woff2")' in CSS
    assert "font-variant-numeric: tabular-nums" in CSS
    assert "h1, h2 { font-family: var(--serif)" in CSS
    for leftover in DARK_LEFTOVERS:
        assert leftover not in CSS, leftover
        assert leftover not in BASE_HTML, leftover


def test_serif_and_inter_font_files_are_self_hosted_woff2():
    assert INTER.is_file()
    assert SERIF.is_file()
    assert INTER.read_bytes()[:4] == b"wOF2"
    assert SERIF.read_bytes()[:4] == b"wOF2"
    assert SERIF.stat().st_size > 10_000
    assert (ROOT / "app" / "static" / "fonts" / "SOURCE-SERIF-4-OFL.txt").is_file()


def test_pages_advertise_light_chrome_and_serve_local_fonts(db_path):
    app = create_app(TestConfig, DATABASE=str(db_path), SEED_SAMPLE_DATA=True)
    client = app.test_client()
    html = client.get("/").get_data(as_text=True)
    assert '<meta name="color-scheme" content="light">' in html
    assert '<meta name="theme-color" content="#FBF9F5">' in html
    assert "fonts/source-serif-4-latin.woff2" in html
    assert "fonts.googleapis.com" not in html
    assert "fonts.gstatic.com" not in html

    css = client.get("/static/style.css")
    assert css.status_code == 200
    body = css.get_data(as_text=True)
    assert "--bg: #FBF9F5" in body
    assert "--accent: #0F6B63" in body

    serif = client.get("/static/fonts/source-serif-4-latin.woff2")
    assert serif.status_code == 200
    assert serif.data[:4] == b"wOF2"
    inter = client.get("/static/fonts/inter-latin.woff2")
    assert inter.status_code == 200
    assert inter.data[:4] == b"wOF2"


def test_strict_csp_allows_only_self_hosted_fonts(client):
    response = client.get("/")
    csp = response.headers["Content-Security-Policy"]
    assert "font-src 'self'" in csp
    assert "style-src 'self' 'unsafe-inline'" in csp
    assert "script-src 'self'" in csp
    font_src = csp.split("font-src", 1)[1].split(";", 1)[0]
    assert "https:" not in font_src
    assert "http:" not in font_src
    html = response.get_data(as_text=True)
    assert "https://fonts." not in html
