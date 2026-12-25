"""Human Progress Lab Problem Tracker: application factory."""
import json
import logging
import os
import sys
import time
from datetime import datetime, timezone

from flask import Flask, g, render_template, request
from werkzeug.middleware.proxy_fix import ProxyFix

from .config import Config, dev_secret_key


class JsonFormatter(logging.Formatter):
    """One JSON object per line, easy to read and to ship to a log service."""

    def format(self, record):
        payload = {
            "time": datetime.fromtimestamp(record.created, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for key in ("method", "path", "status", "duration_ms", "remote_addr"):
            if hasattr(record, key):
                payload[key] = getattr(record, key)
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(app) -> None:
    handler = logging.StreamHandler(sys.stdout)
    if app.config.get("LOG_FORMAT") == "json":
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    level = getattr(logging, str(app.config.get("LOG_LEVEL", "INFO")).upper(), logging.INFO)
    root = logging.getLogger()
    # Replace handlers we installed earlier so repeated create_app calls (tests) don't duplicate lines.
    root.handlers = [h for h in root.handlers if not getattr(h, "_hpl", False)]
    handler._hpl = True
    root.addHandler(handler)
    root.setLevel(level)
    app.logger.handlers = []
    app.logger.propagate = True
    app.logger.setLevel(level)


def resolve_secret_key(app) -> None:
    if app.config.get("SECRET_KEY"):
        return
    if app.config.get("PRODUCTION"):
        raise RuntimeError(
            "SECRET_KEY must be set in production. Generate one with: "
            "python -c 'import secrets; print(secrets.token_hex(32))'"
        )
    app.config["SECRET_KEY"] = dev_secret_key()
    if not app.config.get("TESTING"):
        app.logger.warning("SECRET_KEY is not set; using the development key in instance/.secret_key.")


def create_app(config_object=Config, **overrides):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_object)
    app.config.update(overrides)

    configure_logging(app)
    resolve_secret_key(app)

    if app.config.get("BEHIND_PROXY"):
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    os.makedirs(app.instance_path, exist_ok=True)
    db_dir = os.path.dirname(os.path.abspath(app.config["DATABASE"]))
    os.makedirs(db_dir, exist_ok=True)

    from . import db
    db.init_app(app)

    from . import security
    security.init_app(app)

    from .problems import bp as problems_bp
    from .auth import bp as auth_bp
    from .threads import bp as threads_bp
    from .newsletter import bp as newsletter_bp
    for blueprint in (problems_bp, auth_bp, threads_bp, newsletter_bp):
        app.register_blueprint(blueprint)

    register_template_helpers(app)
    register_error_handlers(app)
    register_request_logging(app)
    register_security_headers(app)

    # Create or migrate the schema on startup (idempotent, never drops data).
    with app.app_context():
        report = db.init_db()
        app.logger.info("Database ready at %s: %s", app.config["DATABASE"], report)

    return app


def register_request_logging(app):
    @app.before_request
    def start_timer():
        g.request_started = time.perf_counter()

    @app.after_request
    def log_request(response):
        if request.path.startswith("/static/") or request.path == "/health":
            return response
        started = g.get("request_started")
        duration = round((time.perf_counter() - started) * 1000, 1) if started else None
        app.logger.info(
            "%s %s -> %s", request.method, request.path, response.status_code,
            extra={"method": request.method, "path": request.path, "status": response.status_code,
                   "duration_ms": duration, "remote_addr": request.remote_addr},
        )
        return response


def register_security_headers(app):
    @app.after_request
    def set_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; "
            "form-action 'self'; frame-ancestors 'none'; base-uri 'self'",
        )
        if app.config.get("PRODUCTION"):
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        return response


def register_template_helpers(app):
    @app.template_filter("date")
    def format_date(value):
        if not value:
            return "—"
        try:
            dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            return dt.strftime("%b %-d, %Y")
        except ValueError:
            return str(value)[:10]

    @app.template_filter("datetime")
    def format_datetime(value):
        if not value:
            return "—"
        try:
            dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            return dt.strftime("%b %-d, %Y · %H:%M UTC")
        except ValueError:
            return str(value)

    @app.template_filter("css_key")
    def css_key(value):
        return "".join(ch if ch.isalnum() else "-" for ch in str(value or "").lower()).strip("-")


def register_error_handlers(app):
    def error_page(code, template, **ctx):
        try:
            return render_template(template, code=code, **ctx), code
        except Exception:  # the database or templates may be the thing that failed
            app.logger.exception("Failed to render error page %s", code)
            return f"{code} error", code, {"Content-Type": "text/plain; charset=utf-8"}

    @app.errorhandler(404)
    def not_found(e):
        return error_page(404, "errors/404.html")

    @app.errorhandler(413)
    def too_large(e):
        return error_page(413, "errors/generic.html", message="That submission is too large.")

    @app.errorhandler(500)
    def server_error(e):
        app.logger.error("Internal server error on %s %s", request.method, request.path,
                         exc_info=getattr(e, "original_exception", None) or None)
        try:
            from .db import get_db  # noqa: F401
            db_ = g.pop("db", None)
            if db_ is not None:
                db_.rollback()
                db_.close()
        except Exception:
            pass
        return error_page(500, "errors/500.html")
