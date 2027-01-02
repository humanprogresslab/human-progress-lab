"""Database access, schema initialization, and safe migrations.

SQLite is the zero-config default. When ``DATABASE_URL`` or ``POSTGRES_URL`` is
set, the same helpers talk to PostgreSQL through a small adapter (no ORM):

* ``?`` placeholders are rewritten to ``%s`` without touching string literals.
* ``INSERT`` statements expose ``lastrowid`` on both engines (``RETURNING id``
  on Postgres).
* ``INSERT OR IGNORE`` becomes ``ON CONFLICT DO NOTHING`` on Postgres.
* Rows support key access (``row["col"]``) and positional access (``row[0]``).

The migration strategy is additive and idempotent:

* Tables are created with ``CREATE TABLE IF NOT EXISTS``.
* Missing columns on an existing ``problems`` table are added with
  ``ALTER TABLE ... ADD COLUMN`` (existing rows are kept).
* Legacy column names (e.g. ``category``) are copied into the new columns
  only where the new column is still empty.
* Legacy status/priority values are normalized to the canonical vocabulary.
* Indexes are created with ``CREATE INDEX IF NOT EXISTS``.
* Sample data is seeded only once (tracked in ``schema_meta``) and never
  overwrites user data.
* Postgres schema creation and seeding take a transaction-scoped advisory
  lock so concurrent serverless cold starts cannot double-insert.
"""
from __future__ import annotations

import re
import sqlite3
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import click
from flask.cli import with_appcontext
from flask import current_app, g

from .config import (
    guard_preview_database_target,
    is_postgres_url,
    normalize_database_url,
    preview_database_url_from_env,
    redact_database_url,
    uses_isolated_vercel_database,
)

SCHEMA_VERSION = 15
PG_INIT_LOCK_KEY = 872314001

STAGES = ["Exploring", "Researching", "Prototyping", "Piloting", "Scaling", "Solved"]
STAGE_FOR_STATUS = {
    "Open": "Exploring", "Researching": "Researching", "In Progress": "Prototyping",
    "Blocked": "Researching", "Solved": "Solved", "Archived": "Exploring",
}
PROGRESS_FOR_STATUS = {
    "Open": 5, "Researching": 20, "In Progress": 45, "Blocked": 30, "Solved": 100, "Archived": 0,
}
ROLE_TYPES = ["researcher", "builder", "funder", "curious", "journalist"]
THREAD_TYPES = ["progress_update", "existing_work", "working_on_it", "blocker", "discussion"]
THREAD_TYPE_LABELS = {
    "progress_update": "Progress update",
    "existing_work": "Existing work",
    "working_on_it": "Working on it",
    "blocker": "Blocker",
    "discussion": "Discussion",
}

STATUSES = ["Open", "Researching", "In Progress", "Blocked", "Solved", "Archived"]
PRIORITIES = ["Low", "Medium", "High", "Critical"]
NOTE_TYPES = ["Research Note", "Existing Work", "Paper", "Organization", "Bottleneck"]

STATUS_ALIASES = {
    "open": "Open", "new": "Open", "todo": "Open", "to do": "Open", "not started": "Open",
    "researching": "Researching", "research": "Researching",
    "in progress": "In Progress", "in_progress": "In Progress", "in-progress": "In Progress",
    "active": "In Progress", "doing": "In Progress", "ongoing": "In Progress",
    "blocked": "Blocked", "stuck": "Blocked",
    "solved": "Solved", "resolved": "Solved", "done": "Solved", "closed": "Solved",
    "complete": "Solved", "completed": "Solved",
    "archived": "Archived", "archive": "Archived",
}
PRIORITY_ALIASES = {
    "low": "Low", "minor": "Low", "1": "Low",
    "medium": "Medium", "med": "Medium", "normal": "Medium", "moderate": "Medium", "2": "Medium",
    "high": "High", "important": "High", "major": "High", "3": "High",
    "critical": "Critical", "urgent": "Critical", "severe": "Critical", "4": "Critical",
}

