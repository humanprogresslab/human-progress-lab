# Phase 2 technical plan

Grounded in the Phase 1 schema (`app/db.py`, schema version 3) and routes.
Stack stays Flask + SQLite + server-rendered Jinja.

## 1. Commitments

A commitment is a public statement by a signed-in user that they will work on a problem, optionally with a goal and a target date.

```sql
CREATE TABLE commitments (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    problem_id  INTEGER NOT NULL REFERENCES problems(id) ON DELETE CASCADE,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    kind        TEXT NOT NULL DEFAULT 'working_on_it'
                CHECK (kind IN ('working_on_it', 'researching', 'funding', 'reviewing')),
    statement   TEXT NOT NULL DEFAULT '',
    status      TEXT NOT NULL DEFAULT 'active'
                CHECK (status IN ('active', 'completed', 'withdrawn')),
    target_date TEXT,
    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
CREATE UNIQUE INDEX idx_commitments_active
    ON commitments(problem_id, user_id) WHERE status = 'active';
CREATE INDEX idx_commitments_user ON commitments(user_id, status);
CREATE INDEX idx_commitments_problem ON commitments(problem_id, status);
```

Routes (blueprint `commitments`, all POST routes CSRF-protected and login-required, same pattern as `threads.py`):

- `POST /problems/<problem_ref>/commitments` — create or reactivate.
- `POST /commitments/<id>/status` — owner marks completed or withdrawn.
- Problem detail shows commitment count and the list of people committed.
- A profile page `GET /users/<handle>` lists that user's commitments, threads and comments.

Reuse `resolve_problem_or_404`, `login_redirect`, and `utcnow`. Keep one active commitment per user per problem via the partial unique index.

## 2. Follows

Users follow problems (and later, optionally, other users). Follows drive a personal feed and, later, email digests. Newsletter rows in `email_subscribers` stay separate: they are addresses, not accounts.

```sql
CREATE TABLE follows (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    target_type TEXT NOT NULL CHECK (target_type IN ('problem', 'user')),
    target_id   INTEGER NOT NULL,
    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    UNIQUE (user_id, target_type, target_id)
);
CREATE INDEX idx_follows_target ON follows(target_type, target_id);
```

`target_id` is polymorphic, like `reactions.target_id`, so SQLite cannot enforce a foreign key to both `problems` and `users`. Validate the target in the route, and delete follows in application code if a problem is ever hard-deleted (problems are not deleted in Phase 1).

Routes:

- `POST /problems/<problem_ref>/follow` — toggle follow (signed in).
- `GET /following` — problems the current user follows, with latest threads.

Show follower counts on problem cards with a grouped count query, not one query per card.

## 3. Better filtering

Phase 1 already filters the catalog by `q` (LIKE on title and description), `status`, `domain`, and `priority`, and filters threads by `thread_type` with `top` / `new` sorting. Indexes already exist on `problems(status)`, `problems(domain)`, `problems(priority)`, `problems(stage)`, `threads(problem_id, thread_type)` and `threads(problem_id, score)`.

Add:

- **Stage filter** on `/` (`problems.stage`), using the existing stage index.
- **Tags / categories.** `domain` is a single free-text field. Add normalized tags:

```sql
CREATE TABLE tags (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL
);
CREATE TABLE problem_tags (
    problem_id INTEGER NOT NULL REFERENCES problems(id) ON DELETE CASCADE,
    tag_id     INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (problem_id, tag_id)
);
CREATE INDEX idx_problem_tags_tag ON problem_tags(tag_id);
```

  Backfill tags from distinct `problems.domain` values so existing filters keep working. Keep `domain` as the primary label.

- **Sorting** on `/`: priority (current default), recently updated, most discussed, most followed. Map the `sort` query param through a fixed dict of SQL fragments, never by interpolating the parameter.
- **Search with FTS5** once LIKE scans are too slow or relevance matters:

```sql
CREATE VIRTUAL TABLE problems_fts USING fts5(
    title, description, domain,
    content='problems', content_rowid='id'
);
```

  Keep it in sync with triggers on insert, update and delete of `problems`. Query with `problems_fts MATCH ?`, passing a sanitized query (quote tokens) so user input cannot break FTS syntax. Check `sqlite3` was built with FTS5 (`SELECT sqlite_compileoption_used('ENABLE_FTS5')` or a probe query) and fall back to the current LIKE search if not. Render's Python SQLite includes FTS5.
- Paginate the catalog (`LIMIT`/`OFFSET` or keyset on `(priority, updated_at, id)`) before the list grows large.

## 4. Safe migration from Phase 1 to Phase 2

Phase 1 migrations are implicit: `migrate()` creates missing tables and columns and writes `schema_version = 3`. For Phase 2, switch to explicit numbered migrations while keeping that function for old databases.

1. Add a `schema_migrations` table: `version INTEGER PRIMARY KEY, name TEXT, applied_at TEXT`.
2. Treat the current schema as version 3. On startup, if `schema_meta.schema_version` is 3 and `schema_migrations` is empty, record versions 1–3 as applied.
3. Put each Phase 2 change in its own function, applied in order inside a transaction:
   - 4: `commitments`
   - 5: `follows`
   - 6: `tags` and `problem_tags`, plus backfill from `domain`
   - 7: FTS5 table, triggers, and rebuild
4. Each step uses `CREATE TABLE IF NOT EXISTS` / `CREATE INDEX IF NOT EXISTS` and is recorded only after it succeeds. Re-running is a no-op.
5. Before deploying, copy the database with SQLite's backup API (`sqlite3 db ".backup backup.db"`), which is safe with WAL.
6. Run migrations on startup as today, or via `flask --app wsgi init-db`. Do not drop columns in the same release that stops using them.
7. Test migrations against a copy of the Phase 1 database (the existing tests already migrate `/workspace/hpl-phase1-backup-hpl.db`; keep that pattern with a fixture database committed under `tests/fixtures/`).

Alembic is optional later if the project moves to PostgreSQL. It is not needed for additive SQLite changes.

## 5. Suggested order

1. Numbered migration runner and fixture test.
2. Follows (small, self-contained).
3. Commitments and profile page.
4. Stage filter, sort options, tags.
5. FTS5 search and pagination.
