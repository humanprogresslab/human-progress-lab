"""Field Atlas 1200x630 social preview cards, generated from problem records.

Cards are rendered with Pillow and bundled Newsreader / Libre Franklin fonts.
A bounded in-process cache stores PNG bytes only; nothing is written to disk
or to the database, which keeps this safe on Vercel and identical for SQLite
and PostgreSQL.
"""
from __future__ import annotations

import hashlib
import io
import json
import struct
import threading
import unicodedata
from collections import OrderedDict
from functools import lru_cache
from pathlib import Path

from flask import current_app, has_app_context, url_for

WIDTH, HEIGHT = 1200, 630
DESIGN_VERSION = "3"
SITE_DOMAIN = "human-progress-lab.vercel.app"
WORDMARK = "Human Progress Lab"
HOME_KICKER = "Public problem catalog"
HOME_HEADLINE = (
    "Aiming AI, science, and builders at real human problems — "
    "tracking bottlenecks, breakthroughs, and where help is needed."
)
HOME_DECK = (
    "A free, public map of real human problems "
    "and the open questions that still need answers."
)
TITLE_DETAIL_GAP = 24
DETAIL_LINE_GAP = 30
DETAIL_STAGE_GAP = 18

FONT_DIR = Path(__file__).resolve().parent / "static" / "fonts"
SERIF_FONT_PATH = FONT_DIR / "newsreader-variable.ttf"
SERIF_ITALIC_FONT_PATH = FONT_DIR / "newsreader-italic-variable.ttf"
SANS_FONT_PATH = FONT_DIR / "libre-franklin-variable.ttf"
# Primary font used by failure tests and glyph fallback.
FONT_PATH = SERIF_FONT_PATH
FONT_FILES = (SERIF_FONT_PATH, SERIF_ITALIC_FONT_PATH, SANS_FONT_PATH)
CACHE_LIMIT = 64

PAPER = "#F8F5EE"
INK = "#161614"
SECONDARY = "#52504A"
RULE = "#DDD6C8"
TERRACOTTA = "#9E3F24"
OLIVE = "#3F5E43"
LEFT, RIGHT = 72, 1128
CONTENT_WIDTH = RIGHT - LEFT
RULE_Y = 108
FOOTER_Y = 548
FOOTER_TEXT_Y = 586

_lock = threading.RLock()
_cache: OrderedDict[str, bytes] = OrderedDict()


def _value(row, key, default=""):
    try:
        value = row[key]
    except (KeyError, IndexError, TypeError):
        return default
    return default if value is None else value


_SUBSCRIPT_DIGITS = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
_SUPERSCRIPT_DIGITS = str.maketrans("⁰¹⁴⁵⁶⁷⁸⁹", "01456789")


def _clean(value) -> str:
    text = unicodedata.normalize("NFC", str(value or ""))
    text = "".join(
        " " if unicodedata.category(ch) in ("Cc", "Cf") and ch not in ("\u200c", "\u200d") else ch
        for ch in text
    )
    # Map subscript digits to ASCII so catalog formulas stay readable in the bundled fonts.
    text = text.translate(_SUBSCRIPT_DIGITS).translate(_SUPERSCRIPT_DIGITS)
    return " ".join(text.split())


def _lookup_bottleneck(problem) -> str:
    explicit = _clean(_value(problem, "bottleneck") or _value(problem, "bottleneck_title"))
    if explicit:
        return explicit
    problem_id = _value(problem, "id", None)
    if not problem_id or not has_app_context():
        return ""
    try:
        from .cite import fetch_top_bottleneck
        from .db import get_db

        row = fetch_top_bottleneck(get_db(), problem_id)
    except Exception:
        return ""
    return _clean(row["title"]) if row else ""


def _summary_line(problem) -> str:
    from .seo import first_sentence

    description = _clean(_value(problem, "description"))
    if not description:
        return ""
    return _clean(first_sentence(description).rstrip("."))


def _vague_bottleneck(text: str) -> bool:
    """Short label-like bottleneck titles that say less than the problem summary."""
    words = text.split()
    return 0 < len(words) <= 8 and len(text) < 70


