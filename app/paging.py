"""Page-number helpers for catalog and open-call lists."""
from __future__ import annotations


def parse_page(raw) -> int:
    """Return a 1-based page number, falling back to 1 for missing or invalid input."""
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return 1
    return value if value > 0 else 1


def clamp_page(total: int, page: int, page_size: int) -> tuple[int, int, int]:
    """Return ``(page, pages, offset)`` for a list of ``total`` items."""
    size = max(1, int(page_size))
    pages = max(1, (max(0, int(total)) + size - 1) // size)
    page = min(max(parse_page(page), 1), pages)
    offset = (page - 1) * size
    return page, pages, offset
