# Human Progress Lab · Problem Tracker (Phase 1)

A Flask app for tracking important problems, the existing work on them, and
community discussion about progress. SQLite is the zero-config default for local
development and tests. Set `DATABASE_URL` or `POSTGRES_URL` to use PostgreSQL
in production, including Vercel serverless.

## Phase 1 features

- **Problem catalog** at `/` with search and filters (status, domain, priority).
- **Problem detail pages** at `/problems/<id>` and `/problems/<slug>`: description, status, stage, progress, research notes / existing work, and discussion threads.
- **Accounts**: signup, login (email or handle), logout. Passwords are hashed with Werkzeug (scrypt). Sessions are signed cookies.
- **Typed threads** per problem: `progress_update`, `existing_work`, `working_on_it`, `blocker`, `discussion`, with type filters and Top / New sorting.
- **Comments** on threads, with one level of replies.
- **Upvotes** on threads (toggle, one per user, enforced by a unique constraint).
- **Newsletter capture** in the footer (`email_subscribers`). Nothing is emailed yet. The footer can switch to a Substack link or embed via `SUBSTACK_URL` / `SUBSTACK_MODE`.
- **CSRF protection** on every POST. **`/health`** for uptime checks.
- **First-party DAU**: successful HTML page views are counted with a daily HMAC of IP + User-Agent. Raw IP and User-Agent are never stored. **`GET /api/metrics`** returns aggregate counts only.

### Who can change the catalog

Creating or editing problems, changing status, and adding, editing or deleting research notes requires a signed-in **curator**.

- Development: if `HPL_ADMIN_HANDLES` is empty, any signed-in user can curate.
- Production: only handles listed in `HPL_ADMIN_HANDLES` (comma-separated) can curate. If the list is empty, nobody can.

Threads, comments and upvotes only require any signed-in account.

## Project structure

```
human-progress-lab/
├── app/
│   ├── __init__.py        # application factory, logging, security headers, error handlers
│   ├── config.py          # configuration from environment variables
│   ├── db.py              # SQLite/Postgres adapter, schema, migrations, seeding, flask init-db
│   ├── security.py        # current user, CSRF, safe redirects, curator checks
│   ├── problems.py        # catalog, detail pages, problem and note writes, /health
│   ├── auth.py            # /signup, /login, /logout
│   ├── threads.py         # threads, comments, upvotes
│   ├── newsletter.py      # /subscribe
│   ├── metrics.py         # first-party DAU recording and GET /api/metrics
│   ├── seed_data.py       # sample problems, notes, users, threads
│   ├── templates/
│   └── static/style.css
├── tests/                 # pytest suite
├── instance/              # local SQLite database and dev secret (git-ignored)
├── run.py                 # development server
├── wsgi.py                # gunicorn entry point; Vercel Flask preset loads this
├── api/index.py           # optional secondary WSGI export of the same app
├── requirements.txt
├── render.yaml            # Render Blueprint
├── Procfile
├── .env.example
├── CLAUDE.md              # notes for Claude Code and other coding agents
└── docs/PHASE2.md         # Phase 2 technical plan
```

## Data model

| table | key columns |
|---|---|
| `problems` | id, slug (unique), title, description, domain, status, priority, stage, progress, created_at, updated_at |
| `research_notes` | id, problem_id → problems, title, note_type, content, source_url, author, created_at, updated_at |
| `users` | id, email (unique, NOCASE), handle (unique, NOCASE), display_name, password_hash, role_type, affiliation, created_at, updated_at |
| `threads` | id, problem_id → problems, user_id → users, thread_type, title, body, source_url, score, comment_count, created_at, updated_at, deleted_at |
| `comments` | id, thread_id → threads, user_id → users, parent_id → comments, body, created_at, updated_at, deleted_at |
| `reactions` | id, user_id → users, target_type, target_id, reaction_type, created_at, UNIQUE(user_id, target_type, target_id, reaction_type) |
| `email_subscribers` | id, email (unique, NOCASE), role_type, source_page, created_at |
| `problem_media` | id, problem_id → problems, media_type, url, caption, display_order, created_at |
| `daily_active_visitors` | day, visitor_hash, user_id, created_at, PRIMARY KEY (day, visitor_hash) |
| `schema_meta` | key, value |

## Local development

Requires Python 3.10+.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Open http://127.0.0.1:5000. With no Postgres URL set, the database is created at `instance/hpl.db` on first start.

To enable the debugger locally: `FLASK_DEBUG=1 python run.py`. It is off by default and refused in production.

## Tests

```bash
python -m pytest -q
```

## Production (gunicorn)

```bash
export HPL_ENV=production
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
export DATABASE_PATH=/var/data/hpl.db
# Or, for PostgreSQL:
# export DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DBNAME
export HPL_ADMIN_HANDLES=your_handle
gunicorn --workers 2 --threads 4 --bind 0.0.0.0:${PORT:-8000} wsgi:app
```

