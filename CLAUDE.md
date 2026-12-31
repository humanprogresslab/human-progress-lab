# Human Progress Lab — guide for coding agents

Flask app with SQLite by default. Keep it simple and portable: no new frameworks, no ORM unless a later phase explicitly adopts one, no frontend build step.

PostgreSQL is used when `DATABASE_URL` or `POSTGRES_URL` is set. `postgres://` is normalized to `postgresql://`. Local `python run.py` and `pytest` stay on SQLite unless a Postgres URL is provided.

Vercel preview and development (`VERCEL_ENV` of `preview` or `development`, after strip and lower) never use `DATABASE_URL` or `POSTGRES_*`. `resolve_database_target()` sends those deployments to ephemeral SQLite at `/tmp/hpl-preview.db`, or to `PREVIEW_DATABASE_URL` when that dedicated URL is a distinct `postgres://` / `postgresql://` or absolute `sqlite:///` target.

## Commands

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python run.py                 # http://127.0.0.1:5000
FLASK_DEBUG=1 python run.py   # local debugger
python -m pytest -q           # tests; keep them green
gunicorn --bind 0.0.0.0:8000 wsgi:app
flask --app wsgi init-db      # create/migrate DB (idempotent)
```

## Architecture

- `app/__init__.py`: `create_app()` factory. Configures logging, secret key, ProxyFix, blueprints, security headers, error handlers. Runs `init_db()` on startup.
- `app/config.py`: env-driven settings. Production = `HPL_ENV=production`, `VERCEL=1`, or `VERCEL_ENV=production`.
- `app/db.py`: raw `sqlite3` or `psycopg` v3 adapter, schema, additive migrations, seed data, vocabularies (`STATUSES`, `THREAD_TYPES`, `ROLE_TYPES`, ...). Routes keep `?` placeholders, `INSERT OR IGNORE`, and `cursor.lastrowid`.
- `app/security.py`: loads `g.user`, CSRF check on POST/PUT/PATCH/DELETE, `safe_next()`, `curator_required`. Production ignores `HPL_CSRF=0`. Review API approve/reject posts skip CSRF and require `Authorization: Bearer $REVIEW_API_TOKEN`. An empty token disables that API.
- `app/rate_limit.py`: DB-backed limits for login, signup, subscribe, and community writes. Fail-open on transient DB errors.
- Blueprints: `problems.py` (`main`), `auth.py`, `threads.py`, `newsletter.py`, `metrics.py`, `submissions.py`, `inquiries.py`, `open_calls.py`, `open_roles.py`, `findings.py`, `review.py`. Community notes stay pending until `/admin/notes` or the review API approves them.
- Templates in `app/templates/`, CSS in `app/static/style.css`. Jinja autoescaping is on.
- `wsgi.py`: WSGI entry point for Vercel's Flask preset (`app = create_app()`). The preset preserves the original request path.

## Conventions

- Always use parameterized SQL (`?` placeholders). Never interpolate user input into SQL. Dynamic `ORDER BY` / column names must come from a fixed allow-list.
- Every POST form includes `<input type="hidden" name="csrf_token" value="{{ csrf_token() }}">`.
- State-changing routes are POST only.
- Threads, comments, upvotes: require `g.user`. New community text is saved as `pending` and hidden from public views until approved. Existing rows default to `published`.
- Catalog writes (problems, status, research notes): decorate with `@curator_required`.
- Validate and length-limit form input in the route module; flash errors.
- External links go through the `safe_url` filter (http/https only).
- Redirect targets from users go through `safe_next()`.
- Schema changes: additive, idempotent, recorded via `schema_meta`. Never drop or rewrite user data in a migration. Back up the DB first.
- Do not commit `instance/`, `*.db`, `.env`, or `.venv/`.
- Add or update pytest coverage for behavior changes. Tests use a temp SQLite database via `TestConfig` unless a Postgres integration URL is available.
- On Vercel, do not write `instance/.secret_key` or `instance/hpl.db`. Production requires `SECRET_KEY` and a Postgres URL.

## Deploy

- Vercel: set `SECRET_KEY` and `DATABASE_URL`/`POSTGRES_URL` (Neon). Use the Flask preset so `wsgi.py` handles every route. Do not rewrite requests to `/api/index`. Production site: https://human-progress-lab.com. `SITE_URL` defaults to that origin.

## Phase 2

See `docs/PHASE2.md` for commitments, follows, filtering, and migrations.
