"""WSGI entry point.

Vercel's Flask preset auto-detects this module because it exports ``app``.
The original request path is preserved, so Flask routes and ``/static/*`` work
without a ``vercel.json`` rewrite.

Local production-style serving:
  gunicorn -w 2 -b 0.0.0.0:8000 wsgi:app
"""
from app import create_app

app = create_app()
