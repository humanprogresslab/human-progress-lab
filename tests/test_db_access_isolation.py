"""Database opens and production URL env reads stay in db/config."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALLOWED = {
    (ROOT / "app" / "db.py").resolve(),
    (ROOT / "app" / "config.py").resolve(),
}
SCAN_ROOTS = (
    ROOT / "app",
    ROOT / "api",
    ROOT / "scripts",
)
SCAN_FILES = (
    ROOT / "run.py",
    ROOT / "wsgi.py",
)

CONNECT_RE = re.compile(r"\b(?:psycopg|sqlite3)\.connect\b")
ENV_READ_RE = re.compile(
    r"""(?:os\.environ(?:\.get)?|os\.getenv|getenv)\s*(?:\(\s*|\.\s*get\s*\(\s*|\[\s*)['"](?:DATABASE_URL|POSTGRES_[A-Z0-9_]*)['"]"""
)


def _iter_python_files():
    for directory in SCAN_ROOTS:
        if directory.is_dir():
            yield from directory.rglob("*.py")
    for path in SCAN_FILES:
        if path.is_file():
            yield path


def test_database_connect_and_production_url_reads_stay_in_db_config():
    violations = []
    for path in _iter_python_files():
        resolved = path.resolve()
        if resolved in ALLOWED:
            continue
        text = path.read_text(encoding="utf-8")
        for lineno, line in enumerate(text.splitlines(), start=1):
            stripped = line.lstrip()
            if stripped.startswith("#"):
                continue
            if CONNECT_RE.search(line) or ENV_READ_RE.search(line):
                violations.append(f"{path.relative_to(ROOT)}:{lineno}:{line.strip()}")
    assert violations == [], (
        "psycopg.connect, sqlite3.connect, and DATABASE_URL/POSTGRES_* env reads "
        "must stay in app/db.py or app/config.py:\n" + "\n".join(violations)
    )