def catalog_problem_count() -> int | None:
    if not has_app_context():
        return None
    try:
        from .db import get_db

        row = get_db().execute("SELECT COUNT(*) AS n FROM problems").fetchone()
        count = int(row["n"] if row is not None else 0)
    except Exception:
        return None
    return count or None


def home_deck(problem_count: int | None = None) -> str:
    if problem_count is None:
        problem_count = catalog_problem_count()
    if problem_count:
        noun = "problem" if problem_count == 1 else "problems"
        return (
            f"A free, public map of {problem_count} real human {noun} "
            "and the open questions that still need answers."
        )
    return HOME_DECK


def card_data(problem) -> dict:
    from .cite import stage_display

    raw_stage = _clean(_value(problem, "stage"))
    stage = stage_display(raw_stage) if raw_stage else ""
    progress = _value(problem, "progress", None)
    try:
        progress = None if progress in ("", None) else int(progress)
    except (TypeError, ValueError):
        progress = None
    bottleneck = _lookup_bottleneck(problem)
    summary = _summary_line(problem)
    if bottleneck and summary and _vague_bottleneck(bottleneck):
        bottleneck = ""
    elif bottleneck:
        summary = ""
    return {
        "title": _clean(_value(problem, "title")),
        "domain": _clean(_value(problem, "domain")) or "General",
        "stage": stage,
        "progress": progress,
        "bottleneck": bottleneck,
        "summary": summary,
    }


@lru_cache(maxsize=1)
def design_fingerprint() -> str:
    """Hash of the template code, design version, and bundled card fonts."""
    digest = hashlib.sha256()
    digest.update(DESIGN_VERSION.encode("utf-8"))
    digest.update(Path(__file__).read_bytes())
    for path in FONT_FILES:
        digest.update(path.name.encode("utf-8"))
        digest.update(path.read_bytes())
    return digest.hexdigest()[:16]


def card_version(problem) -> str:
    payload = json.dumps(
        [DESIGN_VERSION, design_fingerprint(), card_data(problem)],
        ensure_ascii=False,
        sort_keys=True,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:20]


def default_card_version() -> str:
    """Cache-bust the homepage card when the catalog count or design changes."""
    count = catalog_problem_count() or 0
    payload = json.dumps(
        [DESIGN_VERSION, design_fingerprint(), count],
        ensure_ascii=False,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:20]


def clear_cache() -> None:
    with _lock:
        _cache.clear()
    design_fingerprint.cache_clear()
    _ranges_for.cache_clear()
    _supported_ranges.cache_clear()
    _font.cache_clear()
    _title_layout.cache_clear()


def _cmap_offset(data: bytes) -> int:
    count = struct.unpack_from(">H", data, 4)[0]
    for i in range(count):
        tag, _, offset, _ = struct.unpack_from(">4sIII", data, 12 + 16 * i)
        if tag == b"cmap":
            return offset
    raise ValueError("Preview font has no character map.")


def _ranges_from_format12(data: bytes, start: int) -> list[tuple[int, int]]:
    groups = struct.unpack_from(">I", data, start + 12)[0]
    ranges = []
    for j in range(groups):
        first, last, glyph = struct.unpack_from(">III", data, start + 16 + 12 * j)
        if glyph == 0:
            first += 1
        if first <= last:
            ranges.append((first, last))
    return ranges


