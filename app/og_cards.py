"""Branded 1200x630 social preview cards, generated from problem records.

Cards are rendered with Pillow and a bundled font. A bounded in-process cache
stores PNG bytes only; nothing is written to disk or to the database, which
keeps this safe on Vercel and identical for SQLite and PostgreSQL.
"""
from __future__ import annotations

import hashlib
import io
import json
import math
import struct
import threading
import unicodedata
from collections import OrderedDict
from functools import lru_cache
from pathlib import Path

from flask import current_app, url_for

WIDTH, HEIGHT = 1200, 630
DESIGN_VERSION = "1"
CTA = "A place to start contributing."
FONT_PATH = Path(__file__).resolve().parent / "static" / "fonts" / "inter-variable.ttf"
CACHE_LIMIT = 64

TEAL = "#5eead4"
WHITE = "#f1f3f6"
MUTED = "#aab3c0"
LEFT, RIGHT = 80, 1120
CONTENT_WIDTH = RIGHT - LEFT
FOOTER_Y = 524

_lock = threading.RLock()
_cache: OrderedDict[str, bytes] = OrderedDict()


def _value(row, key, default=""):
    try:
        value = row[key]
    except (KeyError, IndexError, TypeError):
        return default
    return default if value is None else value


def _clean(value) -> str:
    text = unicodedata.normalize("NFC", str(value or ""))
    text = "".join(
        " " if unicodedata.category(ch) in ("Cc", "Cf") and ch not in ("\u200c", "\u200d") else ch
        for ch in text
    )
    return " ".join(text.split())


def card_data(problem) -> dict:
    from .cite import stage_display

    stage = stage_display(_clean(_value(problem, "stage"))) or "Exploring"
    return {
        "title": _clean(_value(problem, "title")),
        "domain": _clean(_value(problem, "domain")) or "General",
        "stage": stage,
    }


def card_version(problem) -> str:
    payload = json.dumps(
        [DESIGN_VERSION, card_data(problem)], ensure_ascii=False, sort_keys=True
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:20]


def clear_cache() -> None:
    with _lock:
        _cache.clear()


@lru_cache(maxsize=1)
def _supported_ranges() -> tuple:
    """Read the bundled TrueType font's Unicode cmap (format 12)."""
    data = FONT_PATH.read_bytes()
    count = struct.unpack_from(">H", data, 4)[0]
    cmap = None
    for i in range(count):
        tag, _, offset, _ = struct.unpack_from(">4sIII", data, 12 + 16 * i)
        if tag == b"cmap":
            cmap = offset
            break
    if cmap is None:
        raise ValueError("Preview font has no character map.")
    tables = struct.unpack_from(">H", data, cmap + 2)[0]
    for i in range(tables):
        platform, encoding, offset = struct.unpack_from(">HHI", data, cmap + 4 + 8 * i)
        start = cmap + offset
        if platform in (0, 3) and struct.unpack_from(">H", data, start)[0] == 12:
            groups = struct.unpack_from(">I", data, start + 12)[0]
            ranges = []
            for j in range(groups):
                first, last, glyph = struct.unpack_from(">III", data, start + 16 + 12 * j)
                if glyph == 0:
                    first += 1
                if first <= last:
                    ranges.append((first, last))
            return tuple(sorted(ranges))
    raise ValueError("Preview font has no supported Unicode character map.")


def _check_glyphs(text: str) -> None:
    from bisect import bisect_right

    ranges = _supported_ranges()
    starts = [r[0] for r in ranges]
    for ch in set(text):
        cp = ord(ch)
        i = bisect_right(starts, cp) - 1
        if i < 0 or cp > ranges[i][1]:
            # Prefer the generic branded card to an image with missing-glyph boxes.
            raise ValueError(f"Preview font does not contain U+{cp:04X}.")


@lru_cache(maxsize=256)
def _font(size: int, weight: int = 600):
    from PIL import ImageFont

    font = ImageFont.truetype(str(FONT_PATH), size=size)
    optical = max(14, min(32, size))
    font.set_variation_by_axes([optical, weight])
    return font


