# Human Progress Lab · Problem Tracker

A Flask app for tracking important problems, the existing work on them, and
community discussion about progress.

**Stack:** Flask + Jinja2 + vanilla CSS. No frontend build step.

- **Production:** Neon Postgres on Vercel — https://human-progress-lab.com
- **Local development and tests:** SQLite (`instance/hpl.db`)
- **Portable:** runs with `python run.py` in Claude Code, cloud IDEs, and any
  environment with Python 3.10+. Set `DATABASE_URL` or `POSTGRES_URL` to use
  PostgreSQL.

## Features

- **Problem catalog** at `/` with search and filters (status, domain, priority).
- **Public problem suggestions** at `/suggest`: anyone can suggest a problem without an account. Suggestions stay pending until a curator reviews them at `/admin/submissions`.
- **Partner / funder inquiries** at `/partner`: institutions can send a private pilot inquiry without an account. Curators review them at `/admin/inquiries`.
- **Problem detail pages** at `/problems/<id>` and `/problems/<slug>`: description, status, stage, progress, research notes / existing work, media, and discussion threads.
- **Branded social preview cards**: every problem page, at both its numeric and slug URL, uses a 1200×630 Field Atlas PNG generated from its title, domain, bottleneck or summary, stage, and estimated progress. Pillow renders cards with the bundled Newsreader and Libre Franklin fonts. A bounded in-memory cache and content-versioned URLs keep cards current without writing files or changing the database. The homepage and other fallback pages use `/og/default.png`, rendered at request time with the live published problem count. `?v=` includes that count and the design fingerprint, so the advertised URL changes when problems are added or the card template changes. `/static/og-default.png` remains a safe fallback if rendering fails, and can still be regenerated with `python scripts/generate_og_default.py`. Problem photos remain on the detail page.
- **Accounts**: signup, login (email or handle), logout, and optional Google / X sign-in. Passwords are hashed with Werkzeug (scrypt). Sessions are signed cookies. Provider buttons appear only when `GOOGLE_CLIENT_ID`/`GOOGLE_CLIENT_SECRET` or `X_CLIENT_ID`/`X_CLIENT_SECRET` are set.
- **Typed threads** per problem: `progress_update`, `existing_work`, `working_on_it`, `blocker`, `discussion`, with type filters and Top / New sorting.
- **Comments** on threads, with one level of replies.
- **Upvotes** on threads (toggle, one per user, enforced by a unique constraint).
- **Newsletter capture** in the footer (`email_subscribers`). Nothing is emailed yet. The footer can switch to a Substack link or embed via `SUBSTACK_URL` / `SUBSTACK_MODE`.
- **CSRF protection** on every POST. **`/health`** for uptime checks.
- **First-party DAU**: successful HTML page views are counted with a daily HMAC of IP + User-Agent. Raw IP and User-Agent are never stored. **`GET /api/metrics`** returns aggregate counts only, including `signup_roles` (registered users by the role chosen at signup).
- **Privacy page** at `/privacy`: describes optional PostHog analytics, what it counts, and how to contact the lab.
- **Terms page** at `/terms`: a clearly marked placeholder. Production returns 404 until `HPL_TERMS_LIVE=1`. Until then the sign-in consent line mentions Terms without linking.
- **DB-backed rate limiting** on login, signup, subscribe, and community writes.

### Who can change the catalog

Creating or editing problems, changing status, adding, editing or deleting research notes, and adding or deleting media requires a signed-in **curator**.

- Development: if `HPL_ADMIN_HANDLES` is empty, any signed-in user can curate.
- Production: only handles listed in `HPL_ADMIN_HANDLES` (comma-separated) can curate. If the list is empty, nobody can.
- Public signup cannot claim a configured curator handle, whether the handle is posted or generated from the display name. Existing curator accounts can still sign in.

Curators use the same permissions to review public problem suggestions. Approving a suggestion creates a catalog problem through the existing problem creation flow; rejecting it or marking it as a duplicate keeps it off the catalog. Submitter names and email addresses are visible only to curators. The public form uses CSRF protection, a honeypot field, and a limit of five valid suggestions per hour per IP address.

The same curator gate applies to partner inquiries at `/admin/inquiries`. Inquiry contact details stay private and never appear on public pages or in `/api/metrics`. The public `/partner` form uses the same CSRF, honeypot, and five-per-hour IP limit as problem suggestions.