def _ranges_from_format4(data: bytes, start: int) -> list[tuple[int, int]]:
    seg_count = struct.unpack_from(">H", data, start + 6)[0] // 2
    end_codes = start + 14
    start_codes = end_codes + 2 * seg_count + 2
    id_deltas = start_codes + 2 * seg_count
    id_range_offsets = id_deltas + 2 * seg_count
    ranges: list[tuple[int, int]] = []
    run_start = None
    run_end = None

    def glyph_for(cp: int, index: int) -> int:
        delta = struct.unpack_from(">h", data, id_deltas + 2 * index)[0]
        range_offset = struct.unpack_from(">H", data, id_range_offsets + 2 * index)[0]
        if range_offset == 0:
            return (cp + delta) & 0xFFFF
        glyph_index = (
            id_range_offsets + 2 * index + range_offset + 2 * (cp - struct.unpack_from(">H", data, start_codes + 2 * index)[0])
        )
        glyph = struct.unpack_from(">H", data, glyph_index)[0]
        return 0 if glyph == 0 else (glyph + delta) & 0xFFFF

    for i in range(seg_count):
        start_cp = struct.unpack_from(">H", data, start_codes + 2 * i)[0]
        end_cp = struct.unpack_from(">H", data, end_codes + 2 * i)[0]
        if start_cp == 0xFFFF and end_cp == 0xFFFF:
            continue
        for cp in range(start_cp, end_cp + 1):
            if glyph_for(cp, i):
                if run_start is None:
                    run_start = run_end = cp
                elif cp == run_end + 1:
                    run_end = cp
                else:
                    ranges.append((run_start, run_end))
                    run_start = run_end = cp
            elif run_start is not None:
                ranges.append((run_start, run_end))
                run_start = run_end = None
    if run_start is not None:
        ranges.append((run_start, run_end))
    return ranges


@lru_cache(maxsize=8)
def _ranges_for(path: str) -> tuple:
    """Read a TrueType font cmap (format 4 or 12) into Unicode ranges."""
    data = Path(path).read_bytes()
    cmap = _cmap_offset(data)
    tables = struct.unpack_from(">H", data, cmap + 2)[0]
    format12 = None
    format4 = None
    for i in range(tables):
        platform, encoding, offset = struct.unpack_from(">HHI", data, cmap + 4 + 8 * i)
        start = cmap + offset
        fmt = struct.unpack_from(">H", data, start)[0]
        if platform in (0, 3) and fmt == 12:
            format12 = start
        elif platform in (0, 3) and fmt == 4 and format4 is None:
            format4 = start
    if format12 is not None:
        ranges = _ranges_from_format12(data, format12)
    elif format4 is not None:
        ranges = _ranges_from_format4(data, format4)
    else:
        raise ValueError("Preview font has no supported Unicode character map.")
    return tuple(sorted(ranges))


@lru_cache(maxsize=1)
def _supported_ranges() -> tuple:
    return _ranges_for(str(FONT_PATH))


def _check_glyphs(text: str, path: Path | None = None) -> None:
    from bisect import bisect_right

    ranges = _ranges_for(str(path or FONT_PATH))
    starts = [r[0] for r in ranges]
    for ch in set(text):
        if ch.isspace():
            continue
        cp = ord(ch)
        i = bisect_right(starts, cp) - 1
        if i < 0 or cp > ranges[i][1]:
            # Prefer the generic branded card to an image with missing-glyph boxes.
            raise ValueError(f"Preview font does not contain U+{cp:04X}.")


@lru_cache(maxsize=256)
def _font(size: int, weight: int = 500, family: str = "serif"):
    from PIL import ImageFont

    if family == "sans":
        path = SANS_FONT_PATH
        font = ImageFont.truetype(str(path), size=size)
        font.set_variation_by_axes([max(100, min(900, weight))])
        return font
    path = SERIF_ITALIC_FONT_PATH if family == "italic" else FONT_PATH
    font = ImageFont.truetype(str(path), size=size)
    optical = max(6, min(72, size))
    font.set_variation_by_axes([max(200, min(800, weight)), optical])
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


def _fit_line(text: str, font, width: float) -> str:
    """Fit text on one line, truncating only at a word boundary."""
    return _truncate_words(text, font, width)


def _truncate_words(text: str, font, width: float) -> str:
    text = _clean(text)
    if not text:
        return ""
    if _width(text, font) <= width:
        return text
    ellipsis = "…"
    if _width(ellipsis, font) > width:
        return ""
    best = ""
    current = ""
    for word in text.split():
        candidate = f"{current} {word}".strip()
        marked = candidate + ellipsis
        if _width(marked, font) <= width:
            current = candidate
            best = marked
        else:
            break
    return best


