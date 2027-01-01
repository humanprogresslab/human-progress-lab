"""Human Progress Lab Problem Tracker: application factory."""
import json
import logging
import os
import sys
import time
from datetime import datetime, timezone

from flask import Flask, g, render_template, request
from markupsafe import Markup, escape
from werkzeug.middleware.proxy_fix import ProxyFix

from .config import (
    PREVIEW_SQLITE_LOG,
    Config,
    dev_secret_key,
    guard_preview_database_target,
    is_postgres_url,
    is_serverless,
    is_vercel_preview,
    redact_database_url,
    resolve_database_target,
    uses_isolated_vercel_database,
)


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


def _ensure_runtime_dirs(app) -> None:
    """Create local SQLite directories. Never write instance/ on serverless Postgres."""
    target = str(app.config.get("DATABASE") or "")
    if is_postgres_url(target):
        return
    db_dir = os.path.dirname(os.path.abspath(target))
    try:
        os.makedirs(db_dir, exist_ok=True)
        os.makedirs(app.instance_path, exist_ok=True)
    except OSError:
        if is_serverless() or app.config.get("SERVERLESS"):
            # Read-only project filesystem: SQLite belongs in /tmp.
            fallback = resolve_database_target() if uses_isolated_vercel_database() else "/tmp/hpl.db"
            app.config["DATABASE"] = fallback
            os.makedirs("/tmp", exist_ok=True)
            return
        raise


def create_app(config_object=Config, **overrides):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_object)
    app.config.update(overrides)
    # Preview isolation always wins over import-time Config values and over a
    # production Postgres URL left on the config object. Tests that pass an
    # explicit SQLite DATABASE keep that path; connect()/init_db() still refuse
    # production Postgres if a preview process is handed that URL later.
    if uses_isolated_vercel_database():
        if "DATABASE" not in overrides:
            target = resolve_database_target()
            app.config["DATABASE"] = target
            app.config["DATABASE_URL"] = target if is_postgres_url(target) else None
        else:
            app.config["DATABASE"] = guard_preview_database_target(app.config.get("DATABASE"))
    # CSRF cannot be turned off in production, even if HPL_CSRF=0 or an override
    # tries to disable it.
    if app.config.get("PRODUCTION"):
        app.config["CSRF_ENABLED"] = True

    configure_logging(app)
    resolve_secret_key(app)

    if app.config.get("BEHIND_PROXY"):
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    if uses_isolated_vercel_database():
        app.config["DATABASE"] = guard_preview_database_target(app.config.get("DATABASE"))

    _ensure_runtime_dirs(app)

    from . import db
    db.init_app(app)

    from . import canonical_host
    canonical_host.init_app(app)

    from . import security
    security.init_app(app)

    from .problems import bp as problems_bp
    from .auth import bp as auth_bp
    from .threads import bp as threads_bp
    from .newsletter import bp as newsletter_bp
    from .metrics import bp as metrics_bp
    from .open_calls import bp as open_calls_bp
    from .submissions import bp as submissions_bp
    from .inquiries import bp as inquiries_bp
    from .corrections import bp as corrections_bp
    from .open_roles import bp as open_roles_bp
    from .findings import bp as findings_bp
    from .ai_help import bp as ai_help_bp
    from .review import bp as review_bp
    from .world_map import bp as world_map_bp
    from .contrib import bp as contrib_bp
    from . import metrics
    from . import open_roles
    for blueprint in (problems_bp, auth_bp, threads_bp, newsletter_bp, metrics_bp, open_calls_bp, submissions_bp, inquiries_bp, corrections_bp, open_roles_bp, findings_bp, ai_help_bp, review_bp, world_map_bp, contrib_bp):
        app.register_blueprint(blueprint)
    metrics.init_app(app)
    open_roles.init_app(app)

    from . import share
    share.init_app(app)

    from . import analytics
    analytics.init_app(app)

    @app.context_processor
    def inject_social_auth():
        from .oauth import enabled_providers
        from .auth import current_pending_link, terms_are_live

        error = None
        pending_link = None
        try:
            from flask import session as flask_session
            error = flask_session.get("auth_error")
            pending_link = current_pending_link()
        except Exception:
            pass
        return {
            "oauth_providers": enabled_providers(),
            "terms_live": terms_are_live(),
            "inline_auth_error": error,
            "pending_link": pending_link,
            "linkedin_reserved": True,
        }

    configure_newsletter(app)

    register_share_metadata(app)
    register_atlas_context(app)
    register_preview_context(app)
    register_template_helpers(app)
    register_error_handlers(app)
    register_request_logging(app)
    register_security_headers(app)

    @app.after_request
    def clear_one_shot_auth_error(response):
        if response.status_code == 200 and response.mimetype == "text/html":
            from flask import session as flask_session
            flask_session.pop("auth_error", None)
        return response

    # Create or migrate the schema on startup (idempotent, never drops data).
    with app.app_context():
        if uses_isolated_vercel_database() and not is_postgres_url(app.config.get("DATABASE")):
            app.logger.info(PREVIEW_SQLITE_LOG)
        report = db.init_db()
        app.logger.info("Database ready at %s: %s", redact_database_url(app.config["DATABASE"]), report)

    return app



def configure_newsletter(app):
    """Resolve SUBSTACK_URL / SUBSTACK_MODE once and expose them to templates as ``newsletter``.

    newsletter.mode is the effective mode (local | link | embed). link/embed fall
    back to local when SUBSTACK_URL is missing or not a valid https URL.
    """
    from .config import newsletter_settings

    settings = newsletter_settings(app.config.get("SUBSTACK_URL"), app.config.get("SUBSTACK_MODE"))
    app.config["NEWSLETTER"] = settings
    requested = str(app.config.get("SUBSTACK_MODE") or "local").strip().lower()
    if requested in ("link", "embed") and settings["mode"] == "local":
        app.logger.warning(
            "SUBSTACK_MODE=%s but SUBSTACK_URL is empty or not a valid https URL; showing the local newsletter form.",
            requested,
        )
    elif requested not in ("local", "link", "embed"):
        app.logger.warning("Unknown SUBSTACK_MODE=%r; showing the local newsletter form.", requested)

    @app.context_processor
    def inject_newsletter():
        return {"newsletter": app.config["NEWSLETTER"]}


