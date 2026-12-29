#!/usr/bin/env python3
"""Regenerate app/static/og-default.png from the Field Atlas card renderer."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import create_app  # noqa: E402
from app.og_cards import catalog_problem_count, render_default_card  # noqa: E402

OUTPUT = ROOT / "app" / "static" / "og-default.png"


def main() -> None:
    app = create_app()
    with app.app_context():
        count = catalog_problem_count()
        OUTPUT.write_bytes(render_default_card(problem_count=count))
    print(f"Wrote {OUTPUT} ({OUTPUT.stat().st_size} bytes, {count or 0} problems)")


if __name__ == "__main__":
    main()