def _width(text: str, font, tracking: float = 0) -> float:
    if not text:
        return 0
    if not tracking:
        box = font.getbbox(text, anchor="ls")
        return max(font.getlength(text), box[2]) - min(0, box[0])
    return sum(font.getlength(ch) for ch in text) + tracking * (len(text) - 1)


def _clusters(word: str) -> list[str]:
    result: list[str] = []
    for ch in word:
        if result and unicodedata.category(ch).startswith("M"):
            result[-1] += ch
        else:
            result.append(ch)
    return result


def _wrap(text: str, font, width: float) -> list[str]:
    """Wrap every character into lines; split only words wider than a full line."""
    lines: list[str] = []
    current = ""

    def fits(value: str) -> bool:
        # Small margin allows for glyph bearings; final bounds are checked below.
        return font.getlength(value) <= width - 2

    for word in text.split():
        candidate = f"{current} {word}" if current else word
        if fits(candidate):
            current = candidate
            continue
        if current:
            lines.append(current)
            current = ""
        if fits(word):
            current = word
            continue
        for cluster in _clusters(word):
            if current and not fits(current + cluster):
                lines.append(current)
                current = cluster
            else:
                current += cluster
    if current:
        lines.append(current)
    return lines


def _balanced(text: str, font, width: float, lines: list[str]) -> list[str]:
    if len(lines) < 2:
        return lines
    # Avoid creating extra breaks inside words just to balance the lines.
    if any(font.getlength(word) > width - 2 for word in text.split()):
        return lines
    low, high = 1, int(width)
    best = lines
    while low <= high:
        mid = (low + high) // 2
        candidate = _wrap(text, font, mid)
        if len(candidate) <= len(lines):
            best = candidate
            high = mid - 1
        else:
            low = mid + 1
    return best


@lru_cache(maxsize=128)
def _title_layout(title: str, top: int) -> dict:
    bottom = FOOTER_Y - 26
    available = bottom - top
    for size in range(78, 11, -2):
        font = _font(size, 680)
        lines = _wrap(title, font, CONTENT_WIDTH)
        spacing = round(size * 1.12)
        broken = any(font.getlength(word) > CONTENT_WIDTH - 2 for word in title.split())
        # Prefer smaller type over breaking a long word, down to a readable size.
        if broken and size > 36:
            continue

        def bounds(candidate):
            boxes = [font.getbbox(line, anchor="ls") for line in candidate]
            height = (len(candidate) - 1) * spacing + boxes[-1][3] - boxes[0][1]
            return boxes, height

        boxes, height = bounds(lines)
        if height > available:
            continue
        balanced = _balanced(title, font, CONTENT_WIDTH, lines)
        balanced_boxes, balanced_height = bounds(balanced)
        if balanced_height <= available:
            lines, boxes, height = balanced, balanced_boxes, balanced_height
        if all(_width(line, font) <= CONTENT_WIDTH for line in lines):
            # Keep the title close to the domain, as in the directional mock.
            y = top + min((available - height) / 2, 48) - boxes[0][1]
            positions = [(LEFT - min(0, box[0]), y + i * spacing) for i, box in enumerate(boxes)]
            return {
                "size": size,
                "lines": lines,
                "positions": positions,
                "boxes": [
                    (x + box[0], yy + box[1], x + box[2], yy + box[3])
                    for (x, yy), box in zip(positions, boxes)
                ],
            }
    raise ValueError("Title cannot fit on the preview card.")


def title_layout(title: str, top: int = 242) -> dict:
    """Largest readable title layout that fits between the domain and footer."""
    title = _clean(title)
    if not title:
        raise ValueError("A preview card needs a title.")
    return _title_layout(title, top)