def wrap_detail(text: str, font, width: float, max_lines: int) -> list[str]:
    """Wrap a bottleneck or summary, truncating the last line on a word boundary."""
    text = _clean(text)
    if not text or max_lines < 1:
        return []
    lines = _wrap(text, font, width)
    if len(lines) <= max_lines:
        return lines
    kept = lines[: max_lines - 1]
    last = _truncate_words(" ".join(lines[max_lines - 1 :]), font, width)
    if last:
        kept.append(last)
    return kept


@lru_cache(maxsize=128)
def _title_layout(title: str, top: int, bottom: int, family: str, weight: int) -> dict:
    available = bottom - top
    for size in range(64, 11, -2):
        font = _font(size, weight, family)
        lines = _wrap(title, font, CONTENT_WIDTH)
        spacing = round(size * 1.12)
        broken = any(font.getlength(word) > CONTENT_WIDTH - 2 for word in title.split())
        if broken and size > 28:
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
            y = top + min((available - height) / 2, 28) - boxes[0][1]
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


def title_layout(title: str, top: int = 176, bottom: int | None = None) -> dict:
    """Largest readable title layout that fits between the domain and footer."""
    title = _clean(title)
    if not title:
        raise ValueError("A preview card needs a title.")
    return _title_layout(title, top, FOOTER_Y - 28 if bottom is None else bottom, "serif", 500)


def _tracked(draw, xy, text, font, fill, tracking=0):
    x, y = xy
    if not tracking:
        draw.text((x, y), text, font=font, fill=fill, anchor="ls")
        return
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill, anchor="ls")
        x += font.getlength(ch) + tracking


def _new_canvas():
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (WIDTH, HEIGHT), PAPER)
    draw = ImageDraw.Draw(image)
    return image, draw


def _draw_chrome(draw, kicker: str, kicker_fill: str) -> None:
    wordmark_font = _font(34, 500, "serif")
    draw.text((LEFT, 78), WORDMARK, font=wordmark_font, fill=INK, anchor="ls")
    draw.rectangle((LEFT, RULE_Y, RIGHT, RULE_Y + 1), fill=INK)
    kicker_font = _font(15, 600, "sans")
    _tracked(draw, (LEFT, 148), kicker.upper(), kicker_font, kicker_fill, 1.6)
    draw.rectangle((LEFT, FOOTER_Y, RIGHT, FOOTER_Y), fill=RULE)
    footer_font = _font(16, 500, "sans")
    draw.text((LEFT, FOOTER_TEXT_Y), SITE_DOMAIN, font=footer_font, fill=SECONDARY, anchor="ls")


def _stage_line(data: dict) -> str:
    parts = []
    if data.get("stage"):
        parts.append("Stage: " + data["stage"])
    if data.get("progress") is not None:
        parts.append(f"Estimated progress: {data['progress']}%")
    return " · ".join(parts)


def _baseline_for_top(font, text: str, top: float) -> float:
    box = font.getbbox(text, anchor="ls")
    return top - box[1]


def _text_box(font, text: str, baseline: float) -> tuple[float, float, float, float]:
    box = font.getbbox(text, anchor="ls")
    return (LEFT + box[0], baseline + box[1], LEFT + box[2], baseline + box[3])


def _reserved_below_title(detail_lines: int, has_stage: bool) -> int:
    reserved = 16
    if detail_lines:
        reserved += TITLE_DETAIL_GAP + detail_lines * DETAIL_LINE_GAP
    if has_stage:
        reserved += DETAIL_STAGE_GAP + 24
    return reserved