def content_security_policy(app) -> str:
    """CSP for every response. Frames: YouTube privacy embeds and Substack signup embeds.

    https://*.substack.com is always allowed; a configured custom Substack domain
    (e.g. https://newsletter.example.org) is added as its exact origin.
    """
    frame_sources = ["https://www.youtube-nocookie.com", "https://*.substack.com"]
    settings = app.config.get("NEWSLETTER") or {}
    origin = settings.get("origin") or ""
    host = origin[len("https://"):].split(":")[0] if origin else ""
    if origin and host != "substack.com" and not host.endswith(".substack.com") and origin not in frame_sources:
        frame_sources.append(origin)
    csp = (
        "default-src 'self'; img-src 'self' data: https:; frame-src " + " ".join(frame_sources) + "; "
        "style-src 'self' 'unsafe-inline'; script-src 'self'; font-src 'self'; "
        "object-src 'none'; form-action 'self'; frame-ancestors 'none'; base-uri 'self'"
    )
    from .analytics import posthog_connect_sources, posthog_settings

    settings = posthog_settings(app.config)
    if settings["enabled"]:
        # Self-hosted SDK: script-src stays 'self'. connect-src must list 'self'
        # plus ingest and assets hosts so same-origin fetch (e.g. matters toggle) still works.
        csp += "; connect-src " + " ".join(posthog_connect_sources(settings))
    return csp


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
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        response.headers.setdefault("Content-Security-Policy", content_security_policy(app))
        if app.config.get("PRODUCTION"):
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        return response


def register_share_metadata(app):
    """Expose default canonical / Open Graph values to every template as ``seo``."""
    from flask import request

    from .seo import DEFAULT_DESCRIPTION, absolute_url, default_og_image_url, public_base_url

    @app.context_processor
    def inject_seo():
        base = public_base_url()
        return {"seo": {
            "base": base,
            "site_name": "Human Progress Lab",
            "description": DEFAULT_DESCRIPTION,
            "url": absolute_url(request.path),
            "image": default_og_image_url(),
        }}


def register_preview_context(app):
    """Show a Field Atlas notice on Vercel preview deployments only."""

    @app.context_processor
    def inject_preview():
        return {"preview_build": is_vercel_preview()}


def register_atlas_context(app):
    """Expose catalog counts and the last update date to the Field Atlas chrome."""

    @app.context_processor
    def inject_atlas():
        empty = {"problem_count": 0, "open_call_count": 0, "updated_label": ""}
        empty_payload = {"atlas": empty, "outside_contribution": None}
        try:
            from .atlas import edition_context, featured_outside_contribution
            from .db import get_db
            db = get_db()
            contribution = None
            try:
                contribution = featured_outside_contribution(db)
            except Exception:
                contribution = None
            return {
                "atlas": edition_context(db),
                "outside_contribution": contribution,
            }
        except Exception:
            return empty_payload


SHOWN_IN_STUDIES_PREFIX = "Shown in studies:"


def render_note_content(value):
    """Escape note text, then bold a leading ``Shown in studies:`` prefix.

    The wrap is applied after escaping so the rest of the content stays as
    safe as ``{{ n.content }}``. Stored note text is unchanged.
    """
    escaped = escape("" if value is None else str(value))
    prefix = SHOWN_IN_STUDIES_PREFIX
    if str(escaped).startswith(prefix):
        return Markup("<strong>") + escape(prefix) + Markup("</strong>") + escaped[len(prefix) :]
    return escaped


def register_template_helpers(app):
    app.jinja_env.filters["note_content"] = render_note_content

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

    def _art_local(value):
        from .findings import art_zone

        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(art_zone())

    @app.template_filter("art")
    def format_art(value):
        if not value:
            return "—"
        try:
            local = _art_local(value)
            hour = local.hour % 12 or 12
            ampm = "AM" if local.hour < 12 else "PM"
            return f"{local.strftime('%b')} {local.day}, {local.year}, {hour}:{local.strftime('%M')} {ampm} ART"
        except ValueError:
            return str(value)

    @app.template_filter("art_date")
    def format_art_date(value):
        if not value:
            return "—"
        try:
            local = _art_local(value)
            return f"{local.strftime('%b')} {local.day}, {local.year}"
        except ValueError:
            return str(value)[:10]

    @app.template_filter("art_time")
    def format_art_time(value):
        if not value:
            return ""
        try:
            local = _art_local(value)
            hour = local.hour % 12 or 12
            ampm = "AM" if local.hour < 12 else "PM"
            return f"{hour}:{local.strftime('%M')} {ampm} ART"
        except ValueError:
            return ""

    @app.template_filter("source_label")
    def format_source_label(value):
        from urllib.parse import urlsplit

        raw = (value or "").strip()
        if not raw:
            return ""
        parts = urlsplit(raw)
        host = (parts.netloc or "").removeprefix("www.")
        path = parts.path or ""
        if path == "/":
            path = ""
        label = f"{host}{path}".rstrip("/")
        return label or raw

    from .cite import embed_preview

    app.jinja_env.filters["cite_preview"] = embed_preview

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

    @app.errorhandler(429)
    def too_many(e):
        return error_page(429, "errors/generic.html", message="Too many requests. Please wait and try again.")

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