@lru_cache(maxsize=1)
def _background():
    from PIL import Image, ImageDraw

    # Compute the soft gradients at low resolution, then scale up smoothly.
    w, h = 300, 158
    small = Image.new("RGB", (w, h))
    pixels = []
    for y in range(h):
        for x in range(w):
            px, py = x / (w - 1) * WIDTH, y / (h - 1) * HEIGHT
            a = max(0.0, 1 - math.sqrt(((px - 1056) / 900) ** 2 + ((py + 63) / 520) ** 2) / 0.60)
            b = max(0.0, 1 - math.sqrt(((px + 120) / 700) ** 2 + ((py - 693) / 420) ** 2) / 0.60)
            base = [12 - 2 * y / (h - 1), 15 - 3 * y / (h - 1), 20 - 4 * y / (h - 1)]
            for c, (ca, cb) in enumerate(zip((45, 212, 191), (94, 234, 212))):
                base[c] = base[c] * (1 - 0.20 * a) + ca * 0.20 * a
                base[c] = base[c] * (1 - 0.08 * b) + cb * 0.08 * b
            pixels.append(tuple(round(v) for v in base))
    small.putdata(pixels)
    image = small.resize((WIDTH, HEIGHT), Image.Resampling.BICUBIC).convert("RGBA")

    grid = Image.new("RGBA", image.size, (0, 0, 0, 0))
    mask = Image.new("L", (w, h))
    mask.putdata([
        round(255 * max(0.0, 1 - math.sqrt(
            ((x / (w - 1) - 0.7) / 0.75) ** 2 + ((y / (h - 1) - 0.3) / 0.75) ** 2
        )))
        for y in range(h) for x in range(w)
    ])
    draw = ImageDraw.Draw(grid)
    for x in range(0, WIDTH, 48):
        draw.line((x, 0, x, HEIGHT), fill=(255, 255, 255, 8))
    for y in range(0, HEIGHT, 48):
        draw.line((0, y, WIDTH, y), fill=(255, 255, 255, 8))
    from PIL import ImageChops
    grid.putalpha(ImageChops.multiply(grid.getchannel("A"), mask.resize((WIDTH, HEIGHT))))
    image = Image.alpha_composite(image, grid)

    frame = Image.new("RGBA", image.size, (0, 0, 0, 0))
    ImageDraw.Draw(frame).rounded_rectangle(
        (28, 28, WIDTH - 29, HEIGHT - 29), radius=28, outline=(255, 255, 255, 25), width=1
    )
    return Image.alpha_composite(image, frame)


def _tracked(draw, xy, text, font, fill, tracking=0):
    x, y = xy
    if not tracking:
        draw.text((x, y), text, font=font, fill=fill, anchor="ls")
        return
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill, anchor="ls")
        x += font.getlength(ch) + tracking


def _logo(image, x: int, y: int) -> None:
    from PIL import Image, ImageDraw

    scale = 4
    size = 56
    logo = Image.new("RGBA", (size * scale, size * scale), (0, 0, 0, 0))
    d = ImageDraw.Draw(logo)
    d.rounded_rectangle(
        (scale, scale, (size - 1) * scale, (size - 1) * scale),
        radius=14 * scale, fill="#0c0e12", outline=(45, 212, 191, 150), width=round(1.5 * scale),
    )
    # Same H mark as the site favicon and homepage card.
    unit = 34 / 24 * scale
    offset = 11 * scale

    def point(px, py):
        return (offset + px * unit, offset + py * unit)

    stroke = round(2.4 * unit)
    for a, b in [((6, 5), (6, 19)), ((18, 5), (18, 19)), ((6, 12), (18, 12))]:
        pa, pb = point(*a), point(*b)
        d.line((pa, pb), fill=TEAL, width=stroke)
        for px, py in (pa, pb):
            r = stroke / 2
            d.ellipse((px - r, py - r, px + r, py + r), fill=TEAL)
    cx, cy = point(18, 5)
    r = 1.9 * unit
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill="#f2efe8")
    image.alpha_composite(logo.resize((size, size), Image.Resampling.LANCZOS), (x, y))