Apply migrations explicitly (optional; they also run on startup and never drop data):

```bash
flask --app wsgi init-db
```

## Environment variables

| variable | default | purpose |
|---|---|---|
| `HPL_ENV` | development | Set to `production` for production mode. Render's `RENDER=true`, `VERCEL=1`, and `VERCEL_ENV=production` also enable it. |
| `SECRET_KEY` | persisted dev key in `instance/.secret_key` | Signs session cookies. **Required in production**; the app refuses to start without it. |
| `DATABASE_PATH` | `instance/hpl.db` | SQLite file used when no Postgres URL is set. On Render, point it at the persistent disk. |
| `DATABASE_URL` | unset | PostgreSQL URL. When set, Postgres is used instead of SQLite. `postgres://` is normalized to `postgresql://`. |
| `POSTGRES_URL` | unset | Fallback Postgres URL used when `DATABASE_URL` is empty. |
| `HPL_SEED_SAMPLE_DATA` | `1` | Seed sample problems and notes into an empty database. |
| `HPL_SEED_DEMO_USERS` | on in dev, off in production | Seed demo accounts that share the password `hpl-demo-password`. |
| `HPL_ADMIN_HANDLES` | empty | Curator handles, comma-separated. |
| `HPL_CSRF` | `1` | Set to `0` only to debug CSRF. |
| `LOG_LEVEL` | `INFO` | Logging level. |
| `LOG_FORMAT` | `text` in dev, `json` in production | Log format. |
| `HOST` / `PORT` | `127.0.0.1` / `5000` | Dev server bind address. |
| `FLASK_DEBUG` | `0` | Dev server debugger. |
| `SUBSTACK_URL` | `https://humanprogresslab.substack.com` | Substack publication URL (https only). Used by the footer when `SUBSTACK_MODE` is `link` or `embed`. |
| `SUBSTACK_MODE` | `embed` | Footer newsletter mode: `embed` (Substack iframe, default), `link` (Substack button) or `local` (email + role form). See [Newsletter: switching to Substack](#newsletter-switching-to-substack). |
| `METRICS_TOKEN` | empty | Optional gate for `GET /api/metrics`. Empty serves aggregate counts publicly. When set, require `Authorization: Bearer <token>` or `X-Metrics-Token: <token>`. |

## Deploy on Render

1. Push this repository to GitHub (see below).
2. In Render, choose **New → Blueprint** and select the repo. `render.yaml` defines the web service, health check, environment variables, and a 1 GB persistent disk mounted at `/var/data`.
3. Set `HPL_ADMIN_HANDLES` to the curator handle(s). `SECRET_KEY` is generated by Render.
4. Deploy. Render runs the build command, starts gunicorn, and checks `/health`.

Persistent disks require a paid Render instance type. On the free instance the disk is not available and SQLite data is lost on every deploy or restart. Keep a single web instance: SQLite on a disk is not shared across instances.

To use Render Postgres instead of the disk, attach a Postgres instance and set `DATABASE_URL` to its connection string. SQLite on a disk remains supported.

Without the Blueprint, create a Web Service manually:

- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn --workers 2 --threads 4 --bind 0.0.0.0:$PORT wsgi:app`
- Health check path: `/health`
- Disk: mount `/var/data`, set `DATABASE_PATH=/var/data/hpl.db`
- Env: `HPL_ENV=production`, `SECRET_KEY=<random>`, `HPL_ADMIN_HANDLES=<handles>`, `HPL_SEED_DEMO_USERS=0`

## Deploy on Vercel

Vercel runs the Flask app as a Python serverless function. The project filesystem is read-only outside `/tmp`, so production on Vercel needs PostgreSQL.

1. Create a Postgres database (Vercel Postgres, Neon, or another host) and copy its URL.
2. Import this repository in Vercel with the Flask framework preset. Vercel loads `wsgi.py` (`app = create_app()`) and preserves the original request path for `/`, `/health`, `/problems/1`, `/static/style.css`, and every other Flask route. Do not rewrite traffic to `/api/index`; that replaces `PATH_INFO` and makes every route 404.
3. Set environment variables:
   - `SECRET_KEY` — required
   - `DATABASE_URL` or `POSTGRES_URL` — required for persistent data
   - `HPL_ADMIN_HANDLES` — curator handles
   - `HPL_SEED_DEMO_USERS=0`
4. Deploy. Vercel sets `VERCEL=1`, which enables production mode. `/health` checks the active database with `SELECT 1`.

`postgres://` URLs from hosted providers are accepted. Schema creation and sample seeding take a Postgres advisory lock so concurrent cold starts stay safe.

Keep using `python run.py` and `pytest` locally with SQLite; no Postgres install is required for development.

## Push to GitHub

```bash
git remote add origin git@github.com:<owner>/<repo>.git
git push -u origin main
```

## Routes

| method | path | purpose |
|---|---|---|
| GET | `/` | problem list with search and filters |
| POST | `/problems` | create a problem (curator) |
| GET | `/problems/<id>` or `/problems/<slug>` | problem detail |
| POST | `/problems/<id>/edit`, `/problems/<id>/status` | update a problem (curator) |
| POST | `/problems/<id>/notes[...]` | add, edit, delete research notes (curator) |
| POST | `/problems/<id or slug>/threads` | create a thread (signed in) |
| GET | `/problems/<id or slug>/threads/<thread_id>` | thread detail |
| POST | `/problems/<id or slug>/threads/<thread_id>/comments` | comment or reply (signed in) |
| POST | `/problems/<id or slug>/threads/<thread_id>/upvote` | toggle upvote (signed in) |
| GET/POST | `/signup`, `/login` | accounts |
| POST | `/logout` | log out |
| POST | `/subscribe` | newsletter capture |
| GET | `/health` | health check |
| GET | `/api/metrics` | aggregate DAU and catalog counts (no PII) |

## Newsletter: switching to Substack

The footer newsletter card on every page has three modes, chosen with two environment variables. No template edits are needed.

| `SUBSTACK_MODE` | `SUBSTACK_URL` | What the footer shows |
|---|---|---|
| `local` | ignored | The current email + role form. Signups are stored in `email_subscribers` via `POST /subscribe`. |
| `link` | required, `https://` | A "Subscribe on Substack" button linking to `<SUBSTACK_URL>/subscribe` (new tab, `rel="noopener noreferrer"`). |
| `embed` (default) | `https://humanprogresslab.substack.com` by default | The official Substack iframe (`<SUBSTACK_URL>/embed`, lazy-loaded) plus a small "Subscribe on Substack" fallback link. |

Switching once the publication is live:

```bash
# Option 1: button that opens the Substack signup page
SUBSTACK_URL=https://humanprogresslab.substack.com
SUBSTACK_MODE=link

# Option 2: embedded Substack signup form
SUBSTACK_URL=https://humanprogresslab.substack.com
SUBSTACK_MODE=embed
```

The site defaults to the live embed at `https://humanprogresslab.substack.com/embed`, with a direct link to `https://humanprogresslab.substack.com/subscribe` underneath. Both settings can be overridden with environment variables. To go back to the on-site form, set `SUBSTACK_MODE=local`.

Notes:

- `SUBSTACK_URL` is the publication root. A trailing slash, or a pasted `/subscribe` or `/embed` suffix, is stripped. Custom domains (e.g. `https://newsletter.example.org`) work too.
- Only `https://` URLs are accepted. If `SUBSTACK_URL` is missing or invalid (for example `javascript:...` or `http://...`), or `SUBSTACK_MODE` is unknown, the footer safely falls back to the local form and a warning is logged.
- If Substack gives you embed code, you don't need to paste it: copy the publication URL out of the iframe `src` (without `/embed`) into `SUBSTACK_URL` and set `SUBSTACK_MODE=embed`.
- Security: the Content-Security-Policy allows frames from `https://*.substack.com` (and YouTube). A configured custom Substack domain is added to `frame-src` automatically.
- Existing rows in `email_subscribers` are kept when switching. Export them (e.g. `sqlite3 instance/hpl.db "SELECT email, role_type, created_at FROM email_subscribers;"`) and import them into Substack if you want those readers carried over. In `link`/`embed` mode, new signups go to Substack only and are no longer written to `email_subscribers`.

### Role selection with Substack

- **Local mode:** the footer form keeps the "I am a…" role dropdown (researcher, builder, funder, curious, journalist), stored in `email_subscribers.role_type`.
- **Substack link/embed modes:** Substack's signup page and embed collect only an email address, so the role dropdown is not shown there. Roles are still captured in two places:
  1. **HPL accounts:** `/signup` keeps its required role selection, so anyone who joins to contribute still tells us their role. The Substack footer modes include a small "Join the lab" link for this.
  2. **Substack welcome survey:** in the Substack dashboard, add a post-subscribe survey question such as "Which best describes you?" with the same options (Researcher, Builder / founder, Funder / investor, Curious professional, Journalist / policymaker). Answers are stored on Substack subscribers and can be used for segmentation.
- If keeping role on the newsletter itself matters more than Substack, stay in `local` mode until the survey is set up.

## Schema changes

Schema changes live in `app/db.py` (`migrate()`), are additive and idempotent, and run on startup. See `docs/PHASE2.md` for the versioned migration approach planned for Phase 2.