# Columns the current application expects on ``problems`` and the definition
# used when adding them to a legacy table.
PROBLEM_COLUMNS = {
    "slug": "TEXT",
    "description": "TEXT NOT NULL DEFAULT ''",
    "domain": "TEXT NOT NULL DEFAULT 'General'",
    "status": "TEXT NOT NULL DEFAULT 'Open'",
    "priority": "TEXT NOT NULL DEFAULT 'Medium'",
    "created_at": "TEXT",
    "updated_at": "TEXT",
    # Phase 1
    "stage": "TEXT",
    "progress": "INTEGER",
}

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS problems (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    slug        TEXT UNIQUE,
    title       TEXT NOT NULL CHECK (length(trim(title)) > 0),
    description TEXT NOT NULL DEFAULT '',
    domain      TEXT NOT NULL DEFAULT 'General',
    status      TEXT NOT NULL DEFAULT 'Open',
    priority    TEXT NOT NULL DEFAULT 'Medium',
    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS research_notes (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    problem_id  INTEGER NOT NULL REFERENCES problems(id) ON DELETE CASCADE,
    title       TEXT NOT NULL CHECK (length(trim(title)) > 0),
    note_type   TEXT NOT NULL DEFAULT 'Research Note',
    content     TEXT NOT NULL DEFAULT '',
    source_url  TEXT,
    author      TEXT,
    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    email         TEXT NOT NULL UNIQUE COLLATE NOCASE,
    handle        TEXT NOT NULL UNIQUE COLLATE NOCASE,
    display_name  TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    role_type     TEXT NOT NULL DEFAULT 'curious'
                  CHECK (role_type IN ('researcher', 'builder', 'funder', 'curious', 'journalist')),
    affiliation   TEXT,
    created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS threads (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    problem_id    INTEGER NOT NULL REFERENCES problems(id) ON DELETE CASCADE,
    user_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    thread_type   TEXT NOT NULL DEFAULT 'discussion'
                  CHECK (thread_type IN ('progress_update', 'existing_work', 'working_on_it', 'blocker', 'discussion')),
    title         TEXT NOT NULL CHECK (length(trim(title)) > 0),
    body          TEXT NOT NULL DEFAULT '',
    source_url    TEXT,
    score         INTEGER NOT NULL DEFAULT 0,
    comment_count INTEGER NOT NULL DEFAULT 0,
    created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    deleted_at    TEXT,
    review_status TEXT NOT NULL DEFAULT 'published'
                  CHECK (review_status IN ('pending', 'published', 'rejected')),
    review_reason TEXT NOT NULL DEFAULT '',
    reviewed_by_actor TEXT,
    reviewed_at   TEXT,
    open_call_id  INTEGER REFERENCES open_calls(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS comments (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    thread_id  INTEGER NOT NULL REFERENCES threads(id) ON DELETE CASCADE,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    parent_id  INTEGER REFERENCES comments(id) ON DELETE CASCADE,
    body       TEXT NOT NULL CHECK (length(trim(body)) > 0),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    deleted_at TEXT,
    review_status TEXT NOT NULL DEFAULT 'published'
                  CHECK (review_status IN ('pending', 'published', 'rejected')),
    review_reason TEXT NOT NULL DEFAULT '',
    reviewed_by_actor TEXT,
    reviewed_at   TEXT
);

-- Generic reactions table so Phase 2 can add reactions on comments or other targets.
CREATE TABLE IF NOT EXISTS reactions (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    target_type   TEXT NOT NULL CHECK (target_type IN ('thread', 'comment')),
    target_id     INTEGER NOT NULL,
    reaction_type TEXT NOT NULL DEFAULT 'upvote',
    created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    UNIQUE (user_id, target_type, target_id, reaction_type)
);

CREATE TABLE IF NOT EXISTS email_subscribers (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    email       TEXT NOT NULL UNIQUE COLLATE NOCASE,
    role_type   TEXT,
    source_page TEXT,
    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS problem_media (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    problem_id    INTEGER NOT NULL REFERENCES problems(id) ON DELETE CASCADE,
    media_type    TEXT NOT NULL CHECK (media_type IN ('image', 'video')),
    url           TEXT NOT NULL,
    caption       TEXT DEFAULT '',
    display_order INTEGER NOT NULL DEFAULT 0,
    created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS daily_active_visitors (
    day          TEXT NOT NULL,
    visitor_hash TEXT NOT NULL,
    user_id      INTEGER,
    created_at   TEXT NOT NULL,
    PRIMARY KEY (day, visitor_hash)
);

CREATE TABLE IF NOT EXISTS rate_limits (
    bucket_key   TEXT NOT NULL,
    window_start INTEGER NOT NULL,
    count        INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (bucket_key, window_start)
);


CREATE TABLE IF NOT EXISTS open_calls (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    problem_id         INTEGER NOT NULL REFERENCES problems(id) ON DELETE CASCADE,
    title              TEXT NOT NULL CHECK (length(trim(title)) > 0),
    brief_hint         TEXT NOT NULL DEFAULT '',
    status             TEXT NOT NULL DEFAULT 'open'
                       CHECK (status IN ('open', 'claimed', 'answered')),
    claimed_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    linked_thread_id   INTEGER REFERENCES threads(id) ON DELETE SET NULL,
    created_at         TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS problem_submissions (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    title             TEXT NOT NULL CHECK (length(trim(title)) > 0),
    why_it_matters    TEXT NOT NULL CHECK (length(trim(why_it_matters)) > 0),
    domain            TEXT NOT NULL,
    source_links      TEXT NOT NULL DEFAULT '[]',
    submitter_name    TEXT,
    submitter_email   TEXT,
    submission_key    TEXT UNIQUE,
    status            TEXT NOT NULL DEFAULT 'pending'
                      CHECK (status IN ('pending', 'approved', 'rejected', 'duplicate')),
    approved_problem_id INTEGER REFERENCES problems(id) ON DELETE SET NULL,
    duplicate_of_id   INTEGER REFERENCES problems(id) ON DELETE SET NULL,
    review_note       TEXT NOT NULL DEFAULT '',
    reviewed_by       INTEGER REFERENCES users(id) ON DELETE SET NULL,
    reviewed_at       TEXT,
    created_at        TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS partner_inquiries (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    organization    TEXT NOT NULL CHECK (length(trim(organization)) > 0),
    contact_name    TEXT NOT NULL CHECK (length(trim(contact_name)) > 0),
    email           TEXT NOT NULL CHECK (length(trim(email)) > 0),
    inquiry_type    TEXT NOT NULL
                    CHECK (inquiry_type IN ('partner', 'funder', 'sponsor', 'other')),
    message         TEXT NOT NULL CHECK (length(trim(message)) > 0),
    submission_key  TEXT UNIQUE,
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS problem_endorsements (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    problem_id    INTEGER NOT NULL REFERENCES problems(id) ON DELETE CASCADE,
    visitor_hash  TEXT NOT NULL,
    created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    UNIQUE (problem_id, visitor_hash)
);

CREATE TABLE IF NOT EXISTS grants (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    funder        TEXT NOT NULL,
    grant_name    TEXT NOT NULL,
    amount        TEXT,
    deadline      TEXT,
    who_can_apply TEXT,
    status        TEXT,
    source_url    TEXT,
    scope_note    TEXT,
    catalog_ref   TEXT,
    problem_slug  TEXT,
    problem_title TEXT,
    domain        TEXT,
    created_at    TEXT NOT NULL,
    UNIQUE (grant_name, problem_slug)
);

CREATE TABLE IF NOT EXISTS note_correction_submissions (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    problem_id          INTEGER REFERENCES problems(id) ON DELETE SET NULL,
    note_id             INTEGER REFERENCES research_notes(id) ON DELETE SET NULL,
    problem_slug        TEXT,
    problem_title       TEXT NOT NULL,
    note_title          TEXT NOT NULL,
    note_type           TEXT,
    what_should_change  TEXT NOT NULL CHECK (length(trim(what_should_change)) > 0),
    source_url          TEXT,
    submitter_email     TEXT,
    submission_key      TEXT UNIQUE,
    status              TEXT NOT NULL DEFAULT 'pending'
                        CHECK (status IN ('pending', 'reviewed', 'rejected')),
    review_note         TEXT NOT NULL DEFAULT '',
    reviewed_by         INTEGER REFERENCES users(id) ON DELETE SET NULL,
    reviewed_at         TEXT,
    created_at          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE TABLE IF NOT EXISTS opportunity_sources (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    organization        TEXT NOT NULL,
    adapter             TEXT NOT NULL CHECK (adapter IN ('greenhouse', 'lever', 'ashby', 'manual')),
    token               TEXT NOT NULL,
    board_url           TEXT NOT NULL,
    opportunity_type    TEXT NOT NULL DEFAULT 'role'
                        CHECK (opportunity_type IN ('role', 'funding', 'dataset', 'event')),
    enabled             INTEGER NOT NULL DEFAULT 1,
    last_success_at     TEXT,
    last_attempt_at     TEXT,
    last_error          TEXT,
    refresh_lease_until TEXT,
    links_ok            INTEGER NOT NULL DEFAULT 1,
    UNIQUE (adapter, token)
);

CREATE TABLE IF NOT EXISTS problem_opportunity_sources (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    problem_id       INTEGER NOT NULL REFERENCES problems(id) ON DELETE CASCADE,
    source_id        INTEGER NOT NULL REFERENCES opportunity_sources(id) ON DELETE CASCADE,
    opportunity_type TEXT NOT NULL DEFAULT 'role'
                     CHECK (opportunity_type IN ('role', 'funding', 'dataset', 'event')),
    filters_json     TEXT NOT NULL DEFAULT '{}',
    evidence_note    TEXT NOT NULL DEFAULT '',
    enabled          INTEGER NOT NULL DEFAULT 1,
    UNIQUE (problem_id, source_id, opportunity_type)
);

CREATE TABLE IF NOT EXISTS opportunities (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id        INTEGER NOT NULL REFERENCES opportunity_sources(id) ON DELETE CASCADE,
    external_id      TEXT NOT NULL,
    opportunity_type TEXT NOT NULL DEFAULT 'role'
                     CHECK (opportunity_type IN ('role', 'funding', 'dataset', 'event')),
    title            TEXT NOT NULL,
    organization     TEXT NOT NULL,
    location         TEXT NOT NULL DEFAULT '',
    url              TEXT NOT NULL,
    department       TEXT NOT NULL DEFAULT '',
    published_at     TEXT,
    deadline         TEXT,
    first_seen_at    TEXT NOT NULL,
    last_seen_at     TEXT NOT NULL,
    status           TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'closed')),
    extra_json       TEXT NOT NULL DEFAULT '{}',
    UNIQUE (source_id, external_id)
);

CREATE TABLE IF NOT EXISTS opportunity_subscriptions (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    email            TEXT NOT NULL,
    problem_id       INTEGER NOT NULL REFERENCES problems(id) ON DELETE CASCADE,
    opportunity_type TEXT NOT NULL DEFAULT 'role'
                     CHECK (opportunity_type IN ('role', 'funding', 'dataset', 'event')),
    consent_version  TEXT NOT NULL DEFAULT 'open-roles-v1',
    created_at       TEXT NOT NULL,
    UNIQUE (email, problem_id, opportunity_type)
);

CREATE TABLE IF NOT EXISTS opportunity_metrics (
    day              TEXT NOT NULL,
    problem_id       INTEGER NOT NULL,
    opportunity_type TEXT NOT NULL DEFAULT 'role',
    event            TEXT NOT NULL,
    count            INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (day, problem_id, opportunity_type, event)
);

CREATE TABLE IF NOT EXISTS findings (
    date         TEXT PRIMARY KEY,
    headline     TEXT NOT NULL,
    context      TEXT NOT NULL,
    caveat       TEXT NOT NULL DEFAULT '',
    source_name  TEXT NOT NULL,
    source_url   TEXT NOT NULL,
    problem_slug TEXT NOT NULL,
    loaded_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS finding_subscriptions (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    email            TEXT NOT NULL,
    source           TEXT NOT NULL DEFAULT 'finding_of_the_day',
    consent_version  TEXT NOT NULL DEFAULT 'finding-of-the-day-v1',
    created_at       TEXT NOT NULL,
    UNIQUE (email, source)
);

CREATE TABLE IF NOT EXISTS finding_metrics (
    day    TEXT NOT NULL,
    event  TEXT NOT NULL,
    count  INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (day, event)
);

CREATE TABLE IF NOT EXISTS schema_meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS community_reviews (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    item_type   TEXT NOT NULL CHECK (item_type IN ('thread', 'comment')),
    item_id     INTEGER NOT NULL,
    status      TEXT NOT NULL DEFAULT 'pending'
                CHECK (status IN ('pending', 'approved', 'rejected')),
    reason      TEXT NOT NULL DEFAULT '',
    reviewed_by_actor TEXT,
    reviewed_at TEXT,
    created_at  TEXT NOT NULL,
    UNIQUE (item_type, item_id)
);

CREATE TABLE IF NOT EXISTS review_audit (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    review_id  INTEGER NOT NULL,
    item_type  TEXT NOT NULL,
    item_id    INTEGER NOT NULL,
    action     TEXT NOT NULL CHECK (action IN ('approve', 'reject')),
    actor      TEXT NOT NULL,
    reason     TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS thread_drafts (
    token        TEXT PRIMARY KEY,
    problem_id   INTEGER NOT NULL,
    thread_type  TEXT,
    title        TEXT,
    body         TEXT,
    source_url   TEXT,
    open_call_id TEXT,
    ai_task      TEXT,
    country      TEXT,
    created_at   TEXT NOT NULL
);
"""

INDEX_SQL = """
CREATE UNIQUE INDEX IF NOT EXISTS idx_problems_slug ON problems(slug);
CREATE INDEX IF NOT EXISTS idx_problems_status ON problems(status);
CREATE INDEX IF NOT EXISTS idx_problems_domain ON problems(domain);
CREATE INDEX IF NOT EXISTS idx_problems_priority ON problems(priority);
CREATE INDEX IF NOT EXISTS idx_notes_problem ON research_notes(problem_id);
CREATE INDEX IF NOT EXISTS idx_notes_type ON research_notes(note_type);
CREATE INDEX IF NOT EXISTS idx_problems_stage ON problems(stage);
CREATE INDEX IF NOT EXISTS idx_threads_problem ON threads(problem_id, thread_type);
CREATE INDEX IF NOT EXISTS idx_threads_score ON threads(problem_id, score);
CREATE INDEX IF NOT EXISTS idx_threads_user ON threads(user_id);
CREATE INDEX IF NOT EXISTS idx_comments_thread ON comments(thread_id);
CREATE INDEX IF NOT EXISTS idx_reactions_target ON reactions(target_type, target_id);
CREATE INDEX IF NOT EXISTS idx_problem_media_order ON problem_media(problem_id, display_order, id);
CREATE INDEX IF NOT EXISTS idx_daily_active_visitors_day ON daily_active_visitors(day);
CREATE INDEX IF NOT EXISTS idx_rate_limits_window ON rate_limits(window_start);
CREATE INDEX IF NOT EXISTS idx_open_calls_problem_status ON open_calls(problem_id, status);
CREATE INDEX IF NOT EXISTS idx_open_calls_status_created ON open_calls(status, created_at);
CREATE INDEX IF NOT EXISTS idx_problem_submissions_status_created ON problem_submissions(status, created_at);
CREATE INDEX IF NOT EXISTS idx_partner_inquiries_created ON partner_inquiries(created_at);
CREATE INDEX IF NOT EXISTS idx_problem_endorsements_problem ON problem_endorsements(problem_id);
CREATE INDEX IF NOT EXISTS idx_grants_problem_slug ON grants(problem_slug);
CREATE INDEX IF NOT EXISTS idx_note_corrections_status_created ON note_correction_submissions(status, created_at);
CREATE INDEX IF NOT EXISTS idx_opportunity_sources_enabled ON opportunity_sources(enabled, adapter);
CREATE INDEX IF NOT EXISTS idx_problem_opportunity_sources_problem ON problem_opportunity_sources(problem_id, enabled);
CREATE INDEX IF NOT EXISTS idx_opportunities_source_status ON opportunities(source_id, status);
CREATE INDEX IF NOT EXISTS idx_opportunity_subscriptions_problem ON opportunity_subscriptions(problem_id);
CREATE INDEX IF NOT EXISTS idx_opportunity_metrics_day ON opportunity_metrics(day, event);
CREATE INDEX IF NOT EXISTS idx_findings_date ON findings(date);
CREATE INDEX IF NOT EXISTS idx_finding_metrics_day ON finding_metrics(day, event);
CREATE INDEX IF NOT EXISTS idx_threads_review_status ON threads(review_status);
CREATE INDEX IF NOT EXISTS idx_comments_review_status ON comments(review_status);
CREATE INDEX IF NOT EXISTS idx_community_reviews_status ON community_reviews(status, created_at);
CREATE INDEX IF NOT EXISTS idx_review_audit_review ON review_audit(review_id, created_at);
"""

PG_TIMESTAMP_DEFAULT = """to_char((CURRENT_TIMESTAMP AT TIME ZONE 'utc'), 'YYYY-MM-DD"T"HH24:MI:SS"Z"')"""

PG_SCHEMA_STATEMENTS = [
    f"""
    CREATE TABLE IF NOT EXISTS problems (
        id          SERIAL PRIMARY KEY,
        slug        TEXT UNIQUE,
        title       TEXT NOT NULL CHECK (length(trim(title)) > 0),
        description TEXT NOT NULL DEFAULT '',
        domain      TEXT NOT NULL DEFAULT 'General',
        status      TEXT NOT NULL DEFAULT 'Open',
        priority    TEXT NOT NULL DEFAULT 'Medium',
        stage       TEXT,
        progress    INTEGER,
        created_at  TEXT NOT NULL DEFAULT ({PG_TIMESTAMP_DEFAULT}),
        updated_at  TEXT NOT NULL DEFAULT ({PG_TIMESTAMP_DEFAULT})
    )
    """,
    f"""
    CREATE TABLE IF NOT EXISTS research_notes (
        id          SERIAL PRIMARY KEY,
        problem_id  INTEGER NOT NULL REFERENCES problems(id) ON DELETE CASCADE,
        title       TEXT NOT NULL CHECK (length(trim(title)) > 0),
        note_type   TEXT NOT NULL DEFAULT 'Research Note',
        content     TEXT NOT NULL DEFAULT '',
        source_url  TEXT,
        author      TEXT,
        created_at  TEXT NOT NULL DEFAULT ({PG_TIMESTAMP_DEFAULT}),
        updated_at  TEXT NOT NULL DEFAULT ({PG_TIMESTAMP_DEFAULT})
    )
    """,
    f"""
    CREATE TABLE IF NOT EXISTS users (
        id            SERIAL PRIMARY KEY,
        email         TEXT NOT NULL,
        handle        TEXT NOT NULL,
        display_name  TEXT NOT NULL,
        password_hash TEXT NOT NULL,
        role_type     TEXT NOT NULL DEFAULT 'curious'
                      CHECK (role_type IN ('researcher', 'builder', 'funder', 'curious', 'journalist')),
        affiliation   TEXT,
        created_at    TEXT NOT NULL DEFAULT ({PG_TIMESTAMP_DEFAULT}),
        updated_at    TEXT NOT NULL DEFAULT ({PG_TIMESTAMP_DEFAULT})
    )
    """,
    f"""
    CREATE TABLE IF NOT EXISTS threads (
        id            SERIAL PRIMARY KEY,
        problem_id    INTEGER NOT NULL REFERENCES problems(id) ON DELETE CASCADE,
        user_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        thread_type   TEXT NOT NULL DEFAULT 'discussion'
                      CHECK (thread_type IN ('progress_update', 'existing_work', 'working_on_it', 'blocker', 'discussion')),
        title         TEXT NOT NULL CHECK (length(trim(title)) > 0),
        body          TEXT NOT NULL DEFAULT '',
        source_url    TEXT,
        score         INTEGER NOT NULL DEFAULT 0,
        comment_count INTEGER NOT NULL DEFAULT 0,
        created_at    TEXT NOT NULL DEFAULT ({PG_TIMESTAMP_DEFAULT}),
        updated_at    TEXT NOT NULL DEFAULT ({PG_TIMESTAMP_DEFAULT}),
        deleted_at    TEXT,
        review_status TEXT NOT NULL DEFAULT 'published'
                      CHECK (review_status IN ('pending', 'published', 'rejected')),
        review_reason TEXT NOT NULL DEFAULT '',
        reviewed_by_actor TEXT,
        reviewed_at   TEXT,
        open_call_id  INTEGER
    )
    """,
    f"""
    CREATE TABLE IF NOT EXISTS comments (
        id         SERIAL PRIMARY KEY,
        thread_id  INTEGER NOT NULL REFERENCES threads(id) ON DELETE CASCADE,
        user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        parent_id  INTEGER REFERENCES comments(id) ON DELETE CASCADE,
        body       TEXT NOT NULL CHECK (length(trim(body)) > 0),
        created_at TEXT NOT NULL DEFAULT ({PG_TIMESTAMP_DEFAULT}),
        updated_at TEXT NOT NULL DEFAULT ({PG_TIMESTAMP_DEFAULT}),
        deleted_at TEXT,
        review_status TEXT NOT NULL DEFAULT 'published'
                      CHECK (review_status IN ('pending', 'published', 'rejected')),
        review_reason TEXT NOT NULL DEFAULT '',
        reviewed_by_actor TEXT,
        reviewed_at   TEXT
    )
    """,
    f"""
    CREATE TABLE IF NOT EXISTS reactions (
        id            SERIAL PRIMARY KEY,
        user_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        target_type   TEXT NOT NULL CHECK (target_type IN ('thread', 'comment')),
        target_id     INTEGER NOT NULL,
        reaction_type TEXT NOT NULL DEFAULT 'upvote',
        created_at    TEXT NOT NULL DEFAULT ({PG_TIMESTAMP_DEFAULT}),
        UNIQUE (user_id, target_type, target_id, reaction_type)
    )
    """,
    f"""
    CREATE TABLE IF NOT EXISTS email_subscribers (
        id          SERIAL PRIMARY KEY,
        email       TEXT NOT NULL,
        role_type   TEXT,
        source_page TEXT,
        created_at  TEXT NOT NULL DEFAULT ({PG_TIMESTAMP_DEFAULT})
    )
    """,
    f"""
    CREATE TABLE IF NOT EXISTS problem_media (
        id            SERIAL PRIMARY KEY,
        problem_id    INTEGER NOT NULL REFERENCES problems(id) ON DELETE CASCADE,
        media_type    TEXT NOT NULL CHECK (media_type IN ('image', 'video')),
        url           TEXT NOT NULL,
        caption       TEXT DEFAULT '',
        display_order INTEGER NOT NULL DEFAULT 0,
        created_at    TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS daily_active_visitors (
        day          TEXT NOT NULL,
        visitor_hash TEXT NOT NULL,
        user_id      INTEGER,
        created_at   TEXT NOT NULL,
        PRIMARY KEY (day, visitor_hash)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS rate_limits (
        bucket_key   TEXT NOT NULL,
        window_start INTEGER NOT NULL,
        count        INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (bucket_key, window_start)
    )
    """,
    f"""
    CREATE TABLE IF NOT EXISTS open_calls (
        id                 SERIAL PRIMARY KEY,
        problem_id         INTEGER NOT NULL REFERENCES problems(id) ON DELETE CASCADE,
        title              TEXT NOT NULL CHECK (length(trim(title)) > 0),
        brief_hint         TEXT NOT NULL DEFAULT '',
        status             TEXT NOT NULL DEFAULT 'open'
                           CHECK (status IN ('open', 'claimed', 'answered')),
        claimed_by_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
        linked_thread_id   INTEGER REFERENCES threads(id) ON DELETE SET NULL,
        created_at         TEXT NOT NULL DEFAULT ({PG_TIMESTAMP_DEFAULT})
    )
    """,
    f"""
    CREATE TABLE IF NOT EXISTS problem_submissions (
        id                SERIAL PRIMARY KEY,
        title             TEXT NOT NULL CHECK (length(trim(title)) > 0),
        why_it_matters    TEXT NOT NULL CHECK (length(trim(why_it_matters)) > 0),
        domain            TEXT NOT NULL,
        source_links      TEXT NOT NULL DEFAULT '[]',
        submitter_name    TEXT,
        submitter_email   TEXT,
        submission_key    TEXT UNIQUE,
        status            TEXT NOT NULL DEFAULT 'pending'
                          CHECK (status IN ('pending', 'approved', 'rejected', 'duplicate')),
        approved_problem_id INTEGER REFERENCES problems(id) ON DELETE SET NULL,
        duplicate_of_id   INTEGER REFERENCES problems(id) ON DELETE SET NULL,
        review_note       TEXT NOT NULL DEFAULT '',
        reviewed_by       INTEGER REFERENCES users(id) ON DELETE SET NULL,
        reviewed_at       TEXT,
        created_at        TEXT NOT NULL DEFAULT ({PG_TIMESTAMP_DEFAULT})
    )
    """,
    f"""
    CREATE TABLE IF NOT EXISTS partner_inquiries (
        id              SERIAL PRIMARY KEY,
        organization    TEXT NOT NULL CHECK (length(trim(organization)) > 0),
        contact_name    TEXT NOT NULL CHECK (length(trim(contact_name)) > 0),
        email           TEXT NOT NULL CHECK (length(trim(email)) > 0),
        inquiry_type    TEXT NOT NULL
                        CHECK (inquiry_type IN ('partner', 'funder', 'sponsor', 'other')),
        message         TEXT NOT NULL CHECK (length(trim(message)) > 0),
        submission_key  TEXT UNIQUE,
        created_at      TEXT NOT NULL DEFAULT ({PG_TIMESTAMP_DEFAULT})
    )
    """,
    f"""
    CREATE TABLE IF NOT EXISTS problem_endorsements (
        id            SERIAL PRIMARY KEY,
        problem_id    INTEGER NOT NULL REFERENCES problems(id) ON DELETE CASCADE,
        visitor_hash  TEXT NOT NULL,
        created_at    TEXT NOT NULL DEFAULT ({PG_TIMESTAMP_DEFAULT}),
        UNIQUE (problem_id, visitor_hash)
    )
    """,
    f"""
    CREATE TABLE IF NOT EXISTS grants (
        id            SERIAL PRIMARY KEY,
        funder        TEXT NOT NULL,
        grant_name    TEXT NOT NULL,
        amount        TEXT,
        deadline      TEXT,
        who_can_apply TEXT,
        status        TEXT,
        source_url    TEXT,
        scope_note    TEXT,
        catalog_ref   TEXT,
        problem_slug  TEXT,
        problem_title TEXT,
        domain        TEXT,
        created_at    TEXT NOT NULL DEFAULT ({PG_TIMESTAMP_DEFAULT}),
        UNIQUE (grant_name, problem_slug)
    )
    """,
    f"""
    CREATE TABLE IF NOT EXISTS note_correction_submissions (
        id                  SERIAL PRIMARY KEY,
        problem_id          INTEGER REFERENCES problems(id) ON DELETE SET NULL,
        note_id             INTEGER REFERENCES research_notes(id) ON DELETE SET NULL,
        problem_slug        TEXT,
        problem_title       TEXT NOT NULL,
        note_title          TEXT NOT NULL,
        note_type           TEXT,
        what_should_change  TEXT NOT NULL CHECK (length(trim(what_should_change)) > 0),
        source_url          TEXT,
        submitter_email     TEXT,
        submission_key      TEXT UNIQUE,
        status              TEXT NOT NULL DEFAULT 'pending'
                            CHECK (status IN ('pending', 'reviewed', 'rejected')),
        review_note         TEXT NOT NULL DEFAULT '',
        reviewed_by         INTEGER REFERENCES users(id) ON DELETE SET NULL,
        reviewed_at         TEXT,
        created_at          TEXT NOT NULL DEFAULT ({PG_TIMESTAMP_DEFAULT})
    )
    """,
    f"""
    CREATE TABLE IF NOT EXISTS opportunity_sources (
        id                  SERIAL PRIMARY KEY,
        organization        TEXT NOT NULL,
        adapter             TEXT NOT NULL CHECK (adapter IN ('greenhouse', 'lever', 'ashby', 'manual')),
        token               TEXT NOT NULL,
        board_url           TEXT NOT NULL,
        opportunity_type    TEXT NOT NULL DEFAULT 'role'
                            CHECK (opportunity_type IN ('role', 'funding', 'dataset', 'event')),
        enabled             INTEGER NOT NULL DEFAULT 1,
        last_success_at     TEXT,
        last_attempt_at     TEXT,
        last_error          TEXT,
        refresh_lease_until TEXT,
        links_ok            INTEGER NOT NULL DEFAULT 1,
        UNIQUE (adapter, token)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS problem_opportunity_sources (
        id               SERIAL PRIMARY KEY,
        problem_id       INTEGER NOT NULL REFERENCES problems(id) ON DELETE CASCADE,
        source_id        INTEGER NOT NULL REFERENCES opportunity_sources(id) ON DELETE CASCADE,
        opportunity_type TEXT NOT NULL DEFAULT 'role'
                         CHECK (opportunity_type IN ('role', 'funding', 'dataset', 'event')),
        filters_json     TEXT NOT NULL DEFAULT '{}',
        evidence_note    TEXT NOT NULL DEFAULT '',
        enabled          INTEGER NOT NULL DEFAULT 1,
        UNIQUE (problem_id, source_id, opportunity_type)
    )
    """,
    f"""
    CREATE TABLE IF NOT EXISTS opportunities (
        id               SERIAL PRIMARY KEY,
        source_id        INTEGER NOT NULL REFERENCES opportunity_sources(id) ON DELETE CASCADE,
        external_id      TEXT NOT NULL,
        opportunity_type TEXT NOT NULL DEFAULT 'role'
                         CHECK (opportunity_type IN ('role', 'funding', 'dataset', 'event')),
        title            TEXT NOT NULL,
        organization     TEXT NOT NULL,
        location         TEXT NOT NULL DEFAULT '',
        url              TEXT NOT NULL,
        department       TEXT NOT NULL DEFAULT '',
        published_at     TEXT,
        deadline         TEXT,
        first_seen_at    TEXT NOT NULL,
        last_seen_at     TEXT NOT NULL,
        status           TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'closed')),
        extra_json       TEXT NOT NULL DEFAULT '{{}}'
    )
    """,
    f"""
    CREATE TABLE IF NOT EXISTS opportunity_subscriptions (
        id               SERIAL PRIMARY KEY,
        email            TEXT NOT NULL,
        problem_id       INTEGER NOT NULL REFERENCES problems(id) ON DELETE CASCADE,
        opportunity_type TEXT NOT NULL DEFAULT 'role'
                         CHECK (opportunity_type IN ('role', 'funding', 'dataset', 'event')),
        consent_version  TEXT NOT NULL DEFAULT 'open-roles-v1',
        created_at       TEXT NOT NULL DEFAULT ({PG_TIMESTAMP_DEFAULT}),
        UNIQUE (email, problem_id, opportunity_type)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS opportunity_metrics (
        day              TEXT NOT NULL,
        problem_id       INTEGER NOT NULL,
        opportunity_type TEXT NOT NULL DEFAULT 'role',
        event            TEXT NOT NULL,
        count            INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (day, problem_id, opportunity_type, event)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS findings (
        date         TEXT PRIMARY KEY,
        headline     TEXT NOT NULL,
        context      TEXT NOT NULL,
        caveat       TEXT NOT NULL DEFAULT '',
        source_name  TEXT NOT NULL,
        source_url   TEXT NOT NULL,
        problem_slug TEXT NOT NULL,
        loaded_at    TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS finding_subscriptions (
        id               SERIAL PRIMARY KEY,
        email            TEXT NOT NULL,
        source           TEXT NOT NULL DEFAULT 'finding_of_the_day',
        consent_version  TEXT NOT NULL DEFAULT 'finding-of-the-day-v1',
        created_at       TEXT NOT NULL,
        UNIQUE (email, source)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS finding_metrics (
        day    TEXT NOT NULL,
        event  TEXT NOT NULL,
        count  INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (day, event)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS schema_meta (
        key   TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS community_reviews (
        id          SERIAL PRIMARY KEY,
        item_type   TEXT NOT NULL CHECK (item_type IN ('thread', 'comment')),
        item_id     INTEGER NOT NULL,
        status      TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'approved', 'rejected')),
        reason      TEXT NOT NULL DEFAULT '',
        reviewed_by_actor TEXT,
        reviewed_at TEXT,
        created_at  TEXT NOT NULL,
        UNIQUE (item_type, item_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS review_audit (
        id         SERIAL PRIMARY KEY,
        review_id  INTEGER NOT NULL,
        item_type  TEXT NOT NULL,
        item_id    INTEGER NOT NULL,
        action     TEXT NOT NULL CHECK (action IN ('approve', 'reject')),
        actor      TEXT NOT NULL,
        reason     TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS thread_drafts (
        token        TEXT PRIMARY KEY,
        problem_id   INTEGER NOT NULL,
        thread_type  TEXT,
        title        TEXT,
        body         TEXT,
        source_url   TEXT,
        open_call_id TEXT,
        ai_task      TEXT,
        country      TEXT,
        created_at   TEXT NOT NULL
    )
    """,
]

PG_INDEX_STATEMENTS = [
    "CREATE UNIQUE INDEX IF NOT EXISTS idx_problems_slug ON problems(slug)",
    "CREATE INDEX IF NOT EXISTS idx_problems_status ON problems(status)",
    "CREATE INDEX IF NOT EXISTS idx_problems_domain ON problems(domain)",
    "CREATE INDEX IF NOT EXISTS idx_problems_priority ON problems(priority)",
    "CREATE INDEX IF NOT EXISTS idx_notes_problem ON research_notes(problem_id)",
    "CREATE INDEX IF NOT EXISTS idx_notes_type ON research_notes(note_type)",
    "CREATE INDEX IF NOT EXISTS idx_problems_stage ON problems(stage)",
    "CREATE INDEX IF NOT EXISTS idx_threads_problem ON threads(problem_id, thread_type)",
    "CREATE INDEX IF NOT EXISTS idx_threads_score ON threads(problem_id, score)",
    "CREATE INDEX IF NOT EXISTS idx_threads_user ON threads(user_id)",
    "CREATE INDEX IF NOT EXISTS idx_comments_thread ON comments(thread_id)",
    "CREATE INDEX IF NOT EXISTS idx_reactions_target ON reactions(target_type, target_id)",
    "CREATE INDEX IF NOT EXISTS idx_problem_media_order ON problem_media(problem_id, display_order, id)",
    "CREATE INDEX IF NOT EXISTS idx_daily_active_visitors_day ON daily_active_visitors(day)",
    "CREATE INDEX IF NOT EXISTS idx_rate_limits_window ON rate_limits(window_start)",
    "CREATE INDEX IF NOT EXISTS idx_open_calls_problem_status ON open_calls(problem_id, status)",
    "CREATE INDEX IF NOT EXISTS idx_open_calls_status_created ON open_calls(status, created_at)",
    "CREATE INDEX IF NOT EXISTS idx_problem_submissions_status_created ON problem_submissions(status, created_at)",
    "CREATE INDEX IF NOT EXISTS idx_partner_inquiries_created ON partner_inquiries(created_at)",
    "CREATE INDEX IF NOT EXISTS idx_problem_endorsements_problem ON problem_endorsements(problem_id)",
    "CREATE INDEX IF NOT EXISTS idx_grants_problem_slug ON grants(problem_slug)",
    "CREATE INDEX IF NOT EXISTS idx_note_corrections_status_created ON note_correction_submissions(status, created_at)",
    "CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email_lower ON users (LOWER(email))",
    "CREATE UNIQUE INDEX IF NOT EXISTS idx_users_handle_lower ON users (LOWER(handle))",
    "CREATE UNIQUE INDEX IF NOT EXISTS idx_email_subscribers_email_lower ON email_subscribers (LOWER(email))",
    "CREATE INDEX IF NOT EXISTS idx_opportunity_sources_enabled ON opportunity_sources(enabled, adapter)",
    "CREATE INDEX IF NOT EXISTS idx_problem_opportunity_sources_problem ON problem_opportunity_sources(problem_id, enabled)",
    "CREATE INDEX IF NOT EXISTS idx_opportunities_source_status ON opportunities(source_id, status)",
    "CREATE UNIQUE INDEX IF NOT EXISTS idx_opportunities_source_external ON opportunities(source_id, external_id)",
    "CREATE INDEX IF NOT EXISTS idx_opportunity_subscriptions_problem ON opportunity_subscriptions(problem_id)",
    "CREATE UNIQUE INDEX IF NOT EXISTS idx_opportunity_subscriptions_email_problem ON opportunity_subscriptions (LOWER(email), problem_id, opportunity_type)",
    "CREATE INDEX IF NOT EXISTS idx_opportunity_metrics_day ON opportunity_metrics(day, event)",
    "CREATE INDEX IF NOT EXISTS idx_findings_date ON findings(date)",
    "CREATE UNIQUE INDEX IF NOT EXISTS idx_finding_subscriptions_email_source ON finding_subscriptions (LOWER(email), source)",
    "CREATE INDEX IF NOT EXISTS idx_finding_metrics_day ON finding_metrics(day, event)",
    "CREATE INDEX IF NOT EXISTS idx_threads_review_status ON threads(review_status)",
    "CREATE INDEX IF NOT EXISTS idx_comments_review_status ON comments(review_status)",
    "CREATE INDEX IF NOT EXISTS idx_community_reviews_status ON community_reviews(status, created_at)",
    "CREATE INDEX IF NOT EXISTS idx_review_audit_review ON review_audit(review_id, created_at)",
]

TABLES_WITH_ID = {
    "problems", "research_notes", "users", "threads", "comments", "reactions", "email_subscribers",
    "problem_media", "problem_submissions", "partner_inquiries", "problem_endorsements", "grants",
    "note_correction_submissions", "opportunity_sources", "problem_opportunity_sources",
    "opportunities", "opportunity_subscriptions", "finding_subscriptions",
    "community_reviews", "review_audit",
}

_INSERT_TABLE_RE = re.compile(
    r"^\s*INSERT\s+(?:OR\s+IGNORE\s+)?INTO\s+([A-Za-z_][A-Za-z0-9_]*)",
    re.IGNORECASE,
)
_INSERT_OR_IGNORE_RE = re.compile(r"^\s*INSERT\s+OR\s+IGNORE\s+INTO\s+", re.IGNORECASE)


def utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text[:80] or "problem"


def _integrity_error_types():
    types: list[type[BaseException]] = [sqlite3.IntegrityError]
    try:
        import psycopg
        types.append(psycopg.IntegrityError)
    except ImportError:  # pragma: no cover - dependency is declared, kept for safety
        pass
    return tuple(types)


IntegrityError = _integrity_error_types()


# ---------------------------------------------------------------- SQL helpers

def qmark_to_percent(sql: str) -> str:
    """Convert SQLite ``?`` placeholders to psycopg ``%s``.

    Question marks inside single- or double-quoted string literals are left
    unchanged. Literal ``%`` characters are doubled so psycopg does not treat
    them as placeholders.
    """
    out: list[str] = []
    i = 0
    n = len(sql)
    in_single = False
    in_double = False
    while i < n:
        ch = sql[i]
        nxt = sql[i + 1] if i + 1 < n else ""
        if in_single:
            out.append(ch)
            if ch == "'" and nxt == "'":
                out.append(nxt)
                i += 2
                continue
            if ch == "'":
                in_single = False
            elif ch == "%":
                out.append("%")
            i += 1
            continue
        if in_double:
            out.append(ch)
            if ch == '"' and nxt == '"':
                out.append(nxt)
                i += 2
                continue
            if ch == '"':
                in_double = False
            elif ch == "%":
                out.append("%")
            i += 1
            continue
        if ch == "'":
            in_single = True
            out.append(ch)
        elif ch == '"':
            in_double = True
            out.append(ch)
        elif ch == "?":
            out.append("%s")
        elif ch == "%":
            out.append("%%")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def rewrite_insert_or_ignore(sql: str) -> str:
    """Turn ``INSERT OR IGNORE`` into Postgres ``ON CONFLICT DO NOTHING``."""
    if not _INSERT_OR_IGNORE_RE.search(sql):
        return sql
    rewritten = _INSERT_OR_IGNORE_RE.sub("INSERT INTO ", sql, count=1).rstrip().rstrip(";")
    if re.search(r"\bON\s+CONFLICT\b", rewritten, re.IGNORECASE):
        return rewritten
    return rewritten + " ON CONFLICT DO NOTHING"


def adapt_sql(sql: str, engine: str = "postgres") -> str:
    """Rewrite SQLite dialect SQL so the same statement runs on Postgres."""
    if engine != "postgres":
        return sql
    adapted = rewrite_insert_or_ignore(sql)
    adapted = re.sub(
        r"ORDER BY\s+domain\s+COLLATE\s+NOCASE",
        "ORDER BY LOWER(domain)",
        adapted,
        flags=re.IGNORECASE,
    )
    adapted = re.sub(r"\s+COLLATE\s+NOCASE", "", adapted, flags=re.IGNORECASE)
    adapted = re.sub(r"\bLIKE\b", "ILIKE", adapted, flags=re.IGNORECASE)
    adapted = re.sub(r"\bIS NOT\s+\?", "IS DISTINCT FROM ?", adapted, flags=re.IGNORECASE)
    return adapted


def prepare_postgres_sql(sql: str) -> tuple[str, bool]:
    """Return ``(sql, wants_lastrowid)`` ready for psycopg."""
    adapted = adapt_sql(sql, "postgres")
    wants_id = False
    match = _INSERT_TABLE_RE.match(adapted)
    if match and match.group(1).lower() in TABLES_WITH_ID:
        if not re.search(r"\bRETURNING\b", adapted, re.IGNORECASE):
            adapted = adapted.rstrip().rstrip(";") + " RETURNING id"
            wants_id = True
        else:
            wants_id = True
    return qmark_to_percent(adapted), wants_id


def split_sql_script(script: str) -> list[str]:
    statements = []
    for part in script.split(";"):
        stmt = part.strip()
        if stmt:
            statements.append(stmt)
    return statements


# ---------------------------------------------------------------- connections

class PgRow(dict):
    """Dict row that also supports sqlite3.Row-style positional access."""

    def __getitem__(self, key):
        if isinstance(key, int):
            return list(self.values())[key]
        return super().__getitem__(key)


def pg_row_factory(cursor):
    from psycopg.rows import dict_row

    make_dict = dict_row(cursor)

    def make_row(values):
        mapping = make_dict(values)
        if mapping is None:
            return None
        return PgRow(mapping)

    return make_row


class PgCursor:
    def __init__(self, cursor, lastrowid=None):
        self._cursor = cursor
        self.lastrowid = lastrowid
        self.rowcount = cursor.rowcount

    def fetchone(self):
        return self._cursor.fetchone()

    def fetchall(self):
        return self._cursor.fetchall()

    def __iter__(self):
        return iter(self._cursor)


class PgConnection:
    """Minimal psycopg wrapper that matches the sqlite3 connection API used by routes."""

    engine = "postgres"

    def __init__(self, conn):
        self._conn = conn

    def execute(self, sql, params=()):
        prepared, wants_id = prepare_postgres_sql(sql)
        cur = self._conn.execute(prepared, params or None)
        lastrowid = None
        if wants_id:
            row = cur.fetchone()
            if row is not None:
                lastrowid = row["id"] if "id" in row else row[0]
        return PgCursor(cur, lastrowid=lastrowid)

    def executescript(self, script: str):
        for statement in split_sql_script(script):
            self.execute(statement)
        return self

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        self._conn.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type is None:
            self.commit()
        else:
            self.rollback()
        return False


def connect_sqlite(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path, timeout=5)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def connect_postgres(url: str) -> PgConnection:
    if uses_isolated_vercel_database():
        allowed = preview_database_url_from_env()
        normalized = normalize_database_url(url) or url
        if not allowed or normalized != allowed:
            raise RuntimeError(
                "preview: refusing Postgres connection; production database not used"
            )

    import psycopg

    normalized = normalize_database_url(url) or url
    conn = psycopg.connect(normalized, row_factory=pg_row_factory)
    return PgConnection(conn)


def connect(target: str):
    target = guard_preview_database_target(target)
    if is_postgres_url(target):
        return connect_postgres(target)
    return connect_sqlite(target)


def database_engine(target: str | None = None) -> str:
    value = target if target is not None else current_app.config["DATABASE"]
    value = guard_preview_database_target(value)
    return "postgres" if is_postgres_url(value) else "sqlite"


def get_db():
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE"])
    return g.db


def close_db(exc=None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_app(app) -> None:
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
    app.cli.add_command(import_problems_command)


@click.command("init-db")
@with_appcontext
def init_db_command():
    """Create or migrate the database (safe to run repeatedly)."""
    report = init_db()
    click.echo(f"Database ready: {redact_database_url(current_app.config['DATABASE'])} ({report})")


# ---------------------------------------------------------------- migration


@click.command("import-problems")
@with_appcontext
@click.argument("path", type=click.Path(exists=True, dir_okay=False))
@click.option("--update-existing", is_flag=True, help="Refresh existing problems' details from the file.")
def import_problems_command(path, update_existing):
    """Import problems, research notes and media from a JSON file (safe to re-run)."""
    from .media import import_problems, load_problem_file

    problems = load_problem_file(path)
    conn = get_db()
    report = import_problems(conn, problems, update_existing=update_existing)
    conn.commit()
    click.echo(
        "Imported {created} new, updated {updated}, unchanged {unchanged}, "
        "notes added {notes_added}, media added {media_added}, skipped {skipped}.".format(**report)
    )

def _is_postgres(conn) -> bool:
    return isinstance(conn, PgConnection)


def _tables(conn) -> set[str]:
    if _is_postgres(conn):
        rows = conn.execute(
            "SELECT tablename FROM pg_catalog.pg_tables WHERE schemaname = 'public'"
        ).fetchall()
        return {r[0] for r in rows}
    return {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def _columns(conn, table: str) -> set[str]:
    if _is_postgres(conn):
        rows = conn.execute(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_schema = 'public' AND table_name = ?",
            (table,),
        ).fetchall()
        return {r[0] for r in rows}
    return {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}


def unique_slug(conn, title: str, problem_id: int | None = None) -> str:
    base = slugify(title or "")
    slug, n = base, 2
    while conn.execute(
        "SELECT 1 FROM problems WHERE slug = ? AND id IS NOT ?", (slug, problem_id)
    ).fetchone():
        slug = f"{base}-{n}"
        n += 1
    return slug


def _ensure_problem_columns(conn, legacy_cols: set[str]) -> list[str]:
    actions: list[str] = []
    current_cols = _columns(conn, "problems")
    postgres = _is_postgres(conn)
    for col, definition in PROBLEM_COLUMNS.items():
        if col not in current_cols:
            if postgres:
                conn.execute(f"ALTER TABLE problems ADD COLUMN IF NOT EXISTS {col} {definition}")
            else:
                conn.execute(f"ALTER TABLE problems ADD COLUMN {col} {definition}")
            if legacy_cols:
                actions.append(f"added problems.{col}")
    return actions


REVIEW_COLUMNS = {
    "threads": {
        "review_status": "TEXT NOT NULL DEFAULT 'published'",
        "review_reason": "TEXT NOT NULL DEFAULT ''",
        "reviewed_by_actor": "TEXT",
        "reviewed_at": "TEXT",
        "open_call_id": "INTEGER",
    },
    "comments": {
        "review_status": "TEXT NOT NULL DEFAULT 'published'",
        "review_reason": "TEXT NOT NULL DEFAULT ''",
        "reviewed_by_actor": "TEXT",
        "reviewed_at": "TEXT",
    },
}


def _ensure_review_columns(conn) -> list[str]:
    """Add review columns. Existing rows keep the published default."""
    actions: list[str] = []
    tables = _tables(conn)
    postgres = _is_postgres(conn)
    for table, columns in REVIEW_COLUMNS.items():
        if table not in tables:
            continue
        current = _columns(conn, table)
        for col, definition in columns.items():
            if col in current:
                continue
            try:
                if postgres:
                    conn.execute(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {col} {definition}")
                else:
                    conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {definition}")
            except Exception as exc:
                # Concurrent init can race the column check. Treat an already-added
                # column as success so startup stays idempotent.
                message = str(exc).lower()
                if postgres or (
                    "duplicate column" not in message and "already exists" not in message
                ):
                    raise
                continue
            actions.append(f"added {table}.{col}")
    return actions


def _ensure_opportunity_source_columns(conn) -> list[str]:
    if "opportunity_sources" not in _tables(conn):
        return []
    current_cols = _columns(conn, "opportunity_sources")
    if "links_ok" in current_cols:
        return []
    if _is_postgres(conn):
        conn.execute(
            "ALTER TABLE opportunity_sources ADD COLUMN IF NOT EXISTS links_ok INTEGER NOT NULL DEFAULT 1"
        )
    else:
        conn.execute(
            "ALTER TABLE opportunity_sources ADD COLUMN links_ok INTEGER NOT NULL DEFAULT 1"
        )
    return ["added opportunity_sources.links_ok"]


def _backfill_problems(conn) -> list[str]:
    actions: list[str] = []
    now = utcnow()
    conn.execute("UPDATE problems SET description = '' WHERE description IS NULL")
    conn.execute("UPDATE problems SET domain = 'General' WHERE domain IS NULL OR trim(domain) = ''")
    conn.execute("UPDATE problems SET created_at = ? WHERE created_at IS NULL OR created_at = ''", (now,))
    conn.execute(
        "UPDATE problems SET updated_at = created_at WHERE updated_at IS NULL OR updated_at = ''"
    )

    for col, aliases, default in (
        ("status", STATUS_ALIASES, "Open"),
        ("priority", PRIORITY_ALIASES, "Medium"),
    ):
        for row in conn.execute(f"SELECT DISTINCT {col} FROM problems").fetchall():
            raw = row[0]
            canonical = aliases.get(str(raw).strip().lower(), default) if raw is not None else default
            if raw != canonical:
                if raw is None:
                    conn.execute(f"UPDATE problems SET {col} = ? WHERE {col} IS NULL", (canonical,))
                else:
                    conn.execute(f"UPDATE problems SET {col} = ? WHERE {col} = ?", (canonical, raw))
                actions.append(f"normalized {col} {raw!r} -> {canonical!r}")

    missing = conn.execute("SELECT id, title FROM problems WHERE slug IS NULL OR slug = ''").fetchall()
    for row in missing:
        conn.execute(
            "UPDATE problems SET slug = ? WHERE id = ?",
            (unique_slug(conn, row["title"], row["id"]), row["id"]),
        )
    if missing:
        actions.append(f"backfilled {len(missing)} slugs")

    # Phase 1: stage + progress, backfilled from status only where missing.
    for status, stage in STAGE_FOR_STATUS.items():
        cur = conn.execute(
            "UPDATE problems SET stage = ? WHERE status = ? AND (stage IS NULL OR trim(stage) = '')",
            (stage, status),
        )
        if cur.rowcount:
            actions.append(f"backfilled stage for {cur.rowcount} '{status}' problems")
    conn.execute("UPDATE problems SET stage = 'Exploring' WHERE stage IS NULL OR trim(stage) = ''")
    for status, pct in PROGRESS_FOR_STATUS.items():
        cur = conn.execute(
            "UPDATE problems SET progress = ? WHERE status = ? AND progress IS NULL", (pct, status)
        )
        if cur.rowcount:
            actions.append(f"backfilled progress for {cur.rowcount} '{status}' problems")
    conn.execute("UPDATE problems SET progress = 0 WHERE progress IS NULL")
    conn.execute("UPDATE problems SET progress = 0 WHERE progress < 0")
    conn.execute("UPDATE problems SET progress = 100 WHERE progress > 100")
    return actions


def migrate_sqlite(conn: sqlite3.Connection) -> list[str]:
    """Bring any existing SQLite database up to the current schema without data loss."""
    actions: list[str] = []
    tables = _tables(conn)

    # Very old layouts might have used a singular table name.
    if "problems" not in tables and "problem" in tables:
        conn.execute("ALTER TABLE problem RENAME TO problems")
        actions.append("renamed table problem -> problems")

    had_problems = "problems" in _tables(conn)
    legacy_cols = _columns(conn, "problems") if had_problems else set()

    conn.executescript(SCHEMA_SQL)
    actions += _ensure_problem_columns(conn, legacy_cols)
    actions += _ensure_opportunity_source_columns(conn)
    actions += _ensure_review_columns(conn)

    legacy_domain = next((c for c in ("category", "area", "field") if c in legacy_cols), None)
    if legacy_domain and "domain" not in legacy_cols:
        conn.execute(
            f"UPDATE problems SET domain = trim({legacy_domain}) "
            f"WHERE {legacy_domain} IS NOT NULL AND trim({legacy_domain}) != ''"
        )
        actions.append(f"copied problems.{legacy_domain} -> domain")
    legacy_desc = next((c for c in ("details", "summary", "body") if c in legacy_cols), None)
    if legacy_desc and "description" not in legacy_cols:
        conn.execute(f"UPDATE problems SET description = COALESCE({legacy_desc}, '')")
        actions.append(f"copied problems.{legacy_desc} -> description")
    if "created" in legacy_cols and "created_at" not in legacy_cols:
        conn.execute("UPDATE problems SET created_at = created WHERE created IS NOT NULL")

    actions += _backfill_problems(conn)
    conn.executescript(INDEX_SQL)
    conn.execute(
        "INSERT INTO schema_meta(key, value) VALUES ('schema_version', ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (str(SCHEMA_VERSION),),
    )
    conn.commit()
    return actions


def migrate_postgres(conn: PgConnection) -> list[str]:
    """Create or update the Postgres schema idempotently."""
    actions: list[str] = []
    had_problems = "problems" in _tables(conn)
    legacy_cols = _columns(conn, "problems") if had_problems else set()

    for statement in PG_SCHEMA_STATEMENTS:
        conn.execute(statement)
    actions += _ensure_problem_columns(conn, legacy_cols)
    actions += _ensure_opportunity_source_columns(conn)
    actions += _ensure_review_columns(conn)
    actions += _backfill_problems(conn)
    for statement in PG_INDEX_STATEMENTS:
        conn.execute(statement)
    conn.execute(
        "INSERT INTO schema_meta(key, value) VALUES ('schema_version', ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (str(SCHEMA_VERSION),),
    )
    return actions


def migrate(conn) -> list[str]:
    """Bring any existing database up to the current schema without data loss."""
    if _is_postgres(conn):
        return migrate_postgres(conn)
    return migrate_sqlite(conn)


def _meta(conn, key):
    row = conn.execute("SELECT value FROM schema_meta WHERE key = ?", (key,)).fetchone()
    return row[0] if row else None


def _set_meta(conn, key, value):
    conn.execute(
        "INSERT INTO schema_meta(key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )


def seed(conn, seed_demo_users: bool = True, commit: bool = True) -> list[str]:
    """Seed sample problems (fresh DB only), starter research notes (once),
    and the expanded catalog (once, by slug)."""
    from .seed_data import SAMPLE_NOTES, SAMPLE_PROBLEMS

    actions: list[str] = []
    count = conn.execute("SELECT COUNT(*) FROM problems").fetchone()[0]
    if count == 0 and _meta(conn, "seed_problems") is None:
        now = utcnow()
        for p in SAMPLE_PROBLEMS:
            conn.execute(
                "INSERT INTO problems (slug, title, description, domain, status, priority, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (unique_slug(conn, p["title"]), p["title"], p["description"], p["domain"],
                 p["status"], p["priority"], now, now),
            )
        actions.append("seeded sample problems")
    # Mark as handled even if problems already existed, so that a user who later
    # deletes every problem does not get the samples back.
    _set_meta(conn, "seed_problems", "done")

    note_count = conn.execute("SELECT COUNT(*) FROM research_notes").fetchone()[0]
    if note_count == 0 and _meta(conn, "seed_notes") is None:
        now = utcnow()
        inserted = 0
        for row in conn.execute("SELECT id, title FROM problems").fetchall():
            notes = SAMPLE_NOTES.get(row["title"].strip().lower()) or [{
                "title": f"Map existing work on: {row['title']}",
                "note_type": "Existing Work",
                "content": "Starter entry: list the organizations, papers, and programs already "
                           "working on this problem, and note what remains unsolved.",
                "source_url": None,
                "author": "Human Progress Lab",
            }]
            for n in notes:
                conn.execute(
                    "INSERT INTO research_notes (problem_id, title, note_type, content, source_url, author, created_at, updated_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (row["id"], n["title"], n["note_type"], n["content"], n.get("source_url"),
                     n.get("author"), now, now),
                )
                inserted += 1
        _set_meta(conn, "seed_notes", "done")
        if inserted:
            actions.append(f"seeded {inserted} research notes")
    actions += seed_catalog(conn)
    actions += seed_problem_media(conn)
    actions += seed_catalog_media(conn)
    actions += optimize_wikimedia_thumbs(conn)
    actions += fix_catalog_media_and_notes(conn)
    actions += backfill_missing_problem_media(conn)
    actions += fix_catalog_link_audit(conn)
    actions += seed_biosecurity_expansion(conn)
    actions += seed_accepted_catalog_drafts(conn)
    actions += seed_accepted_catalog_drafts_v2(conn)
    actions += seed_accepted_catalog_batch_007(conn)
    actions += seed_accepted_catalog_obesity_glp1(conn)
    actions += seed_accepted_catalog_cancer_vaccines(conn)
    from .content_review import apply_content_review_fixes
    actions += apply_content_review_fixes(conn)
    from .copy_findings import apply_copy_findings
    actions += apply_copy_findings(conn)
    actions += seed_researcher_existing_work(conn)
    if seed_demo_users:
        actions += seed_community(conn)
    if commit:
        conn.commit()
    return actions


CATALOG_SEED_KEY = "seed_catalog_50_v1"


def seed_catalog(conn) -> list[str]:
    """Add the expanded 50-problem catalog once, keyed by slug.

    Live databases already contain the original sample problems, so this cannot
    depend on the problems table being empty. Existing slugs are read in one
    query and only missing catalog problems (with their research notes) are
    inserted. A schema_meta marker records that the expansion ran, so problems a
    curator later deletes are not brought back on the next cold start.
    """
    from .catalog_50 import CATALOG_PROBLEMS

    if _meta(conn, CATALOG_SEED_KEY) is not None:
        return []
    existing_slugs = {
        row[0] for row in conn.execute("SELECT slug FROM problems").fetchall() if row[0]
    }
    existing_titles = {
        row[0].strip().lower()
        for row in conn.execute("SELECT title FROM problems").fetchall()
        if row[0]
    }
    now = utcnow()
    inserted = 0
    notes_inserted = 0
    for p in CATALOG_PROBLEMS:
        slug = p["slug"]
        if slug in existing_slugs or p["title"].strip().lower() in existing_titles:
            continue
        cur = conn.execute(
            "INSERT INTO problems (slug, title, description, domain, status, priority, stage, progress, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (slug, p["title"], p["description"], p["domain"], p["status"], p["priority"],
             p["stage"], int(p["progress"]), now, now),
        )
        problem_id = cur.lastrowid
        existing_slugs.add(slug)
        existing_titles.add(p["title"].strip().lower())
        inserted += 1
        for n in p.get("research_notes") or []:
            conn.execute(
                "INSERT INTO research_notes (problem_id, title, note_type, content, source_url, author, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (problem_id, n["title"], n["note_type"], n["content"], n.get("source_url"),
                 n.get("author"), now, now),
            )
            notes_inserted += 1
    _set_meta(conn, CATALOG_SEED_KEY, "done")
    if inserted:
        return [f"seeded {inserted} catalog problems and {notes_inserted} research notes"]
    return []



def seed_problem_media(conn) -> list[str]:
    """Attach media declared in seed data (``media`` list or ``image_url`` / ``video_url``).

    Runs once, tracked by ``schema_meta`` key ``seed_media_v1``, and only once at
    least one seed problem actually declares media. Until then the marker is left
    unset so media added to the seed later is picked up on the next start.
    Problems are matched by slug, then by title. Existing rows with the same
    type and URL are skipped, and nothing is ever deleted.
    """
    from .media import insert_seed_media, normalize_seed_media
    from .seed_data import SAMPLE_PROBLEMS

    if _meta(conn, "seed_media_v1") is not None:
        return []
    # Catalog media is handled separately by seed_catalog_media, which has its
    # own one-time marker (seed_catalog_50_media_v1).
    seed_problems = list(SAMPLE_PROBLEMS)
    if not any(normalize_seed_media(p) for p in seed_problems if isinstance(p, dict)):
        return []

    by_slug = {}
    by_title = {}
    for row in conn.execute("SELECT id, slug, title FROM problems").fetchall():
        if row["slug"]:
            by_slug[row["slug"]] = row["id"]
        if row["title"]:
            by_title.setdefault(row["title"].strip().lower(), row["id"])
    now = utcnow()
    inserted = 0
    for p in seed_problems:
        if not isinstance(p, dict):
            continue
        pid = by_slug.get(p.get("slug")) if p.get("slug") else None
        if pid is None and p.get("title"):
            pid = by_title.get(p["title"].strip().lower())
        if pid is None:
            continue
        inserted += insert_seed_media(conn, pid, p, now)
    _set_meta(conn, "seed_media_v1", "done")
    return [f"seeded {inserted} media links"] if inserted else []

CATALOG_MEDIA_SEED_KEY = "seed_catalog_50_media_v1"


def seed_catalog_media(conn) -> list[str]:
    """Attach the verified catalog media (images and YouTube videos) once.

    Runs after ``seed_catalog`` and the schema v4 migration that creates
    ``problem_media``. Live databases already carry the ``seed_catalog_50_v1``
    marker, so this step has its own marker, ``seed_catalog_50_media_v1``.
    Each catalog problem is matched to an existing row by slug. A media URL the
    problem already has (for example from ``import-problems`` or a curator) is
    skipped, so nothing is duplicated. The marker is written afterwards, so
    media a curator later removes is not brought back on the next start.
    """
    from .catalog_50 import CATALOG_PROBLEMS
    from .media import normalize_seed_media

    if _meta(conn, CATALOG_MEDIA_SEED_KEY) is not None:
        return []
    now = utcnow()
    inserted = 0
    for p in CATALOG_PROBLEMS:
        entries = normalize_seed_media({"media": p.get("media") or []})
        if not entries or not p.get("slug"):
            continue
        row = conn.execute("SELECT id FROM problems WHERE slug = ?", (p["slug"],)).fetchone()
        if row is None:
            continue
        problem_id = row[0]
        existing = {
            r[0] for r in conn.execute(
                "SELECT url FROM problem_media WHERE problem_id = ?", (problem_id,)
            ).fetchall()
        }
        order = int(conn.execute(
            "SELECT COALESCE(MAX(display_order), -1) FROM problem_media WHERE problem_id = ?",
            (problem_id,),
        ).fetchone()[0]) + 1
        for e in entries:
            if e["url"] in existing:
                continue
            conn.execute(
                "INSERT INTO problem_media (problem_id, media_type, url, caption, display_order, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (problem_id, e["media_type"], e["url"], e["caption"], order, now),
            )
            existing.add(e["url"])
            order += 1
            inserted += 1
    _set_meta(conn, CATALOG_MEDIA_SEED_KEY, "done")
    return [f"seeded {inserted} catalog media items"] if inserted else []


WIKIMEDIA_THUMB_KEY = "optimize_wikimedia_thumbs_v1"


def optimize_wikimedia_thumbs(conn) -> list[str]:
    """Rewrite stored Wikimedia Commons URLs to local ``/static/media/`` files.

    Production databases already have ``seed_catalog_50_media_v1=done`` and the
    original Commons URLs in ``problem_media``. This one-time step updates
    matching rows in place with ``?`` placeholders. A curator who already
    changed or deleted a row is left alone: the UPDATE matches only the exact
    original or thumbnail URL. The marker is recorded afterwards so later
    startups are no-ops.
    """
    if "problem_media" not in _tables(conn):
        return []
    if _meta(conn, WIKIMEDIA_THUMB_KEY) is not None:
        return []
    from .catalog_50 import WIKIMEDIA_LOCAL_MEDIA

    updated = 0
    for original, thumb, local in WIKIMEDIA_LOCAL_MEDIA:
        for old in (original, thumb):
            cur = conn.execute(
                "UPDATE problem_media SET url = ? WHERE url = ?",
                (local, old),
            )
            updated += int(cur.rowcount or 0)
    _set_meta(conn, WIKIMEDIA_THUMB_KEY, "done")
    return [f"optimized {updated} Wikimedia thumbnail URLs"] if updated else []


CATALOG_DATA_FIX_KEY = "fix_catalog_media_and_notes_v1"
CANARY_CEMENT_IMAGE_URL = (
    "https://img.canarymedia.com/content/uploads/Sublime-Systems-cement_GettyImages-1708221002.jpg"
    "?auto=compress%2Cformat&crop=focalpoint&fit=crop&fp-x=0.5&fp-y=0.5&h=630&q=82&w=1200"
    "&s=bcf8735d7947b7c73c1ee026bd081685"
)
LOCAL_CEMENT_IMAGE_URL = "/static/media/low-carbon-cement.jpg"
HOUSING_SLUG = "building-affordable-housing-faster-and-at-lower-cost"
HOUSING_ICON_NOTE_TITLE = (
    "ICON 3D-printed homes, including 100+ homes at Community First! Village in Austin"
)
HOUSING_MODULAR_NOTE_TITLE = (
    "Modular and panelized construction accounted for about "
    "3% of U.S. multifamily buildings completed in 2025"
)
HOUSING_MODULAR_NOTE_TITLE_PREVIOUS = (
    "Modular and panelized apartment projects, which accounted for about "
    "3% of U.S. multifamily buildings completed in 2025"
)
HOUSING_MODULAR_NOTE_TITLE_LEGACY = (
    "modular apartment projects, which with panelized construction were "
    "about 3% of US multifamily buildings completed in 2025"
)
HOUSING_ICON_NOTE_URL = (
    "https://www.axios.com/local/austin/2026/07/15/icon-texas-3d-printed-homes-community-first-village"
)
HOUSING_MODULAR_NOTE_URL = "https://www.housingwire.com/articles/modular-housing-was-supposed-to-be-cheaper/"


def fix_catalog_media_and_notes(conn) -> list[str]:
    """Rewrite the cement image URL and swap two affordable-housing note sources.

    Production databases already have catalog media and notes seeded. This
    one-time step updates matching rows in place with ``?`` placeholders.
    A curator who already changed or deleted a row is left alone: media is
    matched by the exact original Canary Media URL, and notes are matched by
    problem slug plus title plus the previously stored (swapped) URL. The
    marker is recorded afterwards so later startups are no-ops.
    """
    tables = _tables(conn)
    if "problem_media" not in tables or "research_notes" not in tables or "problems" not in tables:
        return []
    if _meta(conn, CATALOG_DATA_FIX_KEY) is not None:
        return []

    updated = 0
    cur = conn.execute(
        "UPDATE problem_media SET url = ? WHERE url = ?",
        (LOCAL_CEMENT_IMAGE_URL, CANARY_CEMENT_IMAGE_URL),
    )
    updated += int(cur.rowcount or 0)

    housing = conn.execute("SELECT id FROM problems WHERE slug = ?", (HOUSING_SLUG,)).fetchone()
    if housing is not None:
        problem_id = housing[0]
        for titles, old_url, new_url in (
            ((HOUSING_ICON_NOTE_TITLE,), HOUSING_MODULAR_NOTE_URL, HOUSING_ICON_NOTE_URL),
            (
                (
                    HOUSING_MODULAR_NOTE_TITLE,
                    HOUSING_MODULAR_NOTE_TITLE_PREVIOUS,
                    HOUSING_MODULAR_NOTE_TITLE_LEGACY,
                ),
                HOUSING_ICON_NOTE_URL,
                HOUSING_MODULAR_NOTE_URL,
            ),
        ):
            for title in titles:
                cur = conn.execute(
                    "UPDATE research_notes SET source_url = ? "
                    "WHERE problem_id = ? AND title = ? AND source_url = ?",
                    (new_url, problem_id, title, old_url),
                )
                updated += int(cur.rowcount or 0)

    _set_meta(conn, CATALOG_DATA_FIX_KEY, "done")
    return [f"fixed {updated} catalog media and note rows"] if updated else []


def _catalog_ready_for_updates(conn) -> bool:
    """True when the original catalog is present so one-time data updates can run."""
    if "problems" not in _tables(conn):
        return False
    if _meta(conn, CATALOG_SEED_KEY) is not None:
        return True
    row = conn.execute("SELECT COUNT(*) FROM problems").fetchone()
    return bool(row and row[0])


def backfill_missing_problem_media(conn) -> list[str]:
    """Attach local images and YouTube videos to the 13 problems that lacked media.

    Matches each problem by slug and inserts a media row only when that problem
    does not already have the same URL. Curator-added or rewritten media is left
    alone. The marker is written only after at least one of the 13 slugs exists,
    so an empty unseeded database does not skip the backfill later.
    """
    from .media import insert_seed_media
    from .seed_catalog_updates import MEDIA_BACKFILL_13, MEDIA_BACKFILL_KEY

    tables = _tables(conn)
    if "problem_media" not in tables or "problems" not in tables:
        return []
    if _meta(conn, MEDIA_BACKFILL_KEY) is not None:
        return []
    if not _catalog_ready_for_updates(conn):
        return []

    now = utcnow()
    inserted = 0
    matched = 0
    for item in MEDIA_BACKFILL_13:
        row = conn.execute("SELECT id FROM problems WHERE slug = ?", (item["slug"],)).fetchone()
        if row is None:
            continue
        matched += 1
        inserted += insert_seed_media(conn, row[0], item, now)
    if matched == 0:
        return []
    _set_meta(conn, MEDIA_BACKFILL_KEY, "done")
    return [f"backfilled {inserted} missing problem media items"] if inserted else []


def _problem_id_for_slug(conn, slug):
    row = conn.execute("SELECT id FROM problems WHERE slug = ?", (slug,)).fetchone()
    return row[0] if row else None


def _insert_note(conn, problem_id, note, now) -> None:
    conn.execute(
        "INSERT INTO research_notes (problem_id, title, note_type, content, source_url, author, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (problem_id, note["title"], note["note_type"], note["content"], note.get("source_url"),
         note.get("author"), now, now),
    )


def fix_catalog_link_audit(conn) -> list[str]:
    """Apply verified research-note URL fixes without touching curator edits.

    Each note is matched by problem slug plus the exact old title and old URL.
    Swaps update in place. The methane note split rewrites the combined row and
    inserts the second note only when that title/URL is not already present.
    ID 55 (affordable housing) is not part of this pass.
    """
    from .seed_catalog_updates import (
        ID30_METHANESAT_NOTE,
        ID30_OLD_TITLE,
        ID30_OLD_URL,
        ID30_SLUG,
        ID30_TEXAS_NOTE,
        LINK_AUDIT_KEY,
        LINK_AUDIT_URL_FIXES,
        WORLD_BANK_NEW_URL,
        WORLD_BANK_NOTE_TITLE,
        WORLD_BANK_OLD_URL,
        WORLD_BANK_SLUG,
    )

    tables = _tables(conn)
    if "research_notes" not in tables or "problems" not in tables:
        return []
    if _meta(conn, LINK_AUDIT_KEY) is not None:
        return []
    if not _catalog_ready_for_updates(conn):
        return []

    updated = 0
    from .content_review import note_title_aliases

    for fix in LINK_AUDIT_URL_FIXES:
        problem_id = _problem_id_for_slug(conn, fix["slug"])
        if problem_id is None:
            continue
        for title in note_title_aliases(fix["slug"], fix["title"]):
            cur = conn.execute(
                "UPDATE research_notes SET source_url = ? "
                "WHERE problem_id = ? AND title = ? AND source_url = ?",
                (fix["new_url"], problem_id, title, fix["old_url"]),
            )
            updated += int(cur.rowcount or 0)

    world_bank_id = _problem_id_for_slug(conn, WORLD_BANK_SLUG)
    if world_bank_id is not None:
        cur = conn.execute(
            "UPDATE research_notes SET source_url = ? "
            "WHERE problem_id = ? AND title = ? AND source_url = ?",
            (WORLD_BANK_NEW_URL, world_bank_id, WORLD_BANK_NOTE_TITLE, WORLD_BANK_OLD_URL),
        )
        updated += int(cur.rowcount or 0)

    methane_id = _problem_id_for_slug(conn, ID30_SLUG)
    if methane_id is not None:
        now = utcnow()
        combined = conn.execute(
            "SELECT id FROM research_notes WHERE problem_id = ? AND title = ? AND source_url = ?",
            (methane_id, ID30_OLD_TITLE, ID30_OLD_URL),
        ).fetchone()
        texas_present = conn.execute(
            "SELECT 1 FROM research_notes WHERE problem_id = ? AND title = ?",
            (methane_id, ID30_TEXAS_NOTE["title"]),
        ).fetchone()
        if combined is not None:
            conn.execute(
                "UPDATE research_notes SET title = ?, content = ?, source_url = ?, updated_at = ? "
                "WHERE id = ? AND problem_id = ? AND title = ? AND source_url = ?",
                (ID30_TEXAS_NOTE["title"], ID30_TEXAS_NOTE["content"], ID30_TEXAS_NOTE["source_url"],
                 now, combined[0], methane_id, ID30_OLD_TITLE, ID30_OLD_URL),
            )
            updated += 1
            texas_present = True
        methanesat_present = conn.execute(
            "SELECT 1 FROM research_notes WHERE problem_id = ? AND title = ?",
            (methane_id, ID30_METHANESAT_NOTE["title"]),
        ).fetchone()
        if texas_present and not methanesat_present:
            _insert_note(conn, methane_id, ID30_METHANESAT_NOTE, now)
            updated += 1

    _set_meta(conn, LINK_AUDIT_KEY, "done")
    return [f"fixed {updated} catalog research-note links"] if updated else []


def seed_biosecurity_expansion(conn) -> list[str]:
    """Insert the five Biosecurity problems, notes, and media once, keyed by slug."""
    from .media import insert_seed_media
    from .seed_catalog_updates import (
        BIOSECURITY_EXPANSION_5,
        BIOSECURITY_SEED_KEY,
        biosecurity_description,
    )

    tables = _tables(conn)
    if "problems" not in tables or "research_notes" not in tables:
        return []
    if _meta(conn, BIOSECURITY_SEED_KEY) is not None:
        return []
    if not _catalog_ready_for_updates(conn):
        return []

    now = utcnow()
    inserted = 0
    notes_inserted = 0
    media_inserted = 0
    for problem in BIOSECURITY_EXPANSION_5:
        slug = problem["slug"]
        row = conn.execute("SELECT id FROM problems WHERE slug = ?", (slug,)).fetchone()
        if row is None:
            cur = conn.execute(
                "INSERT INTO problems (slug, title, description, domain, status, priority, stage, progress, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (slug, problem["title"], biosecurity_description(problem), problem["domain"],
                 problem["status"], problem["priority"], problem["stage"], int(problem["progress"]),
                 now, now),
            )
            problem_id = cur.lastrowid
            inserted += 1
        else:
            problem_id = row[0]
        existing_titles = {
            (r[0] or "").strip().lower()
            for r in conn.execute(
                "SELECT title FROM research_notes WHERE problem_id = ?", (problem_id,)
            ).fetchall()
        }
        existing_urls = {
            r[0]
            for r in conn.execute(
                "SELECT source_url FROM research_notes WHERE problem_id = ? AND source_url IS NOT NULL",
                (problem_id,),
            ).fetchall()
        }
        for note in problem.get("research_notes") or []:
            title = note["title"]
            source = note.get("source_url")
            if title.strip().lower() in existing_titles:
                continue
            if source and source in existing_urls:
                continue
            _insert_note(conn, problem_id, note, now)
            existing_titles.add(title.strip().lower())
            if source:
                existing_urls.add(source)
            notes_inserted += 1
        if "problem_media" in tables:
            media_inserted += insert_seed_media(conn, problem_id, problem, now)

    _set_meta(conn, BIOSECURITY_SEED_KEY, "done")
    if inserted or notes_inserted or media_inserted:
        return [
            f"seeded {inserted} Biosecurity problems, {notes_inserted} research notes, "
            f"and {media_inserted} media items"
        ]
    return []


def _note_present(conn, problem_id, title) -> bool:
    row = conn.execute(
        "SELECT 1 FROM research_notes WHERE problem_id = ? AND title = ?",
        (problem_id, title),
    ).fetchone()
    return row is not None


def seed_accepted_catalog_drafts(conn) -> list[str]:
    """Insert accepted revised-batch problems, bottleneck notes, and updates once.

    Matches existing problems by slug. New problems are inserted only when the
    slug is absent. Notes and media already present are left alone, so curator
    edits are never overwritten. Grants are omitted because the schema has no
    grants table. The marker is written only after the existing catalog is
    present, so an empty unseeded database does not skip this step later.
    """
    from .media import insert_seed_media
    from .seed_accepted_catalog import (
        ACCEPTED_CATALOG_SEED_KEY,
        EXISTING_BOTTLENECK_NOTES,
        EXISTING_PROBLEM_UPDATES,
        NEW_PROBLEMS,
        catalog_description,
    )

    tables = _tables(conn)
    if "problems" not in tables or "research_notes" not in tables:
        return []
    if _meta(conn, ACCEPTED_CATALOG_SEED_KEY) is not None:
        return []
    if not _catalog_ready_for_updates(conn):
        return []

    now = utcnow()
    inserted = 0
    notes_inserted = 0
    media_inserted = 0

    existing_slugs = {
        row[0] for row in conn.execute("SELECT slug FROM problems").fetchall() if row[0]
    }
    existing_titles = {
        row[0].strip().lower()
        for row in conn.execute("SELECT title FROM problems").fetchall()
        if row[0]
    }

    for problem in NEW_PROBLEMS:
        slug = problem["slug"]
        row = conn.execute("SELECT id FROM problems WHERE slug = ?", (slug,)).fetchone()
        if row is None:
            if problem["title"].strip().lower() in existing_titles:
                continue
            cur = conn.execute(
                "INSERT INTO problems (slug, title, description, domain, status, priority, stage, progress, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (slug, problem["title"], catalog_description(problem), problem["domain"],
                 problem["status"], problem["priority"], problem["stage"], int(problem["progress"]),
                 now, now),
            )
            problem_id = cur.lastrowid
            existing_slugs.add(slug)
            existing_titles.add(problem["title"].strip().lower())
            inserted += 1
        else:
            problem_id = row[0]
        for note in problem.get("research_notes") or []:
            if _note_present(conn, problem_id, note["title"]):
                continue
            _insert_note(conn, problem_id, note, now)
            notes_inserted += 1
        if "problem_media" in tables:
            media_inserted += insert_seed_media(conn, problem_id, problem, now)

    for note in list(EXISTING_BOTTLENECK_NOTES) + list(EXISTING_PROBLEM_UPDATES):
        problem_id = _problem_id_for_slug(conn, note["slug"])
        if problem_id is None:
            continue
        if _note_present(conn, problem_id, note["title"]):
            continue
        _insert_note(conn, problem_id, note, now)
        notes_inserted += 1

    _set_meta(conn, ACCEPTED_CATALOG_SEED_KEY, "done")
    if inserted or notes_inserted or media_inserted:
        return [
            f"seeded {inserted} accepted catalog problems, {notes_inserted} research notes, "
            f"and {media_inserted} media items"
        ]
    return []


def seed_accepted_catalog_drafts_v2(conn) -> list[str]:
    """Insert accepted batch 004/005/006-r2 problems, notes, media, and grants once.

    Matches existing problems by slug. New problems are inserted only when the
    slug is absent. Notes, media, and grants already present are left alone, so
    curator edits are never overwritten. Grants go into the separate grants
    table. The marker is written only after the existing catalog is present, so
    an empty unseeded database does not skip this step later.
    """
    from .media import insert_seed_media
    from .seed_accepted_catalog_v2 import (
        ACCEPTED_CATALOG_SEED_V2_KEY,
        EXISTING_BOTTLENECK_NOTES,
        EXISTING_PROBLEM_UPDATES,
        GRANTS,
        MEDIA_UPDATES,
        NEW_PROBLEMS,
        catalog_description,
    )

    tables = _tables(conn)
    if "problems" not in tables or "research_notes" not in tables:
        return []
    if _meta(conn, ACCEPTED_CATALOG_SEED_V2_KEY) is not None:
        return []
    if not _catalog_ready_for_updates(conn):
        return []

    now = utcnow()
    inserted = 0
    notes_inserted = 0
    media_inserted = 0
    grants_inserted = 0

    existing_titles = {
        row[0].strip().lower()
        for row in conn.execute("SELECT title FROM problems").fetchall()
        if row[0]
    }

    for problem in NEW_PROBLEMS:
        slug = problem["slug"]
        row = conn.execute("SELECT id FROM problems WHERE slug = ?", (slug,)).fetchone()
        if row is None:
            if problem["title"].strip().lower() in existing_titles:
                continue
            cur = conn.execute(
                "INSERT INTO problems (slug, title, description, domain, status, priority, stage, progress, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (slug, problem["title"], catalog_description(problem), problem["domain"],
                 problem["status"], problem["priority"], problem["stage"], int(problem["progress"]),
                 now, now),
            )
            problem_id = cur.lastrowid
            existing_titles.add(problem["title"].strip().lower())
            inserted += 1
        else:
            problem_id = row[0]
        for note in problem.get("research_notes") or []:
            if _note_present(conn, problem_id, note["title"]):
                continue
            _insert_note(conn, problem_id, note, now)
            notes_inserted += 1
        if "problem_media" in tables:
            media_inserted += insert_seed_media(conn, problem_id, problem, now)

    for note in list(EXISTING_BOTTLENECK_NOTES) + list(EXISTING_PROBLEM_UPDATES):
        problem_id = _problem_id_for_slug(conn, note["slug"])
        if problem_id is None:
            continue
        if _note_present(conn, problem_id, note["title"]):
            continue
        _insert_note(conn, problem_id, note, now)
        notes_inserted += 1

    if "problem_media" in tables:
        for item in MEDIA_UPDATES:
            problem_id = _problem_id_for_slug(conn, item["slug"])
            if problem_id is None:
                continue
            media_inserted += insert_seed_media(conn, problem_id, item, now)

    if "grants" in tables:
        for grant in GRANTS:
            cur = conn.execute(
                "INSERT OR IGNORE INTO grants (funder, grant_name, amount, deadline, who_can_apply, "
                "status, source_url, scope_note, catalog_ref, problem_slug, problem_title, domain, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    grant["funder"], grant["grant_name"], grant.get("amount"), grant.get("deadline"),
                    grant.get("who_can_apply"), grant.get("status"), grant.get("source_url"),
                    grant.get("scope_note"), grant.get("catalog_ref"), grant.get("slug"),
                    grant.get("problem_title"), grant.get("domain"), now,
                ),
            )
            grants_inserted += int(cur.rowcount or 0)

    _set_meta(conn, ACCEPTED_CATALOG_SEED_V2_KEY, "done")
    if inserted or notes_inserted or media_inserted or grants_inserted:
        return [
            f"seeded {inserted} accepted catalog problems, {notes_inserted} research notes, "
            f"{media_inserted} media items, and {grants_inserted} grants"
        ]
    return []


def seed_accepted_catalog_batch_007(conn) -> list[str]:
    """Insert the two owner-approved batch-007 problems, notes, and media once.

    Matches existing problems by slug. New problems are inserted only when the
    slug is absent. Notes and media already present are left alone, so curator
    edits are never overwritten. The stored description is the bundle
    description only. Grants are omitted. Note timestamps decrease in bundle
    order so the existing newest-first sort still shows the bundle sequence.
    An earlier r2 seed is refreshed to r3 when the stored copy still matches
    the r2 wording. A later copy pass refreshes stored r3 bottleneck titles
    and the first dementia tau explanation when those rows still match r3.
    The marker is written only after the existing catalog is present, so an
    empty unseeded database does not skip this step later.
    """
    from datetime import datetime, timedelta, timezone

    from .media import insert_seed_media
    from .seed_accepted_catalog_batch_007 import (
        ACCEPTED_CATALOG_BATCH_007_COPY_KEY,
        ACCEPTED_CATALOG_BATCH_007_KEY,
        ACCEPTED_CATALOG_BATCH_007_R3_KEY,
        NEW_PROBLEMS,
        R2_PREVIOUS,
        R3_PREVIOUS,
        catalog_description,
    )

    tables = _tables(conn)
    if "problems" not in tables or "research_notes" not in tables:
        return []
    if _meta(conn, ACCEPTED_CATALOG_BATCH_007_COPY_KEY) is not None:
        return []
    if not _catalog_ready_for_updates(conn):
        return []

    inserted = 0
    notes_inserted = 0
    media_inserted = 0
    refreshed = 0

    existing_titles = {
        row[0].strip().lower()
        for row in conn.execute("SELECT title FROM problems").fetchall()
        if row[0]
    }

    # Keep these pages behind the existing catalog in related-problem lists,
    # which sort by priority, then updated_at DESC, then id DESC. Note times
    # still decrease in bundle order so the newest-first note sort is unchanged.
    oldest = conn.execute("SELECT MIN(updated_at) AS oldest FROM problems").fetchone()
    oldest_raw = oldest[0] if oldest is not None else None
    if hasattr(oldest_raw, "strftime"):
        oldest_dt = oldest_raw
        if oldest_dt.tzinfo is None:
            oldest_dt = oldest_dt.replace(tzinfo=timezone.utc)
    else:
        oldest_text = str(oldest_raw or "")[:19]
        try:
            oldest_dt = datetime.strptime(oldest_text, "%Y-%m-%dT%H:%M:%S").replace(
                tzinfo=timezone.utc
            )
        except ValueError:
            oldest_dt = datetime.now(timezone.utc)
    stamp_base = oldest_dt - timedelta(days=1)
    problem_stamp = stamp_base.strftime("%Y-%m-%dT%H:%M:%SZ")
    previous_by_slug = {item["slug"]: item for item in R2_PREVIOUS}
    r3_by_slug = {item["slug"]: item for item in R3_PREVIOUS}

    for problem in NEW_PROBLEMS:
        slug = problem["slug"]
        row = conn.execute(
            "SELECT id, description FROM problems WHERE slug = ?", (slug,)
        ).fetchone()
        previous = previous_by_slug.get(slug) or {}
        if row is None:
            if problem["title"].strip().lower() in existing_titles:
                continue
            cur = conn.execute(
                "INSERT INTO problems (slug, title, description, domain, status, priority, stage, progress, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (slug, problem["title"], catalog_description(problem), problem["domain"],
                 problem["status"], problem["priority"], problem["stage"], int(problem["progress"]),
                 problem_stamp, problem_stamp),
            )
            problem_id = cur.lastrowid
            existing_titles.add(problem["title"].strip().lower())
            inserted += 1
        else:
            problem_id = row[0]
            stored_description = row[1] if not hasattr(row, "keys") else row["description"]
            if stored_description == previous.get("description"):
                conn.execute(
                    "UPDATE problems SET description = ? WHERE id = ?",
                    (catalog_description(problem), problem_id),
                )
                refreshed += 1
        refreshed += _refresh_batch_007_r3_copy(
            conn, problem_id, problem, r3_by_slug.get(slug) or {}
        )
        notes = problem.get("research_notes") or []
        previous_notes = previous.get("research_notes") or []
        for index, note in enumerate(notes):
            old_note = previous_notes[index] if index < len(previous_notes) else None
            if old_note and not _note_present(conn, problem_id, note["title"]):
                old_row = conn.execute(
                    "SELECT id, content, source_url, author FROM research_notes "
                    "WHERE problem_id = ? AND title = ?",
                    (problem_id, old_note["title"]),
                ).fetchone()
                if old_row is not None:
                    old_content = old_row[1] if not hasattr(old_row, "keys") else old_row["content"]
                    old_source = old_row[2] if not hasattr(old_row, "keys") else old_row["source_url"]
                    old_author = old_row[3] if not hasattr(old_row, "keys") else old_row["author"]
                    old_id = old_row[0] if not hasattr(old_row, "keys") else old_row["id"]
                    if (
                        old_content == old_note.get("content")
                        and (old_source or None) == (old_note.get("source_url") or None)
                        and (old_author or None) == (old_note.get("author") or None)
                    ):
                        conn.execute(
                            "UPDATE research_notes SET title = ?, note_type = ?, content = ?, "
                            "source_url = ?, author = ? WHERE id = ?",
                            (
                                note["title"],
                                note["note_type"],
                                note["content"],
                                note.get("source_url"),
                                note.get("author"),
                                old_id,
                            ),
                        )
                        refreshed += 1
                        continue
            if _note_present(conn, problem_id, note["title"]):
                continue
            stamped = (stamp_base - timedelta(seconds=index)).strftime("%Y-%m-%dT%H:%M:%SZ")
            _insert_note(conn, problem_id, note, stamped)
            notes_inserted += 1
        if "problem_media" in tables:
            media_inserted += insert_seed_media(conn, problem_id, problem, problem_stamp)
            previous_media = previous.get("media") or []
            for media, old_media in zip(problem.get("media") or [], previous_media):
                stored = conn.execute(
                    "SELECT id, caption FROM problem_media WHERE problem_id = ? AND url = ?",
                    (problem_id, media["url"]),
                ).fetchone()
                if stored is None:
                    continue
                stored_caption = stored[1] if not hasattr(stored, "keys") else stored["caption"]
                stored_id = stored[0] if not hasattr(stored, "keys") else stored["id"]
                if stored_caption == old_media.get("caption") and stored_caption != media["caption"]:
                    conn.execute(
                        "UPDATE problem_media SET caption = ? WHERE id = ?",
                        (media["caption"], stored_id),
                    )
                    refreshed += 1
        if "open_calls" in tables:
            refreshed += _refresh_batch_007_open_questions(conn, problem_id, problem, previous)

    _set_meta(conn, ACCEPTED_CATALOG_BATCH_007_KEY, "done")
    _set_meta(conn, ACCEPTED_CATALOG_BATCH_007_R3_KEY, "done")
    _set_meta(conn, ACCEPTED_CATALOG_BATCH_007_COPY_KEY, "done")
    if inserted or notes_inserted or media_inserted or refreshed:
        return [
            f"seeded {inserted} accepted catalog problems, {notes_inserted} research notes, "
            f"and {media_inserted} media items"
        ]
    return []


def _obesity_note_stamp(index: int) -> str:
    from datetime import datetime, timedelta, timezone

    base = datetime(2027, 1, 2, 11, 59, 59, tzinfo=timezone.utc)
    return (base - timedelta(seconds=index)).strftime("%Y-%m-%dT%H:%M:%SZ")


def seed_accepted_catalog_obesity_glp1(conn) -> list[str]:
    """Insert the obesity / GLP-1 catalog problem, notes, and image once.

    Matches existing problems by slug. The problem is inserted only when the
    slug is absent. Notes already present are left alone, so curator edits are
    never overwritten. The stored description is the bundle description plus
    the existing-work paragraph. Grants are omitted. The problem date is
    2027-01-02. Note timestamps decrease in bundle order so the existing
    newest-first sort still shows the bundle sequence. A later marker adds the
    catalog image and the 2027-01-02 date on databases that already stored the
    first seed. The markers are written only after the existing catalog is
    present, so an empty unseeded database does not skip this step later.
    """
    from .media import insert_seed_media
    from .seed_accepted_catalog_obesity_glp1 import (
        ACCEPTED_CATALOG_OBESITY_GLP1_KEY,
        ACCEPTED_CATALOG_OBESITY_GLP1_V2_KEY,
        NEW_PROBLEMS,
        PROBLEM_STAMP,
        catalog_description,
    )

    tables = _tables(conn)
    if "problems" not in tables or "research_notes" not in tables:
        return []
    if not _catalog_ready_for_updates(conn):
        return []

    inserted = 0
    notes_inserted = 0
    media_inserted = 0
    dates_updated = 0
    first_done = _meta(conn, ACCEPTED_CATALOG_OBESITY_GLP1_KEY) is not None
    second_done = _meta(conn, ACCEPTED_CATALOG_OBESITY_GLP1_V2_KEY) is not None
    if first_done and second_done:
        return []

    existing_titles = {
        row[0].strip().lower()
        for row in conn.execute("SELECT title FROM problems").fetchall()
        if row[0]
    }

    for problem in NEW_PROBLEMS:
        slug = problem["slug"]
        row = conn.execute(
            "SELECT id FROM problems WHERE slug = ?", (slug,)
        ).fetchone()
        if row is None:
            if first_done:
                continue
            if problem["title"].strip().lower() in existing_titles:
                continue
            cur = conn.execute(
                "INSERT INTO problems (slug, title, description, domain, status, priority, stage, progress, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (slug, problem["title"], catalog_description(problem), problem["domain"],
                 problem["status"], problem["priority"], problem["stage"], int(problem["progress"]),
                 PROBLEM_STAMP, PROBLEM_STAMP),
            )
            problem_id = cur.lastrowid
            existing_titles.add(problem["title"].strip().lower())
            inserted += 1
        else:
            problem_id = row[0]
        if not first_done:
            notes = problem.get("research_notes") or []
            for index, note in enumerate(notes):
                if _note_present(conn, problem_id, note["title"]):
                    continue
                _insert_note(conn, problem_id, note, _obesity_note_stamp(index))
                notes_inserted += 1
        if "problem_media" in tables and not second_done:
            media_inserted += insert_seed_media(conn, problem_id, problem, PROBLEM_STAMP)
        if not second_done:
            dates_updated += _stamp_obesity_glp1_dates(conn, problem_id)

    if not first_done:
        _set_meta(conn, ACCEPTED_CATALOG_OBESITY_GLP1_KEY, "done")
    _set_meta(conn, ACCEPTED_CATALOG_OBESITY_GLP1_V2_KEY, "done")
    if inserted or notes_inserted or media_inserted or dates_updated:
        return [
            f"seeded {inserted} accepted catalog problems, {notes_inserted} research notes, "
            f"and {media_inserted} media items"
        ]
    return []


def _stamp_obesity_glp1_dates(conn, problem_id) -> int:
    """Move this problem and its notes onto 2027-01-02 when they still carry the first seed date."""
    from .seed_accepted_catalog_obesity_glp1 import PROBLEM_STAMP

    updated = 0
    row = conn.execute(
        "SELECT created_at, updated_at FROM problems WHERE id = ?", (problem_id,)
    ).fetchone()
    if row is not None:
        created = row[0] if not hasattr(row, "keys") else row["created_at"]
        changed = row[1] if not hasattr(row, "keys") else row["updated_at"]
        if str(created or "").startswith("2026-12-31") or str(changed or "").startswith("2026-12-31"):
            conn.execute(
                "UPDATE problems SET created_at = ?, updated_at = ? WHERE id = ?",
                (PROBLEM_STAMP, PROBLEM_STAMP, problem_id),
            )
            updated += 1
    notes = conn.execute(
        "SELECT id, created_at, updated_at FROM research_notes WHERE problem_id = ? "
        "ORDER BY created_at DESC, id DESC",
        (problem_id,),
    ).fetchall()
    for index, note in enumerate(notes):
        created = note[1] if not hasattr(note, "keys") else note["created_at"]
        changed = note[2] if not hasattr(note, "keys") else note["updated_at"]
        if not (
            str(created or "").startswith("2026-12-31")
            or str(changed or "").startswith("2026-12-31")
        ):
            continue
        stamp = _obesity_note_stamp(index)
        note_id = note[0] if not hasattr(note, "keys") else note["id"]
        conn.execute(
            "UPDATE research_notes SET created_at = ?, updated_at = ? WHERE id = ?",
            (stamp, stamp, note_id),
        )
        updated += 1
    return updated


def _cancer_vaccines_note_stamp(index: int) -> str:
    from datetime import datetime, timedelta, timezone

    base = datetime(2027, 1, 2, 11, 59, 59, tzinfo=timezone.utc)
    return (base - timedelta(seconds=index)).strftime("%Y-%m-%dT%H:%M:%SZ")


def seed_accepted_catalog_cancer_vaccines(conn) -> list[str]:
    """Insert the personalized cancer vaccines catalog problem, notes, and image once.

    Matches existing problems by slug. The problem is inserted only when the
    slug is absent. Notes already present are left alone, so curator edits are
    never overwritten. The stored description is the bundle description plus
    the existing-work paragraph. Grants and the Who's investing block are
    omitted. The problem and its notes are dated 2027-01-02. Note timestamps
    decrease in bundle order so the existing newest-first sort still shows the
    bundle sequence. The marker is written only after the existing catalog is
    present, so an empty unseeded database does not skip this step later.
    """
    from .media import insert_seed_media
    from .seed_accepted_catalog_cancer_vaccines import (
        ACCEPTED_CATALOG_CANCER_VACCINES_KEY,
        NEW_PROBLEMS,
        PROBLEM_STAMP,
        catalog_description,
    )

    tables = _tables(conn)
    if "problems" not in tables or "research_notes" not in tables:
        return []
    if not _catalog_ready_for_updates(conn):
        return []
    if _meta(conn, ACCEPTED_CATALOG_CANCER_VACCINES_KEY) is not None:
        return []

    inserted = 0
    notes_inserted = 0
    media_inserted = 0
    existing_titles = {
        row[0].strip().lower()
        for row in conn.execute("SELECT title FROM problems").fetchall()
        if row[0]
    }

    for problem in NEW_PROBLEMS:
        slug = problem["slug"]
        row = conn.execute(
            "SELECT id FROM problems WHERE slug = ?", (slug,)
        ).fetchone()
        if row is None:
            if problem["title"].strip().lower() in existing_titles:
                continue
            cur = conn.execute(
                "INSERT INTO problems (slug, title, description, domain, status, priority, stage, progress, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (slug, problem["title"], catalog_description(problem), problem["domain"],
                 problem["status"], problem["priority"], problem["stage"], int(problem["progress"]),
                 PROBLEM_STAMP, PROBLEM_STAMP),
            )
            problem_id = cur.lastrowid
            existing_titles.add(problem["title"].strip().lower())
            inserted += 1
        else:
            problem_id = row[0]
        notes = problem.get("research_notes") or []
        for index, note in enumerate(notes):
            if _note_present(conn, problem_id, note["title"]):
                continue
            _insert_note(conn, problem_id, note, _cancer_vaccines_note_stamp(index))
            notes_inserted += 1
        if "problem_media" in tables:
            media_inserted += insert_seed_media(conn, problem_id, problem, PROBLEM_STAMP)

    _set_meta(conn, ACCEPTED_CATALOG_CANCER_VACCINES_KEY, "done")
    if inserted or notes_inserted or media_inserted:
        return [
            f"seeded {inserted} accepted catalog problems, {notes_inserted} research notes, "
            f"and {media_inserted} media items"
        ]
    return []


def _refresh_batch_007_r3_copy(conn, problem_id, problem, previous) -> int:
    """Replace stored r3 note titles and the tau explanation when still unchanged."""
    updated = 0
    current_notes = problem.get("research_notes") or []
    previous_notes = previous.get("research_notes") or []
    for note, old_note in zip(current_notes, previous_notes):
        if note["title"] == old_note.get("title") and note["content"] == old_note.get("content"):
            continue
        old_row = conn.execute(
            "SELECT id, content, source_url, author FROM research_notes "
            "WHERE problem_id = ? AND title = ?",
            (problem_id, old_note["title"]),
        ).fetchone()
        if old_row is None:
            continue
        old_content = old_row[1] if not hasattr(old_row, "keys") else old_row["content"]
        old_source = old_row[2] if not hasattr(old_row, "keys") else old_row["source_url"]
        old_author = old_row[3] if not hasattr(old_row, "keys") else old_row["author"]
        old_id = old_row[0] if not hasattr(old_row, "keys") else old_row["id"]
        if (
            old_content == old_note.get("content")
            and (old_source or None) == (old_note.get("source_url") or None)
            and (old_author or None) == (old_note.get("author") or None)
        ):
            conn.execute(
                "UPDATE research_notes SET title = ?, content = ? WHERE id = ?",
                (note["title"], note["content"], old_id),
            )
            updated += 1
    return updated


def _refresh_batch_007_open_questions(conn, problem_id, problem, previous) -> int:
    """Replace the earlier agent-written questions when they are still unchanged."""
    old_titles = list(previous.get("open_questions") or [])
    new_questions = problem.get("open_questions") or []
    if not old_titles or not new_questions:
        return 0
    rows = conn.execute(
        "SELECT id, title, brief_hint, status, claimed_by_user_id, linked_thread_id "
        "FROM open_calls WHERE problem_id = ? ORDER BY id",
        (problem_id,),
    ).fetchall()
    if not rows:
        return 0
    titles = [
        (row[1] if not hasattr(row, "keys") else row["title"])
        for row in rows
    ]
    if titles == [item["question"] for item in new_questions] or titles != old_titles:
        return 0
    updated = 0
    for row, question in zip(rows, new_questions):
        status = row[3] if not hasattr(row, "keys") else row["status"]
        claimed = row[4] if not hasattr(row, "keys") else row["claimed_by_user_id"]
        linked = row[5] if not hasattr(row, "keys") else row["linked_thread_id"]
        if status != "open" or claimed or linked:
            return updated
        row_id = row[0] if not hasattr(row, "keys") else row["id"]
        conn.execute(
            "UPDATE open_calls SET title = ?, brief_hint = ? WHERE id = ?",
            (question["question"], "", row_id),
        )
        updated += 1
    return updated

def seed_researcher_existing_work(conn) -> list[str]:
    """Insert verified Existing Work notes for housing and AMR once, by slug.

    Live databases already have earlier catalog markers, so this step has its
    own ``schema_meta`` key. A note is skipped when the same title or source
    URL is already on that problem. The marker is written only after both
    target problems exist, so an empty unseeded database does not skip later.
    """
    from .seed_researcher_notes import (
        HOUSING_SLUG,
        PLESS_NOTE_CONTENT,
        PLESS_NOTE_CONTENT_V1,
        PLESS_NOTE_TITLE,
        RESEARCHER_EXISTING_WORK_NOTES,
        RESEARCHER_NOTES_SEED_KEY,
    )

    tables = _tables(conn)
    if "problems" not in tables or "research_notes" not in tables:
        return []
    if not _catalog_ready_for_updates(conn):
        return []

    actions: list[str] = []
    housing_id = _problem_id_for_slug(conn, HOUSING_SLUG)
    if housing_id is not None:
        # Batch 3 rewrites this summary after the V1 refresh. A later refresh
        # must write the rewritten summary, because the batch 3 marker is
        # already set and the copy pass will not run again.
        refreshed = PLESS_NOTE_CONTENT
        if _meta(conn, "copy_plain_language_b3") is not None:
            from .copy_plain_language import _load_rewrites_b3

            for item in _load_rewrites_b3()["problems"]:
                if item["slug"] != HOUSING_SLUG:
                    continue
                for note in item["notes"]:
                    if (
                        note["old_title"] == PLESS_NOTE_TITLE
                        and note["old_content"] == PLESS_NOTE_CONTENT
                    ):
                        refreshed = note["new_content"]
        updated = conn.execute(
            "UPDATE research_notes SET content = ?, updated_at = ? "
            "WHERE problem_id = ? AND title = ? AND content = ?",
            (refreshed, utcnow(), housing_id, PLESS_NOTE_TITLE, PLESS_NOTE_CONTENT_V1),
        )
        if updated.rowcount:
            actions.append("updated the ACEEE modular housing note summary")

    if _meta(conn, RESEARCHER_NOTES_SEED_KEY) is not None:
        return actions

    now = utcnow()
    notes_inserted = 0
    found_slugs = set()
    for note in RESEARCHER_EXISTING_WORK_NOTES:
        problem_id = _problem_id_for_slug(conn, note["slug"])
        if problem_id is None:
            continue
        found_slugs.add(note["slug"])
        if _note_present(conn, problem_id, note["title"]):
            continue
        source = note.get("source_url")
        if source:
            existing_url = conn.execute(
                "SELECT 1 FROM research_notes WHERE problem_id = ? AND source_url = ?",
                (problem_id, source),
            ).fetchone()
            if existing_url is not None:
                continue
        _insert_note(conn, problem_id, note, now)
        notes_inserted += 1

    expected = {note["slug"] for note in RESEARCHER_EXISTING_WORK_NOTES}
    if found_slugs == expected:
        _set_meta(conn, RESEARCHER_NOTES_SEED_KEY, "done")
    if notes_inserted:
        actions.append(f"seeded {notes_inserted} researcher existing-work notes")
    return actions


def seed_community(conn) -> list[str]:
    """Seed starter users, threads, comments and upvotes once (tracked in schema_meta)."""
    from werkzeug.security import generate_password_hash

    from .seed_data import SAMPLE_PASSWORD, SAMPLE_THREADS, SAMPLE_USERS

    if _meta(conn, "seed_community_v1") is not None:
        return []
    actions = []
    now = utcnow()
    users: dict[str, int] = {}
    for u in SAMPLE_USERS:
        row = conn.execute("SELECT id FROM users WHERE handle = ?", (u["handle"],)).fetchone()
        if row is None:
            cur = conn.execute(
                "INSERT INTO users (email, handle, display_name, password_hash, role_type, affiliation, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (u["email"], u["handle"], u["display_name"], generate_password_hash(SAMPLE_PASSWORD),
                 u["role_type"], u.get("affiliation"), now, now),
            )
            users[u["handle"]] = cur.lastrowid
        else:
            users[u["handle"]] = row[0]

    problems = {r["title"].strip().lower(): r["id"] for r in conn.execute("SELECT id, title FROM problems")}
    n_threads = n_comments = 0
    for t in SAMPLE_THREADS:
        pid = problems.get(t["problem"].lower())
        if pid is None:
            continue
        if conn.execute("SELECT 1 FROM threads WHERE problem_id = ? AND title = ?", (pid, t["title"])).fetchone():
            continue
        cur = conn.execute(
            "INSERT INTO threads (problem_id, user_id, thread_type, title, body, source_url, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (pid, users[t["author"]], t["type"], t["title"], t["body"], t.get("source_url"), now, now),
        )
        tid = cur.lastrowid
        n_threads += 1
        for c in t.get("comments", []):
            conn.execute(
                "INSERT INTO comments (thread_id, user_id, body, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                (tid, users[c["author"]], c["body"], now, now),
            )
            n_comments += 1
        for voter in t.get("upvotes", []):
            conn.execute(
                "INSERT OR IGNORE INTO reactions (user_id, target_type, target_id, reaction_type, created_at) "
                "VALUES (?, 'thread', ?, 'upvote', ?)",
                (users[voter], tid, now),
            )
        conn.execute(
            "UPDATE threads SET comment_count = (SELECT COUNT(*) FROM comments WHERE thread_id = ? AND deleted_at IS NULL), "
            "score = (SELECT COUNT(*) FROM reactions WHERE target_type = 'thread' AND target_id = ? AND reaction_type = 'upvote') "
            "WHERE id = ?",
            (tid, tid, tid),
        )
    _set_meta(conn, "seed_community_v1", "done")
    actions.append(f"seeded community ({len(SAMPLE_USERS)} users, {n_threads} threads, {n_comments} comments)")
    return actions


def seed_open_calls(conn) -> list[str]:
    """Seed 2-3 "notes we'd like written" prompts for every problem that has none.

    Idempotent and non-destructive: a problem is seeded only when it has zero
    rows in ``open_calls``, so re-running ``init_db()`` never duplicates prompts
    and never touches calls that contributors have claimed or answered. Problems
    added later (for example by a curator) get prompts on the next startup.
    """
    from .open_calls_seed import OPEN_CALL_PROMPTS, fallback_prompts

    tables = _tables(conn)
    if "open_calls" not in tables or "problems" not in tables:
        return []
    rows = conn.execute(
        "SELECT p.id, p.slug, p.title, p.domain FROM problems p "
        "WHERE NOT EXISTS (SELECT 1 FROM open_calls oc WHERE oc.problem_id = p.id) "
        "ORDER BY p.id"
    ).fetchall()
    if not rows:
        return []
    now = utcnow()
    inserted = 0
    for row in rows:
        prompts = OPEN_CALL_PROMPTS.get(row["slug"] or "") or fallback_prompts(row["title"], row["domain"])
        for title, hint, _thread_type in prompts[:3]:
            conn.execute(
                "INSERT INTO open_calls (problem_id, title, brief_hint, status, created_at) "
                "VALUES (?, ?, ?, 'open', ?)",
                (row["id"], title, hint, now),
            )
            inserted += 1
    return [f"seeded {inserted} open calls across {len(rows)} problems"]


def _init_sqlite(path: str, seed_samples: bool, seed_demo_users: bool) -> str:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = connect_sqlite(path)
    try:
        actions = migrate_sqlite(conn)
        if seed_samples:
            actions += seed(conn, seed_demo_users=seed_demo_users)
            # Seeded problems are inserted after migrate(), so run the idempotent
            # backfill again to fill slug, stage and progress on a fresh database.
            actions += migrate_sqlite(conn)
        # Run even when sample seeding is off so a live DB with original
        # Wikimedia URLs is still rewritten on startup.
        actions += optimize_wikimedia_thumbs(conn)
        actions += fix_catalog_media_and_notes(conn)
        actions += backfill_missing_problem_media(conn)
        actions += fix_catalog_link_audit(conn)
        actions += seed_biosecurity_expansion(conn)
        actions += seed_accepted_catalog_drafts(conn)
        actions += seed_accepted_catalog_drafts_v2(conn)
        actions += seed_accepted_catalog_batch_007(conn)
        actions += seed_accepted_catalog_obesity_glp1(conn)
        actions += seed_accepted_catalog_cancer_vaccines(conn)
        actions += seed_open_calls(conn)
        from .content_review import apply_content_review_fixes
        actions += apply_content_review_fixes(conn)
        from .copy_findings import apply_copy_findings
        actions += apply_copy_findings(conn)
        actions += seed_researcher_existing_work(conn)
        from .copy_plain_language import apply_copy_plain_language
        actions += apply_copy_plain_language(conn)
        from .page_improvements import apply_page_improvements
        actions += apply_page_improvements(conn)
        from .mustfix_copy import apply_mustfix_copy
        actions += apply_mustfix_copy(conn)
        from .open_roles import seed_open_roles_pilot
        actions += seed_open_roles_pilot(conn)
        from .findings import load_findings
        actions += load_findings(conn)
        conn.commit()
    finally:
        conn.close()
    return ", ".join(actions) if actions else "no changes"


def _init_postgres(url: str, seed_samples: bool, seed_demo_users: bool) -> str:
    url = guard_preview_database_target(url)
    if not is_postgres_url(url):
        return _init_sqlite(url, seed_samples, seed_demo_users)
    conn = connect_postgres(url)
    try:
        # Session-level work happens inside one transaction so the advisory lock
        # is held until schema + seed complete. Concurrent serverless cold starts
        # wait here instead of racing CREATE TABLE / INSERT.
        conn.execute("SELECT pg_advisory_xact_lock(?)", (PG_INIT_LOCK_KEY,))
        actions = migrate_postgres(conn)
        if seed_samples:
            actions += seed(conn, seed_demo_users=seed_demo_users, commit=False)
            actions += migrate_postgres(conn)
        actions += optimize_wikimedia_thumbs(conn)
        actions += fix_catalog_media_and_notes(conn)
        actions += backfill_missing_problem_media(conn)
        actions += fix_catalog_link_audit(conn)
        actions += seed_biosecurity_expansion(conn)
        actions += seed_accepted_catalog_drafts(conn)
        actions += seed_accepted_catalog_drafts_v2(conn)
        actions += seed_accepted_catalog_batch_007(conn)
        actions += seed_accepted_catalog_obesity_glp1(conn)
        actions += seed_accepted_catalog_cancer_vaccines(conn)
        actions += seed_open_calls(conn)
        from .content_review import apply_content_review_fixes
        actions += apply_content_review_fixes(conn)
        from .copy_findings import apply_copy_findings
        actions += apply_copy_findings(conn)
        actions += seed_researcher_existing_work(conn)
        from .copy_plain_language import apply_copy_plain_language
        actions += apply_copy_plain_language(conn)
        from .page_improvements import apply_page_improvements
        actions += apply_page_improvements(conn)
        from .mustfix_copy import apply_mustfix_copy
        actions += apply_mustfix_copy(conn)
        from .open_roles import seed_open_roles_pilot
        actions += seed_open_roles_pilot(conn)
        from .findings import load_findings
        actions += load_findings(conn)
        conn.commit()
        return ", ".join(actions) if actions else "no changes"
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(path: str | None = None, seed_samples: bool | None = None,
            seed_demo_users: bool | None = None) -> str:
    path = guard_preview_database_target(path or current_app.config["DATABASE"])
    if seed_samples is None:
        seed_samples = current_app.config.get("SEED_SAMPLE_DATA", True)
    if seed_demo_users is None:
        seed_demo_users = current_app.config.get("SEED_DEMO_USERS", True)
    if is_postgres_url(path):
        return _init_postgres(path, seed_samples, seed_demo_users)
    return _init_sqlite(path, seed_samples, seed_demo_users)
