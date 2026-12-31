"""Black-and-white 1200×675 map share cards, rendered with Pillow."""
from __future__ import annotations

import hashlib
import io
import json
import re
from functools import lru_cache

from .map_data import (
    PROBLEMS,
    find_country,
    format_burden,
    format_coverage,
    known_iso3,
    problem_rows,
)
from .map_geo import projected_countries
from .og_cards import SANS_FONT_PATH, SERIF_FONT_PATH, _font

WIDTH, HEIGHT = 1200, 675
CARD_DESIGN_VERSION = "7"
CARD_ENDORSEMENT = "WHO does not endorse this analysis."


def card_source_lines(meta) -> list[str]:
    lines = []
    for line in (meta.get("src_b"), meta.get("src_c")):
        if line and line not in lines:
            lines.append(line)
    return lines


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


def _paint_country(image, rings, fill, hatch_line=None, dots=False):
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
    elif dots:
        dotted = Image.new("RGB", image.size, fill)
        dd = ImageDraw.Draw(dotted)
        step = 6
        for y in range(1, HEIGHT, step):
            for x in range(1, WIDTH, step):
                dd.ellipse((x, y, x + 1, y + 1), fill=ND_LINE)
        image.paste(dotted, mask=mask)


KEY_SWATCH_W = 32
KEY_SWATCH_H = 23
KEY_SWATCH_X = 820
KEY_LABEL_GAP = 12
KEY_LABEL_X = KEY_SWATCH_X + KEY_SWATCH_W + KEY_LABEL_GAP


def _first_line_box(font, text):
    return font.getbbox(text, anchor="lt")


def _swatch_top_for_label(font, text, label_top):
    _left, top, _right, bottom = _first_line_box(font, text)
    line_mid = label_top + (top + bottom) / 2
    return int(round(line_mid - KEY_SWATCH_H / 2))


def _gap_swatch(image, x, y):
    from PIL import Image, ImageDraw

    swatch = Image.new("RGB", (KEY_SWATCH_W, KEY_SWATCH_H), GAP_FILL)
    sd = ImageDraw.Draw(swatch)
    for stripe in range(-KEY_SWATCH_H, KEY_SWATCH_W + KEY_SWATCH_H, 6):
        sd.line([(stripe, KEY_SWATCH_H), (stripe + KEY_SWATCH_H, 0)], fill="#FFFFFF", width=1)
    image.paste(swatch, (x, y))
    ImageDraw.Draw(image).rectangle((x, y, x + KEY_SWATCH_W, y + KEY_SWATCH_H), outline=INK)


def _other_swatch(image, x, y):
    from PIL import ImageDraw

    ImageDraw.Draw(image).rectangle((x, y, x + KEY_SWATCH_W, y + KEY_SWATCH_H), fill=OTHER, outline="#9A9A9A")


def _nodata_swatch(image, x, y):
    from PIL import Image, ImageDraw

    swatch = Image.new("RGB", (KEY_SWATCH_W, KEY_SWATCH_H), ND_FILL)
    sd = ImageDraw.Draw(swatch)
    for dy in range(3, KEY_SWATCH_H - 1, 5):
        for dx in range(3, KEY_SWATCH_W - 1, 5):
            sd.ellipse((dx, dy, dx + 1, dy + 1), fill=ND_LINE)
    image.paste(swatch, (x, y))
    ImageDraw.Draw(image).rectangle((x, y, x + KEY_SWATCH_W, y + KEY_SWATCH_H), outline=ND_LINE)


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


def render_country_card(problem: str, iso3: str) -> bytes | None:
    code = known_iso3(iso3)
    if code is None or problem not in PROBLEMS:
        return None
    return _country_card_bundle(problem, code)[0]


def country_card_layout(problem: str, iso3: str):
    code = known_iso3(iso3)
    if code is None or problem not in PROBLEMS:
        return None
    bundle = _country_card_bundle(problem, code)
    return bundle[1] if bundle[0] else None


def country_card_value_boxes(problem: str, iso3: str):
    """Return the fitted value boxes drawn on the production country card."""
    layout = country_card_layout(problem, iso3)
    if not layout:
        return None
    return {"left": layout["left"], "right": layout["right"]}


@lru_cache(maxsize=256)
def _country_card_bundle(problem: str, iso3: str):
    png, layout = _draw_country_card(problem, iso3)
    return png, layout