Threads, comments and upvotes only require any signed-in account.

## Project structure

```
human-progress-lab/
├── app/
│   ├── __init__.py        # application factory, logging, security headers, error handlers
│   ├── config.py          # configuration from environment variables
│   ├── db.py              # SQLite/Postgres adapter, schema, migrations, seeding, flask init-db
│   ├── security.py        # current user, CSRF, safe redirects, curator checks
│   ├── rate_limit.py      # DB-backed rate limits (SQLite and Postgres)
│   ├── problems.py        # catalog, detail pages, problem/note/media writes, /health
│   ├── media.py           # problem media helpers and JSON import
│   ├── metrics.py         # first-party DAU recording and GET /api/metrics
│   ├── auth.py            # /signup, /login, /logout
│   ├── threads.py         # threads, comments, upvotes
│   ├── newsletter.py      # /subscribe
│   ├── inquiries.py       # /partner intake and /admin/inquiries review
│   ├── seed_data.py       # sample problems, notes, users, threads
│   ├── catalog_50.py      # expanded catalog seed
│   ├── templates/
│   └── static/            # style.css, Inter font, catalog media
├── tests/                 # pytest suite
├── instance/              # local SQLite database and dev secret (git-ignored)
├── run.py                 # development server
├── wsgi.py                # Vercel Flask preset loads this
├── api/index.py           # optional secondary WSGI export of the same app
├── requirements.txt
├── .env.example
├── CLAUDE.md              # notes for Claude Code and other coding agents
└── docs/PHASE2.md         # Phase 2 technical plan
```

## Data model

| table | key columns |
|---|---|
| `problems` | id, slug (unique), title, description, domain, status, priority, stage, progress, created_at, updated_at |
| `research_notes` | id, problem_id → problems, title, note_type, content, source_url, author, created_at, updated_at |
| `problem_media` | id, problem_id → problems, media_type, url, caption, display_order, created_at |
| `users` | id, email (unique, NOCASE), handle (unique, NOCASE), display_name, password_hash, role_type, affiliation, created_at, updated_at |
| `threads` | id, problem_id → problems, user_id → users, thread_type, title, body, source_url, score, comment_count, created_at, updated_at, deleted_at |
| `comments` | id, thread_id → threads, user_id → users, parent_id → comments, body, created_at, updated_at, deleted_at |
| `reactions` | id, user_id → users, target_type, target_id, reaction_type, created_at, UNIQUE(user_id, target_type, target_id, reaction_type) |
| `email_subscribers` | id, email (unique, NOCASE), role_type, source_page, created_at |
| `daily_active_visitors` | day, visitor_hash, user_id, created_at, PRIMARY KEY (day, visitor_hash) |
| `rate_limits` | bucket_key, window_start, count, PRIMARY KEY (bucket_key, window_start) |
| `problem_submissions` | id, title, why_it_matters, domain, source_links, submitter_name, submitter_email, status, approved_problem_id, duplicate_of_id, review_note, reviewed_by, reviewed_at, created_at |
| `partner_inquiries` | id, organization, contact_name, email, inquiry_type, message, submission_key, created_at |
| `grants` | id, funder, grant_name, amount, deadline, who_can_apply, status, source_url, scope_note, catalog_ref, problem_slug, problem_title, domain, created_at |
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

Postgres integration tests run when `HPL_TEST_POSTGRES_URL` or `TEST_DATABASE_URL` is set (or when a local `postgresql://hpl:hpl@127.0.0.1:5432/hpl` instance is reachable). Otherwise those tests are skipped.

## Production (gunicorn)

