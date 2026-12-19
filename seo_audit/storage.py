"""SQLite storage for audit history.

Every completed audit is saved so the API can answer "what did this
page score last time?" instead of forgetting each result.  SQLite is
in the Python standard library, needs no separate database server,
and stores everything in one file, which makes it a good first
database for a small backend.  The same table design (one row per
audit, indexed by URL and time) would move to PostgreSQL later
without changing the API.

Design notes
------------
* A new connection is opened for each operation.  FastAPI runs the
  sync endpoints in a thread pool, and sqlite3 connections must not
  be shared across threads by default; opening one per call is cheap
  for SQLite and avoids locking surprises.
* All values go through ``?`` placeholders (parameterised queries),
  never string formatting, so a URL containing quotes or SQL text is
  stored as data and cannot change the query.  This is the standard
  defence against SQL injection.
* The columns used for listing/filtering (url, score, status,
  created_at) are real columns, and the full audit is also kept as
  JSON in ``result_json`` so no detail is lost when new checks are
  added to the auditor.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .auditor import AuditResult

_SCHEMA = """
CREATE TABLE IF NOT EXISTS audits (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    url              TEXT    NOT NULL,
    status_code      INTEGER,
    response_time_ms INTEGER,
    title            TEXT,
    score            INTEGER NOT NULL,
    error            TEXT,
    created_at       TEXT    NOT NULL,
    result_json      TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_audits_url_created
    ON audits (url, created_at DESC);
"""

MAX_LIMIT = 100


class AuditHistory:
    """Save and read past audits from a SQLite database file.

    ``db_path`` may be a filesystem path or ``":memory:"`` for tests
    that want a throwaway database.  Note that with ``":memory:"``
    each new connection gets its own empty database, so tests use a
    temporary file instead; the class itself works the same either
    way for a real file path.
    """

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = str(db_path)
        with self._connect() as connection:
            connection.executescript(_SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def save(self, result: AuditResult) -> int:
        """Store one audit result and return its history id."""
        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO audits
                    (url, status_code, response_time_ms, title, score,
                     error, created_at, result_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    result.url,
                    result.status_code,
                    result.response_time_ms,
                    result.title,
                    result.score,
                    result.error,
                    created_at,
                    json.dumps(result.to_dict()),
                ),
            )
            return int(cursor.lastrowid)

    def recent(self, limit: int = 20, url: str | None = None) -> list[dict[str, Any]]:
        """Return the newest audits first, optionally for one URL only."""
        if not 1 <= limit <= MAX_LIMIT:
            raise ValueError(f"limit must be between 1 and {MAX_LIMIT}")

        query = (
            "SELECT id, url, status_code, response_time_ms, title, "
            "score, error, created_at FROM audits"
        )
        params: list[Any] = []
        if url is not None:
            query += " WHERE url = ?"
            params.append(url)
        query += " ORDER BY id DESC LIMIT ?"
        params.append(limit)

        with self._connect() as connection:
            rows = connection.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    def get(self, audit_id: int) -> dict[str, Any] | None:
        """Return one saved audit with its full result, or None."""
        with self._connect() as connection:
            row = connection.execute(
                "SELECT id, created_at, result_json FROM audits WHERE id = ?",
                (audit_id,),
            ).fetchone()
        if row is None:
            return None
        return {
            "id": row["id"],
            "created_at": row["created_at"],
            "result": json.loads(row["result_json"]),
        }

    def count(self) -> int:
        """Return how many audits are stored."""
        with self._connect() as connection:
            row = connection.execute("SELECT COUNT(*) FROM audits").fetchone()
        return int(row[0])
