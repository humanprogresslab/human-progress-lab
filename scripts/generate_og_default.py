#!/usr/bin/env python3
"""Regenerate app/static/og-default.png from the Field Atlas card renderer."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.og_cards import render_default_card  # noqa: E402

OUTPUT = ROOT / "app" / "static" / "og-default.png"


def main() -> None:
    OUTPUT.write_bytes(render_default_card())
    print(f"Wrote {OUTPUT} ({OUTPUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
