"""Optional Vercel WSGI export.

The Flask preset loads ``wsgi.py`` at the project root and preserves the
original request path. This module remains as a secondary export of the same
application. Do not rewrite requests to ``/api/index``: that overwrites
``PATH_INFO`` and makes every Flask route 404.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import create_app  # noqa: E402

app = create_app()