def render_card(problem) -> bytes:
    from PIL import Image, ImageDraw

    data = card_data(problem)
    domain = data["domain"].upper()
    stage = "Stage: " + data["stage"]
    _check_glyphs(data["title"] + domain + stage)
    if not data["title"]:
        raise ValueError("A preview card needs a title.")

    image = _background().copy()
    draw = ImageDraw.Draw(image)

    _logo(image, LEFT, 54)
    draw.text((LEFT + 74, 92), "Human Progress Lab", font=_font(28, 620), fill=WHITE, anchor="ls")
    draw.line((LEFT, 132, LEFT + 40, 132), fill=TEAL, width=2)
    _tracked(draw, (LEFT + 56, 139), "PROBLEMS WORTH SOLVING", _font(20, 640), TEAL, 3.2)

    # Standard domains use one pill. Unusually long custom domains wrap instead
    # of running outside the card.
    domain_size = 20
    domain_font = _font(domain_size, 640)
    tracking = 0.8
    if _width(domain, domain_font, tracking) <= CONTENT_WIDTH - 40:
        domain_lines = [domain]
    else:
        tracking = 0
        domain_lines = _wrap(domain, domain_font, CONTENT_WIDTH - 40)
        if len(domain_lines) > 3:
            raise ValueError("Domain cannot fit on the preview card.")

    pill_top = 170
    pill_height = 44 + (len(domain_lines) - 1) * 26
    pill_width = max(_width(line, domain_font, tracking) for line in domain_lines) + 40
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    ImageDraw.Draw(overlay).rounded_rectangle(
        (LEFT, pill_top, LEFT + pill_width, pill_top + pill_height),
        radius=22 if len(domain_lines) == 1 else 16,
        fill=(45, 212, 191, 18), outline=(94, 234, 212, 190), width=2,
    )
    image = Image.alpha_composite(image, overlay)
    draw = ImageDraw.Draw(image)
    for i, line in enumerate(domain_lines):
        _tracked(draw, (LEFT + 20, pill_top + 29 + i * 26), line, domain_font, TEAL, tracking)

    layout = title_layout(data["title"], top=pill_top + pill_height + 28)
    font = _font(layout["size"], 680)
    for line, position in zip(layout["lines"], layout["positions"]):
        draw.text(position, line, font=font, fill=WHITE, anchor="ls")

    draw.line((LEFT, FOOTER_Y, RIGHT, FOOTER_Y), fill=(53, 59, 66), width=1)
    cta_font = _font(24, 600)
    cta_width = _width(CTA, cta_font)
    stage_font = None
    for size in range(24, 11, -1):
        candidate = _font(size, 450)
        if _width(stage, candidate) <= CONTENT_WIDTH - cta_width - 40:
            stage_font = candidate
            break
    if stage_font is None:
        raise ValueError("Stage cannot fit on the preview card.")
    draw.text((LEFT, 568), stage, font=stage_font, fill=MUTED, anchor="ls")
    draw.text((RIGHT, 568), CTA, font=cta_font, fill=TEAL, anchor="rs")

    output = io.BytesIO()
    image.convert("RGB").save(output, format="PNG", compress_level=6)
    return output.getvalue()


def get_card(problem) -> bytes:
    """Return cached PNG bytes, keyed by the current rendered content."""
    key = card_version(problem)
    with _lock:
        cached = _cache.get(key)
        if cached is not None:
            _cache.move_to_end(key)
            return cached
        data = render_card(problem)
        _cache[key] = data
        while len(_cache) > CACHE_LIMIT:
            _cache.popitem(last=False)
        return data


def card_url(problem) -> str:
    from .seo import absolute_url

    return absolute_url(url_for(
        "main.problem_preview_card", problem_ref=str(problem["id"]), v=card_version(problem)
    ))


def share_card_url(problem) -> str | None:
    """Generate before advertising the card, so failures can use default metadata."""
    try:
        get_card(problem)
        return card_url(problem)
    except Exception:
        current_app.logger.exception(
            "Could not generate social preview card for problem %s", _value(problem, "id")
        )
        return None