```bash
export HPL_ENV=production
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
export DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DBNAME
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
| `HPL_ENV` | development | Set to `production` for production mode. `VERCEL=1` and `VERCEL_ENV=production` also enable it. |
| `SECRET_KEY` | persisted dev key in `instance/.secret_key` | Signs session cookies. **Required in production**; the app refuses to start without it. |
| `DATABASE_PATH` | `instance/hpl.db` | SQLite file used when no Postgres URL is set. |
| `DATABASE_URL` | unset | Neon / PostgreSQL URL. When set, Postgres is used instead of SQLite. `postgres://` is normalized to `postgresql://`. |
| `POSTGRES_URL` | unset | Fallback Postgres URL used when `DATABASE_URL` is empty. |
| `PREVIEW_DATABASE_URL` | unset | Optional dedicated database for Vercel preview and development. Those environments never fall back to `DATABASE_URL` or `POSTGRES_*`. The value must be `postgres://` / `postgresql://` or an absolute `sqlite:///` URL, and must not match a production URL; otherwise the app uses ephemeral SQLite at `/tmp/hpl-preview.db`. |
| `HPL_SEED_SAMPLE_DATA` | `1` | Seed sample problems and notes into an empty database. |
| `HPL_SEED_DEMO_USERS` | on in dev, off in production | Seed demo accounts that share the password `hpl-demo-password`. |
| `HPL_ADMIN_HANDLES` | empty | Curator handles, comma-separated. |
| `HPL_CSRF` | `1` | Set to `0` only to debug CSRF locally. Production always keeps CSRF on. |
| `RATELIMIT_ENABLED` | `1` | DB-backed rate limiting. Tests disable it unless a case turns it on. |
| `METRICS_TOKEN` | empty | Optional gate for `GET /api/metrics`. Empty serves aggregate counts publicly. When set, require `Authorization: Bearer <token>` or `X-Metrics-Token: <token>`. |
| `REVIEW_API_TOKEN` | empty | Bearer token for the community review API. Empty disables the API with HTTP 503. Never commit a real token. |
| `LOG_LEVEL` | `INFO` | Logging level. |
| `LOG_FORMAT` | `text` in dev, `json` in production | Log format. |
| `HOST` / `PORT` | `127.0.0.1` / `5000` | Dev server bind address. |
| `FLASK_DEBUG` | `0` | Dev server debugger. |
| `SUBSTACK_URL` | `https://humanprogresslab.substack.com` | Substack publication URL (https only). Used by the footer when `SUBSTACK_MODE` is `link` or `embed`. |
| `SUBSTACK_MODE` | `embed` | Footer newsletter mode: `embed` (Substack iframe, default), `link` (Substack button) or `local` (email + role form). See [Newsletter: switching to Substack](#newsletter-switching-to-substack). |
| `POSTHOG_KEY` | unset | PostHog project token. When unset or empty, analytics stays off: no script tags, no PostHog network calls, and the Content-Security-Policy is unchanged. |
| `POSTHOG_HOST` | `https://us.i.posthog.com` | PostHog ingest origin. Used only when `POSTHOG_KEY` is set. EU cloud is `https://eu.i.posthog.com`. |
| `SITE_URL` | `https://human-progress-lab.com` | Public origin for canonical, Open Graph, Twitter, sitemap, robots, share, and citation URLs. Empty uses the request host. `PUBLIC_BASE_URL` is accepted as an alias. |

## Community review API

New notes, open-question answers, comments, and replies stay hidden until a curator approves them. Curators use `/admin/notes`. A review agent can use the JSON API with `Authorization: Bearer $REVIEW_API_TOKEN`. If `REVIEW_API_TOKEN` is unset, every review API route returns 503.

- `GET /api/review/pending` returns `{ "count": N, "items": [...] }`. Each item has `id`, `type`, `problem_slug`, `problem_title`, `author_display_name`, `title`, `body`, `source_url`, and `created_at`.
- `POST /api/review/<id>/approve` takes JSON `{ "reviewer": "agent-name" }`.
- `POST /api/review/<id>/reject` takes JSON `{ "reason": "optional one line", "reviewer": "agent-name" }`.

These API posts do not use a browser CSRF token. Other routes still require CSRF. Approve and reject actions from the admin page or the API write an audit row.

## Deploy on Vercel

Vercel runs the Flask app as a Python serverless function. The project filesystem is read-only outside `/tmp`, so production on Vercel needs PostgreSQL. The live site is https://human-progress-lab.com. Requests whose Host is exactly `human-progress-lab.vercel.app` receive a 308 to that origin, keeping the path and query string. Preview hosts, localhost, `/health`, and `/internal/cron/*` are not redirected.

1. Create a Neon Postgres database and copy its URL.
2. Import this repository in Vercel with the Flask framework preset. Vercel loads `wsgi.py` (`app = create_app()`) and preserves the original request path for `/`, `/health`, `/problems/1`, `/static/style.css`, and every other Flask route. Do not rewrite traffic to `/api/index`; that replaces `PATH_INFO` and makes every route 404.
3. Set environment variables:
   - `SECRET_KEY` — required
   - `DATABASE_URL` or `POSTGRES_URL` — Neon Postgres URL, required for persistent data
   - `HPL_ADMIN_HANDLES` — curator handles
   - `HPL_SEED_DEMO_USERS=0`
   - `METRICS_TOKEN` — optional, gates `/api/metrics`
   - `REVIEW_API_TOKEN` — optional, enables the community review API
   - `POSTHOG_KEY` — optional; leave unset until the PostHog project exists
   - `POSTHOG_HOST` — optional, defaults to `https://us.i.posthog.com`
   - `SITE_URL` — optional, defaults to `https://human-progress-lab.com`
4. Deploy. Vercel sets `VERCEL=1`, which enables production mode. `/health` checks the active database with `SELECT 1`. Preview and development deployments (`VERCEL_ENV` of `preview` or `development`) ignore `DATABASE_URL` / `POSTGRES_*` and boot on ephemeral SQLite so they cannot migrate or write the production Neon database.

`postgres://` URLs from hosted providers are accepted. Schema creation and sample seeding take a Postgres advisory lock so concurrent cold starts stay safe.

Keep using `python run.py` and `pytest` locally with SQLite; no Postgres install is required for development.

## Routes

| method | path | purpose |
|---|---|---|
| GET | `/` | problem list with search and filters |
| POST | `/problems` | create a problem (curator) |
| GET | `/problems/<id>` or `/problems/<slug>` | problem detail |
| GET | `/og/default.png` | homepage social preview card with the live problem count |
| GET | `/og/problems/<id or slug>.png` | branded social preview card |
| POST | `/problems/<id>/edit`, `/problems/<id>/status` | update a problem (curator) |
| POST | `/problems/<id>/notes[...]` | add, edit, delete research notes (curator) |
| POST | `/problems/<id>/media` | add an image or video (curator) |
| POST | `/problems/<id>/media/<media_id>/delete` | delete media (curator) |
| POST | `/problems/<id or slug>/threads` | create a thread (signed in) |
| GET | `/problems/<id or slug>/threads/<thread_id>` | thread detail |
| POST | `/problems/<id or slug>/threads/<thread_id>/comments` | comment or reply (signed in) |
| POST | `/problems/<id or slug>/threads/<thread_id>/upvote` | toggle upvote (signed in) |
| GET/POST | `/signup`, `/login` | accounts |
| POST | `/logout` | log out |
| POST | `/subscribe` | newsletter capture |
| GET | `/about` | about page |
| GET | `/privacy` | privacy page |
| GET | `/health` | health check |
| GET/POST | `/partner` | public partner / funder inquiry form |
| GET | `/admin/inquiries` | curator review of partner inquiries |
| GET | `/api/metrics` | aggregate DAU, catalog counts, and signup role counts (no PII) |

## Product analytics (PostHog)

PostHog is optional and off by default. Leave `POSTHOG_KEY` unset to keep the current Content-Security-Policy and to load no analytics scripts.

When `POSTHOG_KEY` is set:

- The app serves a pinned `posthog-js` build from `app/static/vendor/` and initializes it from `app/static/analytics.js`. The init file reads the token and host from `data-` attributes.
- Pageviews and pageleave are captured. Autocapture is off. Session recording is off; if it is turned on later, `maskAllInputs` stays true.
- Person profiles are `identified_only`. After login the browser identifies a hashed internal user id, never an email or display name.
- Do Not Track is respected.
- Custom events use template data attributes. A `data-event` on `<body>`, or `data-event-load` on any element, fires once on page load. A `data-event` on a link or button fires on click. The correction confirmation page uses a body-level `data-event="suggest_correction_submitted"` hook.

The CSP adds `connect-src` for `'self'`, `POSTHOG_HOST`, and the matching PostHog assets host. `script-src` stays `'self'` because the SDK is self-hosted. `unsafe-inline` and `unsafe-eval` are not added.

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

Schema changes live in `app/db.py` (`migrate()`), are additive and idempotent, and run on startup. The current schema version is 8. See `docs/PHASE2.md` for the versioned migration approach planned for Phase 2.
