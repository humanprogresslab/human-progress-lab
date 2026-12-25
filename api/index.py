"""Vercel serverless entry point.

Vercel loads the top-level ``app`` WSGI object from this module. All routes,
including ``/static/*``, are handled by the Flask application.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import create_app  # noqa: E402

app = create_app()
