"""Identities table, nullable-password users, and role vocabulary migration.

The users table CHECK constraint cannot be altered in place on SQLite, so an
existing database rebuilds ``users`` while copying every row. Role values
``curious`` and ``journalist`` become ``just_following``. The migration is
idempotent and records affected handles in logs and schema_meta.
"""
from __future__ import annotations

import logging

log = logging.getLogger("hpl.social_schema")

ROLE_MIGRATION_KEY = "role_types_v2"
IDENTITIES_KEY = "identities_v1"

USERS_SQLITE = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    email         TEXT NOT NULL UNIQUE COLLATE NOCASE,
    handle        TEXT NOT NULL UNIQUE COLLATE NOCASE,
    display_name  TEXT NOT NULL,
    password_hash TEXT NOT NULL DEFAULT '',
    role_type     TEXT NOT NULL DEFAULT ''
                  CHECK (role_type IN ('', 'researcher', 'builder', 'funder', 'practitioner', 'just_following')),
    affiliation   TEXT,
    role_prompted INTEGER NOT NULL DEFAULT 0,
    created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
)
"""

USERS_POSTGRES = """
CREATE TABLE IF NOT EXISTS users (
    id            SERIAL PRIMARY KEY,
    email         TEXT NOT NULL,
    handle        TEXT NOT NULL,
    display_name  TEXT NOT NULL,
    password_hash TEXT NOT NULL DEFAULT '',
    role_type     TEXT NOT NULL DEFAULT ''
                  CHECK (role_type IN ('', 'researcher', 'builder', 'funder', 'practitioner', 'just_following')),
    affiliation   TEXT,
    role_prompted INTEGER NOT NULL DEFAULT 0,
    created_at    TEXT NOT NULL,
    updated_at    TEXT NOT NULL
)
"""

IDENTITIES_SQLITE = """
CREATE TABLE IF NOT EXISTS identities (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id           INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    provider          TEXT NOT NULL,
    provider_user_id  TEXT NOT NULL,
    email             TEXT,
    created_at        TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    UNIQUE (provider, provider_user_id)
)
"""

IDENTITIES_POSTGRES = """
CREATE TABLE IF NOT EXISTS identities (
    id                SERIAL PRIMARY KEY,
    user_id           INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    provider          TEXT NOT NULL,
    provider_user_id  TEXT NOT NULL,
    email             TEXT,
    created_at        TEXT NOT NULL,
    UNIQUE (provider, provider_user_id)
)
"""

IDENTITY_INDEXES = (
    "CREATE INDEX IF NOT EXISTS idx_identities_user ON identities(user_id)",
    "CREATE UNIQUE INDEX IF NOT EXISTS idx_identities_provider_uid ON identities(provider, provider_user_id)",
)


def _is_postgres(conn) -> bool:
    from .db import _is_postgres as is_pg

    return is_pg(conn)


def _tables(conn) -> set[str]:
    from .db import _tables as tables

    return tables(conn)


def _columns(conn, table: str) -> set[str]:
    from .db import _columns as columns

    return columns(conn, table)


def _meta(conn, key):
    from .db import _meta as meta

    return meta(conn, key)


def _set_meta(conn, key, value):
    from .db import _set_meta as set_meta

    set_meta(conn, key, value)


def _users_sql(conn) -> str:
    if "users" not in _tables(conn):
        return ""
    if _is_postgres(conn):
        row = conn.execute(
            "SELECT pg_get_constraintdef(oid) FROM pg_constraint "
            "WHERE conrelid = 'users'::regclass AND contype = 'c'"
        ).fetchall()
        return " ".join(str(r[0]) for r in row)
    row = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'users'"
    ).fetchone()
    return (row[0] if row else "") or ""


def _needs_users_rebuild(conn) -> bool:
    sql = _users_sql(conn).lower()
    if not sql:
        return False
    if "practitioner" in sql and "just_following" in sql and "curious" not in sql:
        return False
    return True


def _add_column(conn, table: str, column: str, definition: str) -> bool:
    if column in _columns(conn, table):
        return False
    postgres = _is_postgres(conn)
    try:
        if postgres:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {column} {definition}")
        else:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
    except Exception as exc:
        message = str(exc).lower()
        if postgres or ("duplicate column" not in message and "already exists" not in message):
            raise
        return False
    return True


def _rebuild_sqlite_users(conn) -> None:
    conn.execute("PRAGMA foreign_keys = OFF")
    conn.execute("DROP TABLE IF EXISTS users_new_social")
    conn.execute(USERS_SQLITE.replace("CREATE TABLE IF NOT EXISTS users", "CREATE TABLE users_new_social"))
    old_cols = _columns(conn, "users")
    prompted_expr = "COALESCE(role_prompted, 1)" if "role_prompted" in old_cols else "1"
    conn.execute(
        f"""
        INSERT INTO users_new_social (
            id, email, handle, display_name, password_hash, role_type,
            affiliation, role_prompted, created_at, updated_at
        )
        SELECT
            id, email, handle, display_name, COALESCE(password_hash, ''),
            CASE
                WHEN role_type IN ('curious', 'journalist') THEN 'just_following'
                WHEN role_type IN ('researcher', 'builder', 'funder', 'practitioner', 'just_following') THEN role_type
                ELSE ''
            END,
            affiliation, {prompted_expr}, created_at, updated_at
        FROM users
        """
    )
    conn.execute("DROP TABLE users")
    conn.execute("ALTER TABLE users_new_social RENAME TO users")
    conn.execute("PRAGMA foreign_keys = ON")


def _migrate_postgres_users(conn) -> None:
    conn.execute("ALTER TABLE users DROP CONSTRAINT IF EXISTS users_role_type_check")
    conn.execute("ALTER TABLE users ALTER COLUMN password_hash SET DEFAULT ''")
    conn.execute("ALTER TABLE users ALTER COLUMN role_type SET DEFAULT ''")
    _add_column(conn, "users", "role_prompted", "INTEGER NOT NULL DEFAULT 0")
    conn.execute(
        "UPDATE users SET role_type = 'just_following' WHERE role_type IN ('curious', 'journalist')"
    )
    conn.execute(
        "UPDATE users SET role_type = '' WHERE role_type NOT IN "
        "('', 'researcher', 'builder', 'funder', 'practitioner', 'just_following')"
    )
    conn.execute(
        "ALTER TABLE users ADD CONSTRAINT users_role_type_check "
        "CHECK (role_type IN ('', 'researcher', 'builder', 'funder', 'practitioner', 'just_following'))"
    )


def _map_legacy_roles(conn) -> list[str]:
    rows = conn.execute(
        "SELECT handle FROM users WHERE role_type IN ('curious', 'journalist') ORDER BY handle"
    ).fetchall()
    handles = [r[0] for r in rows]
    if handles:
        conn.execute(
            "UPDATE users SET role_type = 'just_following' WHERE role_type IN ('curious', 'journalist')"
        )
    return handles


def migrate_social_auth(conn) -> list[str]:
    """Create identities, widen roles, and map curious/journalist. Idempotent."""
    actions: list[str] = []
    postgres = _is_postgres(conn)
    tables = _tables(conn)

    if "users" in tables:
        if _add_column(conn, "users", "role_prompted", "INTEGER NOT NULL DEFAULT 0"):
            actions.append("added users.role_prompted")
            conn.execute("UPDATE users SET role_prompted = 1")

        if _needs_users_rebuild(conn):
            handles = [
                r[0]
                for r in conn.execute(
                    "SELECT handle FROM users WHERE role_type IN ('curious', 'journalist') ORDER BY handle"
                ).fetchall()
            ]
            if postgres:
                _migrate_postgres_users(conn)
            else:
                _rebuild_sqlite_users(conn)
            actions.append("updated users role vocabulary")
            _set_meta(conn, ROLE_MIGRATION_KEY, ",".join(handles) if handles else "done")
            log.info(
                "Role migration: moved %s account(s) from curious/journalist to just_following: %s",
                len(handles),
                ", ".join(handles) if handles else "(none)",
            )
        else:
            handles = _map_legacy_roles(conn)
            if handles:
                actions.append("mapped legacy roles to just_following")
                log.info(
                    "Role migration: moved %s account(s) from curious/journalist to just_following: %s",
                    len(handles),
                    ", ".join(handles),
                )
            if _meta(conn, ROLE_MIGRATION_KEY) is None:
                _set_meta(conn, ROLE_MIGRATION_KEY, "done")

        if "role_prompted" in _columns(conn, "users"):
            conn.execute(
                "UPDATE users SET role_prompted = 1 WHERE role_prompted = 0 AND role_type != ''"
            )

    if postgres:
        conn.execute(IDENTITIES_POSTGRES)
    else:
        conn.execute(IDENTITIES_SQLITE)
    for statement in IDENTITY_INDEXES:
        conn.execute(statement)
    if _meta(conn, IDENTITIES_KEY) is None:
        _set_meta(conn, IDENTITIES_KEY, "done")
        actions.append("ensured identities table")
    return actions
