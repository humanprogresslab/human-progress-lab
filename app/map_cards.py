"""Black-and-white 1200×675 map share cards, rendered with Pillow."""
from __future__ import annotations

import io
import re
from functools import lru_cache

from .map_data import (
    PROBLEMS,
    find_country,
    format_burden,
    format_coverage,
    problem_rows,
)
from .map_geo import projected_countries
from .og_cards import SANS_FONT_PATH, SERIF_FONT_PATH, _font

WIDTH, HEIGHT = 1200, 675
INK = "#111111"
PAPER = "#FFFFFF"
SECONDARY = "#3D3D3D"
HAIR = "#CFCFCF"
OTHER = "#E3E3E3"
ND_FILL = "#F4F4F4"
ND_LINE = "#6E6E6E"
GAP_FILL = "#1A1A1A"

_PATH_TOKEN = re.compile(r"[MLZ]|-?\d+(?:\.\d+)?")


def _parse_path(d: str):
    tokens = _PATH_TOKEN.findall(d)
    rings = []
    current = []
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok == "M":
            if current:
                rings.append(current)
            current = [(float(tokens[i + 1]), float(tokens[i + 2]))]
            i += 3
        elif tok == "L":
            current.append((float(tokens[i + 1]), float(tokens[i + 2])))
            i += 3
        elif tok == "Z":
            if current:
                rings.append(current)
            current = []
            i += 1
        else:
            i += 1
    if current:
        rings.append(current)
    return rings


def _draw_hatch(draw, rings, fill, line, step=7):
    if not rings:
        return
    draw.polygon([pt for ring in rings for pt in ring], fill=fill)
    xs = [p[0] for ring in rings for p in ring]
    ys = [p[1] for ring in rings for p in ring]
    if not xs:
        return
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    # Overlay diagonal strokes; the polygon clip is approximate but reads as hatch.
    x = min_x - (max_y - min_y)
    while x < max_x + (max_y - min_y):
        draw.line([(x, max_y), (x + (max_y - min_y), min_y)], fill=line, width=1)
        x += step


def _mask_polygon(size, rings):
    from PIL import Image, ImageDraw

    mask = Image.new("L", size, 0)
    md = ImageDraw.Draw(mask)
    for ring in rings:
        if len(ring) >= 3:
            md.polygon(ring, fill=255)
    return mask


def _paint_country(image, rings, fill, hatch_line=None):
    from PIL import Image, ImageDraw

    if not rings:
        return
    overlay = Image.new("RGB", image.size, fill)
    mask = _mask_polygon(image.size, rings)
    image.paste(overlay, mask=mask)
    if hatch_line:
        hatch = Image.new("RGB", image.size, fill)
        hd = ImageDraw.Draw(hatch)
        step = 7
        for x in range(-HEIGHT, WIDTH + HEIGHT, step):
            hd.line([(x, HEIGHT), (x + HEIGHT, 0)], fill=hatch_line, width=1)
        image.paste(hatch, mask=mask)


def _row_for(problem, iso3):
    for row in problem_rows(problem):
        if row["iso3"] == iso3:
            return row
    return None


VALUE_MAX_WIDTH = 520
LEFT_VALUE_X = 52
RIGHT_VALUE_X = 638
LEFT_COLUMN_END = 600
RIGHT_COLUMN_END = 1148


def _split_card_value(text: str):
    if text.endswith(" million"):
        return text[: -len(" million")], "million"
    return text, None


def _fit_font(text, start, weight, family, max_width, minimum=28):
    size = start
    font = _font(size, weight, family)
    while size > minimum and font.getlength(text) > max_width:
        size -= 2
        font = _font(size, weight, family)
    return font, size