def _draw_country_card(problem: str, iso3: str):
    from PIL import Image, ImageDraw

    country = find_country(iso3)
    if country is None:
        return None, None
    row = _row_for(problem, country["iso3"])
    if row is None or not row["has_any"]:
        return None, None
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
    if left_box["unit"] or right_box["unit"]:
        unit_bottom = max(left_box["bbox"][3], right_box["bbox"][3])
        # Match the cervical/TB gap from the value block to the label.
        label_y = unit_bottom + 28
        source_y = label_y + 74
    else:
        label_y = 430
        source_y = 500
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

    label_boxes = []
    for i, line in enumerate(_wrap(f"{meta['burden_label']} ({meta['burden_year']})", unit_font, 520)):
        draw.text((52, label_y + i * 28), line, font=unit_font, fill=INK)
        label_boxes.append(draw.textbbox((52, label_y + i * 28), line, font=unit_font))
    for i, line in enumerate(_wrap(f"{meta['coverage_label']} ({meta['coverage_year']})", unit_font, 500)):
        draw.text((638, label_y + i * 28), line, font=unit_font, fill=INK)
        label_boxes.append(draw.textbbox((638, label_y + i * 28), line, font=unit_font))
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

    source_boxes = []
    sources = card_source_lines(meta)
    if len(sources) == 1:
        for i, line in enumerate(_src_lines(sources[0], 1040)):
            draw.text((52, source_y + i * 24), line, font=src_font, fill=SECONDARY)
            source_boxes.append(draw.textbbox((52, source_y + i * 24), line, font=src_font))
    else:
        for i, line in enumerate(_src_lines(meta["src_b"], 520)):
            draw.text((52, source_y + i * 24), line, font=src_font, fill=SECONDARY)
            source_boxes.append(draw.textbbox((52, source_y + i * 24), line, font=src_font))
        for i, line in enumerate(_src_lines(meta["src_c"], 500)):
            draw.text((638, source_y + i * 24), line, font=src_font, fill=SECONDARY)
            source_boxes.append(draw.textbbox((638, source_y + i * 24), line, font=src_font))

    footer_font = _font(20, 400, "sans")
    draw.line((52, 612, 1148, 612), fill=HAIR, width=1)
    draw.text((52, 638), meta["card_gap"], font=footer_font, fill=SECONDARY, anchor="ls")
    draw.text((1148, 638), "human-progress-lab.com", font=_font(20, 600, "sans"), fill=INK, anchor="rs")
    draw.text((52, 662), CARD_ENDORSEMENT, font=footer_font, fill=SECONDARY, anchor="ls")

    layout = {
        "left": left_box,
        "right": right_box,
        "labels": label_boxes,
        "sources": source_boxes,
        "footer_y": 612,
    }
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue(), layout


@lru_cache(maxsize=8)
def render_gap_card(problem: str = "cervical") -> bytes:
    return _gap_card_bundle(problem)[0]


def gap_card_layout(problem: str = "cervical"):
    return _gap_card_bundle(problem)[1]


@lru_cache(maxsize=8)
def _gap_card_bundle(problem: str = "cervical"):
    return _draw_gap_card(problem)