def problem_card_layout(problem) -> dict:
    """Geometry for a problem card, used by the renderer and overlap tests."""
    data = card_data(problem)
    if not data["title"]:
        raise ValueError("A preview card needs a title.")
    detail = data["bottleneck"] or data["summary"]
    stage_line = _stage_line(data)
    detail_font = _font(22, 400, "sans")
    stage_font = _font(18, 500, "sans")
    stage_line = _fit_line(stage_line, stage_font, CONTENT_WIDTH) if stage_line else ""

    title_top = 176
    has_stage = bool(stage_line)

    def layout_title(detail_lines: int):
        bottom = FOOTER_Y - _reserved_below_title(detail_lines if detail else 0, has_stage)
        return title_layout(data["title"], top=title_top, bottom=bottom)

    try:
        layout = layout_title(2 if detail else 0)
    except ValueError:
        detail = ""
        layout = title_layout(data["title"], top=title_top, bottom=FOOTER_Y - _reserved_below_title(0, has_stage))

    max_lines = 3 if detail and len(layout["lines"]) <= 2 else 2
    if detail and max_lines == 3:
        try:
            layout = layout_title(3)
        except ValueError:
            max_lines = 2
            layout = layout_title(2)
        if len(layout["lines"]) > 2:
            max_lines = 2
            layout = layout_title(2)

    placed = _place_problem_detail(
        data, layout, detail, detail_font, stage_font, stage_line, max_lines
    )
    shown = " ".join(item["text"] for item in placed["detail_lines"])
    full = " ".join(detail.split()) if detail else ""
    if detail and shown != full:
        fitted = _fit_full_detail(data, detail, stage_font, stage_line, has_stage, title_top)
        if fitted is not None:
            return fitted
    return placed


def _place_problem_detail(data, layout, detail, detail_font, stage_font, stage_line, max_lines):
    detail_lines = wrap_detail(detail, detail_font, CONTENT_WIDTH, max_lines) if detail else []
    title_bottom = max(box[3] for box in layout["boxes"])
    detail_boxes = []
    cursor_top = title_bottom + TITLE_DETAIL_GAP
    for line in detail_lines:
        baseline = _baseline_for_top(detail_font, line, cursor_top)
        box = _text_box(detail_font, line, baseline)
        detail_boxes.append({"text": line, "baseline": baseline, "box": box})
        cursor_top = box[3] + (DETAIL_LINE_GAP - (box[3] - box[1]))
        if cursor_top < box[3] + 6:
            cursor_top = box[3] + 8

    stage_draw = None
    if stage_line:
        stage_top = (detail_boxes[-1]["box"][3] if detail_boxes else title_bottom) + DETAIL_STAGE_GAP
        baseline = _baseline_for_top(stage_font, stage_line, stage_top)
        box = _text_box(stage_font, stage_line, baseline)
        if box[3] >= FOOTER_Y - 8 and detail_boxes:
            detail_boxes = detail_boxes[:-1]
            stage_top = (detail_boxes[-1]["box"][3] if detail_boxes else title_bottom) + DETAIL_STAGE_GAP
            baseline = _baseline_for_top(stage_font, stage_line, stage_top)
            box = _text_box(stage_font, stage_line, baseline)
        if box[3] < FOOTER_Y - 6:
            stage_draw = {"text": stage_line, "baseline": baseline, "box": box}

    # Drop detail lines that would collide with the stage or footer.
    limit = (stage_draw["box"][1] - 8) if stage_draw else (FOOTER_Y - 10)
    detail_boxes = [item for item in detail_boxes if item["box"][3] <= limit]

    return {
        "data": data,
        "title": layout,
        "detail_lines": detail_boxes,
        "stage": stage_draw,
        "detail_font": detail_font,
        "stage_font": stage_font,
        "title_detail_gap": (
            detail_boxes[0]["box"][1] - title_bottom if detail_boxes else None
        ),
    }


def _fit_full_detail(data, detail, stage_font, stage_line, has_stage, title_top):
    """Show a long bottleneck in full when the default card would truncate it."""
    full = " ".join(detail.split())
    for size in (22, 20, 18):
        detail_font = _font(size, 400, "sans")
        for line_count in (3, 4):
            try:
                bottom = FOOTER_Y - _reserved_below_title(line_count, has_stage)
                layout = title_layout(data["title"], top=title_top, bottom=bottom)
            except ValueError:
                continue
            placed = _place_problem_detail(
                data, layout, detail, detail_font, stage_font, stage_line, line_count
            )
            shown = " ".join(item["text"] for item in placed["detail_lines"])
            if shown != full or not placed["detail_lines"]:
                continue
            title_bottom = max(box[3] for box in layout["boxes"])
            if placed["detail_lines"][0]["box"][1] - title_bottom < 22:
                continue
            last = placed["detail_lines"][-1]["box"][3]
            if placed["stage"]:
                if placed["stage"]["box"][1] < last or placed["stage"]["box"][3] >= FOOTER_Y:
                    continue
            elif last >= FOOTER_Y - 10:
                continue
            return placed
    return None


