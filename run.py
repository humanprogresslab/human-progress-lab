"""Development server: python run.py

Debug mode is opt-in (FLASK_DEBUG=1) so this entry point never exposes the
debugger by accident. Production should use gunicorn via wsgi:app.
"""
import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    debug = os.environ.get("FLASK_DEBUG", "0").strip().lower() in ("1", "true", "yes", "on")
    if debug and app.config.get("PRODUCTION"):
        raise SystemExit("Refusing to run the debug server in production. Use gunicorn wsgi:app.")
    app.run(
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "5000")),
        debug=debug,
    )
