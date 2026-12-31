"""Heading faces, synthesis, and self-hosted font names."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CSS = (ROOT / "app" / "static" / "style.css").read_text()
FONTS = ROOT / "app" / "static" / "fonts"


def _ttfont():
    return pytest.importorskip("fontTools.ttLib").TTFont


def _win_name(path, name_id):
    font = _ttfont()(path)
    try:
        for rec in font["name"].names:
            if rec.nameID == name_id and rec.platformID == 3:
                return rec.toUnicode()
    finally:
        font.close()
    return None


def test_css_disables_synthesis_and_keeps_heading_weights_on_available_faces():
    assert "font-synthesis: none" in CSS
    assert "font-synthesis-weight: none" in CSS
    assert "font-kerning: normal" in CSS
    assert "font-weight: 650" not in CSS
    assert "h1, h2, h3, h4 { line-height: 1.15; margin: 0 0 8px; font-weight: 500;" in CSS
    assert 'font-weight: 400;\n  font-display: swap;\n  src: url("fonts/newsreader-400.woff2")' in CSS
    assert 'font-weight: 500;\n  font-display: swap;\n  src: url("fonts/newsreader-500.woff2")' in CSS


def test_newsreader_and_franklin_name_tables_match_the_css_weights():
    assert _win_name(FONTS / "newsreader-400.woff2", 2) == "Regular"
    assert _win_name(FONTS / "newsreader-500.woff2", 2) == "Medium"
    assert _win_name(FONTS / "newsreader-500.woff2", 6) == "Newsreader16pt-Medium"
    assert _win_name(FONTS / "libre-franklin-400.woff2", 1) == "Libre Franklin"
    assert _win_name(FONTS / "libre-franklin-400.woff2", 2) == "Regular"
    assert _win_name(FONTS / "libre-franklin-600.woff2", 2) == "SemiBold"


def test_static_newsreader_keeps_latin_capitals_digits_and_pv_kerning():
    for filename in ("newsreader-400.woff2", "newsreader-500.woff2"):
        font = _ttfont()(FONTS / filename)
        try:
            cmap = font.getBestCmap()
            missing = [
                chr(code)
                for code in list(range(65, 91)) + list(range(48, 58))
                if code not in cmap
            ]
            assert missing == [], filename
            assert "GPOS" in font
            features = [rec.FeatureTag for rec in font["GPOS"].table.FeatureList.FeatureRecord]
            assert "kern" in features
        finally:
            font.close()