def _draw_card_value(draw, text, x, baseline, max_width):
    number, unit = _split_card_value(text)
    num_font, num_size = _fit_font(number, 120, 500, "serif", max_width, minimum=36)
    draw.text((x, baseline), number, font=num_font, fill=INK, anchor="ls")
    box = draw.textbbox((x, baseline), number, font=num_font, anchor="ls")
    unit_baseline = None
    if unit:
        unit_font, _unit_size = _fit_font(unit, max(28, min(40, num_size // 3)), 500, "sans", max_width, minimum=18)
        unit_baseline = baseline + 38
        draw.text((x, unit_baseline), unit, font=unit_font, fill=INK, anchor="ls")
        unit_box = draw.textbbox((x, unit_baseline), unit, font=unit_font, anchor="ls")
        box = (
            min(box[0], unit_box[0]),
            min(box[1], unit_box[1]),
            max(box[2], unit_box[2]),
            max(box[3], unit_box[3]),
        )
    return {
        "text": text,
        "number": number,
        "unit": unit,
        "bbox": box,
        "width": box[2] - box[0],
        "unit_baseline": unit_baseline,
        "number_size": num_size,
    }


def country_card_value_boxes(problem: str, iso3: str):
    """Return the fitted value boxes drawn on a country card."""
    from PIL import Image, ImageDraw

    country = find_country(iso3)
    if country is None:
        return None
    row = _row_for(problem, country["iso3"])
    if row is None or not row["has_any"]:
        return None
    image = Image.new("RGB", (WIDTH, HEIGHT), PAPER)
    draw = ImageDraw.Draw(image)
    left_val = format_burden(problem, row["v"]["burden"]) or "No data"
    right_val = format_coverage(problem, row["v"]["coverage"]) or "No data"
    left = _draw_card_value(draw, left_val, LEFT_VALUE_X, 400, VALUE_MAX_WIDTH)
    right = _draw_card_value(
        draw, right_val, RIGHT_VALUE_X, 400, min(VALUE_MAX_WIDTH, RIGHT_COLUMN_END - RIGHT_VALUE_X)
    )
    return {"left": left, "right": right}


def render_country_card(problem: str, iso3: str) -> bytes | None:
    return _render_country_card(problem, (iso3 or "").upper())


@lru_cache(maxsize=256)
def _render_country_card(problem: str, iso3: str) -> bytes | None:
    from PIL import Image, ImageDraw

    country = find_country(iso3)
    if country is None:
        return None
    row = _row_for(problem, country["iso3"])
    if row is None or not row["has_any"]:
        return None
    meta = PROBLEMS[problem]
    image = Image.new("RGB", (WIDTH, HEIGHT), PAPER)
    draw = ImageDraw.Draw(image)
    brand = _font(30, 500, "serif")
    tag = _font(19, 600, "sans")
    draw.text((52, 48), "Human Progress Lab", font=brand, fill=INK, anchor="ls")
    draw.text((1148, 48), meta["card_tag"], font=tag, fill=SECONDARY, anchor="rs")
    draw.rectangle((52, 62, 1148, 64), fill=INK)

    name = country["name"]
    size = 92
    name_font = _font(size, 500, "serif")
    while size > 42 and name_font.getlength(name) > 720:
        size -= 4
        name_font = _font(size, 500, "serif")
    draw.text((52, 168), name, font=name_font, fill=INK, anchor="ls")

    status = "In the gap" if row["gap"] else (
        "Not in the gap" if row["complete"] else "Not enough data to assess the gap"
    )
    sw = 25
    if row["gap"]:
        swatch = Image.new("RGB", (sw, 19), PAPER)
        sd = ImageDraw.Draw(swatch)
        for x in range(-19, sw + 19, 4):
            sd.line([(x, 19), (x + 19, 0)], fill=INK, width=1)
        image.paste(swatch, (52, 196))
        draw.rectangle((52, 196, 52 + sw, 196 + 19), outline=INK)
    else:
        draw.rectangle((52, 196, 52 + sw, 196 + 19), fill=OTHER, outline=INK)
    draw.text((86, 212), status, font=_font(20, 700, "sans"), fill=INK, anchor="ls")
    draw.text((86 + _font(20, 700, "sans").getlength(status) + 12, 212),
              "Human Progress Lab analysis", font=_font(20, 500, "sans"), fill=SECONDARY, anchor="ls")

    locator = projected_countries(330, 180, pad=2)
    ox, oy = 822, 91
    for item in locator:
        rings = [[(x + ox, y + oy) for x, y in ring] for ring in _parse_path(item["d"])]
        fill = INK if item["name"] == country["atlas_name"] else "#D6D6D6"
        _paint_country(image, rings, fill)
        for ring in rings:
            if len(ring) >= 2:
                draw.line(ring + [ring[0]], fill=PAPER, width=1)
    target = next((item for item in locator if item["name"] == country["atlas_name"]), None)
    if target:
        draw.ellipse(
            (ox + target["cx"] - 20, oy + target["cy"] - 20, ox + target["cx"] + 20, oy + target["cy"] + 20),
            outline=INK, width=2,
        )

    draw.line((52, 279, 1148, 279), fill=INK, width=1)
    draw.line((600, 300, 600, 560), fill=HAIR, width=1)
    unit_font = _font(25, 500, "sans")
    src_font = _font(20, 400, "sans")
    left_val = format_burden(problem, row["v"]["burden"]) or "No data"
    right_val = format_coverage(problem, row["v"]["coverage"]) or "No data"
    left_box = _draw_card_value(draw, left_val, LEFT_VALUE_X, 400, VALUE_MAX_WIDTH)
    right_box = _draw_card_value(
        draw, right_val, RIGHT_VALUE_X, 400, min(VALUE_MAX_WIDTH, RIGHT_COLUMN_END - RIGHT_VALUE_X)
    )
    label_y = 448 if left_box["unit"] or right_box["unit"] else 430
    source_y = 522 if left_box["unit"] or right_box["unit"] else 500
    def _wrap(text, font, max_width):
        words = text.split()
        lines, current = [], ""
        for word in words:
            trial = (current + " " + word).strip()
            if font.getlength(trial) <= max_width:
                current = trial
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines

    for i, line in enumerate(_wrap(f"{meta['burden_label']} ({meta['burden_year']})", unit_font, 520)):
        draw.text((52, label_y + i * 28), line, font=unit_font, fill=INK)
    for i, line in enumerate(_wrap(f"{meta['coverage_label']} ({meta['coverage_year']})", unit_font, 500)):
        draw.text((638, label_y + i * 28), line, font=unit_font, fill=INK)
    def _src_lines(text, max_width):
        words = text.split()
        lines, current = [], ""
        for word in words:
            trial = (current + " " + word).strip()
            if src_font.getlength(trial) <= max_width:
                current = trial
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines[:3]

    for i, line in enumerate(_src_lines(meta["src_b"], 520)):
        draw.text((52, source_y + i * 24), line, font=src_font, fill=SECONDARY)
    for i, line in enumerate(_src_lines(meta["src_c"], 500)):
        draw.text((638, source_y + i * 24), line, font=src_font, fill=SECONDARY)

    draw.line((52, 620, 1148, 620), fill=HAIR, width=1)
    draw.text((52, 650), meta["card_gap"], font=_font(20, 400, "sans"), fill=SECONDARY, anchor="ls")
    draw.text((1148, 650), "human-progress-lab.com", font=_font(20, 600, "sans"), fill=INK, anchor="rs")

    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


@lru_cache(maxsize=8)
def render_gap_card(problem: str = "cervical") -> bytes:
    from PIL import Image, ImageDraw

    meta = PROBLEMS[problem]
    image = Image.new("RGB", (WIDTH, HEIGHT), PAPER)
    draw = ImageDraw.Draw(image)
    draw.text((52, 48), "Human Progress Lab", font=_font(30, 500, "serif"), fill=INK, anchor="ls")
    draw.text((1148, 48), f"WHERE THE GAP IS · {meta['card_tag']}", font=_font(18, 600, "sans"), fill=SECONDARY, anchor="rs")
    draw.rectangle((52, 62, 1148, 64), fill=INK)
    headline = meta["share_headline"]
    headline_font = _font(48, 500, "serif")
    words = headline.split()
    line1, line2 = headline, ""
    if headline_font.getlength(headline) > 1090:
        mid = max(1, len(words) // 2)
        line1 = " ".join(words[:mid])
        line2 = " ".join(words[mid:])
        while mid < len(words) - 1 and headline_font.getlength(line1) < headline_font.getlength(line2):
            mid += 1
            line1 = " ".join(words[:mid])
            line2 = " ".join(words[mid:])
    draw.text((52, 128), line1, font=headline_font, fill=INK)
    if line2:
        draw.text((52, 184), line2, font=headline_font, fill=INK)

    mapped = {row["atlas_name"]: row for row in problem_rows(problem)}
    ox, oy = 28, 248
    for item in projected_countries(740, 330, pad=4):
        rings = [[(x + ox, y + oy) for x, y in ring] for ring in _parse_path(item["d"])]
        row = mapped.get(item["name"])
        if not row or not row["complete"]:
            _paint_country(image, rings, ND_FILL, ND_LINE)
        elif row["gap"]:
            _paint_country(image, rings, GAP_FILL, "#FFFFFF")
        else:
            _paint_country(image, rings, OTHER)
        for ring in rings:
            if len(ring) >= 2:
                draw.line(ring + [ring[0]], fill=PAPER, width=1)

    def _wrap_key(text, font, max_width):
        words = text.split()
        lines, current = [], ""
        for word in words:
            trial = (current + " " + word).strip()
            if font.getlength(trial) <= max_width:
                current = trial
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines

    key_font = _font(18, 400, "sans")
    draw.text((820, 250), "MAP KEY", font=_font(16, 700, "sans"), fill=SECONDARY)
    gap_swatch = Image.new("RGB", (32, 23), GAP_FILL)
    sd = ImageDraw.Draw(gap_swatch)
    for x in range(-23, 40, 6):
        sd.line([(x, 23), (x + 23, 0)], fill="#FFFFFF", width=1)
    image.paste(gap_swatch, (820, 275))
    draw.rectangle((820, 275, 852, 298), outline=INK)
    draw.text((864, 294), "In the gap", font=_font(20, 700, "sans"), fill=INK)
    y = 322
    for line in _wrap_key(meta["card_gap"].replace("Gap: ", ""), key_font, 300):
        draw.text((864, y), line, font=key_font, fill=SECONDARY)
        y += 22
    y += 8
    for line in _wrap_key("Gap: Human Progress Lab analysis of " + meta["analysis_of"], _font(18, 600, "sans"), 300):
        draw.text((864, y), line, font=_font(18, 600, "sans"), fill=INK)
        y += 22
    y += 10
    draw.rectangle((820, y, 852, y + 23), fill=OTHER, outline="#9A9A9A")
    draw.text((864, y + 18), "Other countries with data", font=_font(20, 400, "sans"), fill=INK)
    y += 40
    nd_swatch = Image.new("RGB", (32, 23), ND_FILL)
    nd = ImageDraw.Draw(nd_swatch)
    for x in range(-23, 40, 6):
        nd.line([(x, 23), (x + 23, 0)], fill=ND_LINE, width=1)
    image.paste(nd_swatch, (820, y))
    draw.rectangle((820, y, 852, y + 23), outline=ND_LINE)
    draw.text((864, y + 18), "No data", font=_font(20, 400, "sans"), fill=INK)

    draw.line((52, 600, 1148, 600), fill=HAIR, width=1)
    draw.text((52, 632), meta["src_b"], font=_font(20, 400, "sans"), fill=SECONDARY, anchor="ls")
    draw.text((1148, 632), "human-progress-lab.com", font=_font(20, 600, "sans"), fill=INK, anchor="rs")
    draw.text((52, 658), meta["src_c"], font=_font(20, 400, "sans"), fill=SECONDARY, anchor="ls")

    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def country_card_version(problem: str, iso3: str) -> str | None:
    return _country_card_version(problem, (iso3 or "").upper())


@lru_cache(maxsize=256)
def _country_card_version(problem: str, iso3: str) -> str | None:
    png = render_country_card(problem, iso3)
    if not png:
        return None
    import hashlib

    return hashlib.sha256(png).hexdigest()[:20]


@lru_cache(maxsize=8)
def gap_card_version(problem: str = "cervical") -> str:
    import hashlib

    return hashlib.sha256(render_gap_card(problem)).hexdigest()[:20]


def card_filename(problem: str, iso3: str) -> str:
    slug = {"cervical": "cervical-cancer", "tb": "tuberculosis", "water": "safe-water"}[problem]
    return f"human-progress-lab-{slug}-{iso3}.png"