def _draw_gap_card(problem: str = "cervical"):
    from PIL import Image, ImageDraw

    meta = PROBLEMS[problem]
    image = Image.new("RGB", (WIDTH, HEIGHT), PAPER)
    draw = ImageDraw.Draw(image)
    boxes = []

    def _text(xy, text, font, fill, anchor=None):
        if anchor:
            draw.text(xy, text, font=font, fill=fill, anchor=anchor)
            boxes.append(draw.textbbox(xy, text, font=font, anchor=anchor))
        else:
            draw.text(xy, text, font=font, fill=fill)
            boxes.append(draw.textbbox(xy, text, font=font))

    _text((52, 48), "Human Progress Lab", _font(30, 500, "serif"), INK, anchor="ls")
    _text((1148, 48), f"WHERE THE GAP IS · {meta['card_tag']}", _font(18, 600, "sans"), SECONDARY, anchor="rs")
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
    _text((52, 128), line1, headline_font, INK)
    if line2:
        _text((52, 184), line2, headline_font, INK)

    mapped = {row["atlas_name"]: row for row in problem_rows(problem)}
    ox, oy = 28, 248
    for item in projected_countries(740, 330, pad=4):
        rings = [[(x + ox, y + oy) for x, y in ring] for ring in _parse_path(item["d"])]
        row = mapped.get(item["name"])
        if not row or not row["complete"]:
            _paint_country(image, rings, ND_FILL, dots=True)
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
    label_font = _font(20, 400, "sans")
    gap_label_font = _font(20, 700, "sans")
    analysis_font = _font(18, 600, "sans")
    _text((KEY_SWATCH_X, 250), "MAP KEY", _font(16, 700, "sans"), SECONDARY)
    key_rows = []

    def _draw_key_row(label, font, fill, paint, detail_lines=None):
        nonlocal y
        swatch_top = _swatch_top_for_label(font, label, y)
        paint(image, KEY_SWATCH_X, swatch_top)
        _text((KEY_LABEL_X, y), label, font, fill, anchor="lt")
        label_box = draw.textbbox((KEY_LABEL_X, y), label, font=font, anchor="lt")
        detail_boxes = []
        _left, top, _right, bottom = _first_line_box(font, label)
        y = y + bottom + 8
        previous_font = None
        for line, detail_font, detail_fill in detail_lines or ():
            if previous_font is not None and detail_font is not previous_font:
                y += 6
            _text((KEY_LABEL_X, y), line, detail_font, detail_fill, anchor="lt")
            detail_boxes.append(draw.textbbox((KEY_LABEL_X, y), line, font=detail_font, anchor="lt"))
            _dl, _dt, _dr, db = _first_line_box(detail_font, line)
            y = y + db + 4
            previous_font = detail_font
        key_rows.append({
            "label_text": label,
            "swatch": (KEY_SWATCH_X, swatch_top, KEY_SWATCH_X + KEY_SWATCH_W, swatch_top + KEY_SWATCH_H),
            "label": label_box,
            "detail": detail_boxes,
        })
        return y

    y = 275
    gap_details = [(line, key_font, SECONDARY) for line in _wrap_key(meta["card_gap"].replace("Gap: ", ""), key_font, 300)]
    analysis_lines = _wrap_key("Gap: Human Progress Lab analysis of " + meta["analysis_of"], analysis_font, 300)
    _draw_key_row(
        "In the gap",
        gap_label_font,
        INK,
        _gap_swatch,
        gap_details + [(line, analysis_font, INK) for line in analysis_lines],
    )
    y += 10
    _draw_key_row("Other countries with data", label_font, INK, _other_swatch)
    y += 10
    _draw_key_row("No data", label_font, INK, _nodata_swatch)

    draw.line((52, 584, 1148, 584), fill=HAIR, width=1)
    source_font = _font(20, 400, "sans")
    for index, line in enumerate(card_source_lines(meta)):
        _text((52, 612 + index * 24), line, source_font, SECONDARY, anchor="ls")
    _text((1148, 612), "human-progress-lab.com", _font(20, 600, "sans"), INK, anchor="rs")
    _text((52, 660), CARD_ENDORSEMENT, _font(20, 400, "sans"), SECONDARY, anchor="ls")

    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue(), {"boxes": boxes, "footer_y": 584, "key": key_rows}


def _hash_payload(payload) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:20]


def _country_hash_payload(problem, row):
    meta = PROBLEMS[problem]
    return {
        "design": CARD_DESIGN_VERSION,
        "kind": "country",
        "problem": problem,
        "iso3": row["iso3"],
        "name": row["name"],
        "burden": format_burden(problem, row["v"]["burden"]),
        "coverage": format_coverage(problem, row["v"]["coverage"]),
        "gap": row["gap"],
        "complete": row["complete"],
        "burden_label": meta["burden_label"],
        "coverage_label": meta["coverage_label"],
        "burden_year": meta["burden_year"],
        "coverage_year": meta["coverage_year"],
        "src_b": meta["src_b"],
        "src_c": meta["src_c"],
        "card_gap": meta["card_gap"],
        "card_tag": meta["card_tag"],
        "endorsement": CARD_ENDORSEMENT,
    }


def _gap_hash_payload(problem):
    meta = PROBLEMS[problem]
    rows = [
        (row["iso3"], row["gap"], row["complete"], row["has_any"])
        for row in problem_rows(problem)
    ]
    return {
        "design": CARD_DESIGN_VERSION,
        "kind": "gap",
        "problem": problem,
        "headline": meta["share_headline"],
        "card_gap": meta["card_gap"],
        "card_tag": meta["card_tag"],
        "analysis_of": meta["analysis_of"],
        "src_b": meta["src_b"],
        "src_c": meta["src_c"],
        "endorsement": CARD_ENDORSEMENT,
        "rows": rows,
    }


@lru_cache(maxsize=1)
def _precomputed_card_versions():
    country = {}
    gap = {}
    for problem in PROBLEMS:
        gap[problem] = _hash_payload(_gap_hash_payload(problem))
        for row in problem_rows(problem):
            if row["iso3"] and row["has_any"]:
                country[(problem, row["iso3"])] = _hash_payload(_country_hash_payload(problem, row))
    return country, gap


def country_card_version(problem: str, iso3: str) -> str | None:
    code = known_iso3(iso3)
    if code is None or problem not in PROBLEMS:
        return None
    return _precomputed_card_versions()[0].get((problem, code))


def gap_card_version(problem: str = "cervical") -> str:
    return _precomputed_card_versions()[1][problem]


_precomputed_card_versions()


def card_filename(problem: str, iso3: str) -> str:
    slug = {"cervical": "cervical-cancer", "tb": "tuberculosis", "water": "safe-water"}[problem]
    return f"human-progress-lab-{slug}-{iso3}.png"