def render_card(problem) -> bytes:
    data = card_data(problem)
    if not data["title"]:
        raise ValueError("A preview card needs a title.")

    kicker = data["domain"]
    detail = data["bottleneck"] or data["summary"]
    stage_line = _stage_line(data)
    serif_text = WORDMARK + data["title"]
    sans_text = kicker + detail + stage_line + SITE_DOMAIN
    _check_glyphs(serif_text, SERIF_FONT_PATH)
    _check_glyphs(sans_text, SANS_FONT_PATH)

    image, draw = _new_canvas()
    _draw_chrome(draw, kicker, OLIVE)

    placed = problem_card_layout(problem)
    font = _font(placed["title"]["size"], 500, "serif")
    for line, position in zip(placed["title"]["lines"], placed["title"]["positions"]):
        draw.text(position, line, font=font, fill=INK, anchor="ls")
    for item in placed["detail_lines"]:
        draw.text((LEFT, item["baseline"]), item["text"], font=placed["detail_font"], fill=SECONDARY, anchor="ls")
    if placed["stage"]:
        draw.text(
            (LEFT, placed["stage"]["baseline"]),
            placed["stage"]["text"],
            font=placed["stage_font"],
            fill=OLIVE,
            anchor="ls",
        )

    output = io.BytesIO()
    image.save(output, format="PNG", compress_level=6)
    return output.getvalue()


def render_default_card(problem_count: int | None = None) -> bytes:
    """Homepage / fallback card using the current Field Atlas headline."""
    deck = home_deck(problem_count)
    _check_glyphs(WORDMARK + HOME_HEADLINE, SERIF_ITALIC_FONT_PATH)
    _check_glyphs(HOME_KICKER + deck + SITE_DOMAIN, SANS_FONT_PATH)
    _check_glyphs(WORDMARK, SERIF_FONT_PATH)

    image, draw = _new_canvas()
    _draw_chrome(draw, HOME_KICKER, TERRACOTTA)

    layout = _title_layout(HOME_HEADLINE, 176, 430, "italic", 400)
    font = _font(layout["size"], 400, "italic")
    for line, position in zip(layout["lines"], layout["positions"]):
        draw.text(position, line, font=font, fill=INK, anchor="ls")

    deck_font = _font(22, 400, "sans")
    deck_top = max(box[3] for box in layout["boxes"]) + 36
    for i, line in enumerate(_wrap(deck, deck_font, CONTENT_WIDTH)[:2]):
        draw.text((LEFT, deck_top + i * 30), line, font=deck_font, fill=SECONDARY, anchor="ls")

    output = io.BytesIO()
    image.save(output, format="PNG", compress_level=6)
    return output.getvalue()


def _cached_png(key: str, render) -> bytes:
    with _lock:
        cached = _cache.get(key)
        if cached is not None:
            _cache.move_to_end(key)
            return cached
        data = render()
        _cache[key] = data
        while len(_cache) > CACHE_LIMIT:
            _cache.popitem(last=False)
        return data


def get_card(problem) -> bytes:
    """Return cached PNG bytes, keyed by the current rendered content."""
    return _cached_png(card_version(problem), lambda: render_card(problem))


def get_default_card() -> bytes:
    """Return the cached homepage card for the live published problem count."""
    count = catalog_problem_count()
    return _cached_png(
        "home:" + default_card_version(),
        lambda: render_default_card(problem_count=count),
    )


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


def default_card_url() -> str:
    from .seo import absolute_url

    return absolute_url(url_for("main.default_preview_card", v=default_card_version()))


def share_default_card_url() -> str | None:
    """Generate before advertising the homepage card, so failures can use the static file."""
    try:
        get_default_card()
        return default_card_url()
    except Exception:
        current_app.logger.exception("Could not generate homepage social preview card")
        return None
