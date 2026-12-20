"""Append-only JSON journal for one private research workspace.

Store("postgresql://...") selects psycopg 3. A file path selects the portable
SQLite backend. Store(":memory:") is useful for isolated tests. Call close()
at shutdown. Every write returns True only if a record was added. For example:

    store.put("jobs", request_key, request)  # run only if this returns True
    store.put("runs", request_key, outcome)
    store.append_review(record, previous_id=last_review_id)

The service assigns an immutable ID for every new source version. Facts travel
with their source in a single atomic write. Read lists follow insertion order.
Filtering by public availability and authorizing private notes remain service
responsibilities. This journal is local plaintext data, outside the web root.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from threading import RLock


class Store:
    def __init__(self, dsn: str):
        self._dsn = str(dsn)
        self._pg = self._dsn.startswith(("postgresql://", "postgres://"))
        self._lock = RLock()
        self._memory = None
        if not self._pg:
            if self._dsn == ":memory:":
                self._memory = sqlite3.connect(":memory:", check_same_thread=False)
            else:
                path = Path(self._dsn).expanduser()
                path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                path.touch(mode=0o600, exist_ok=True)
                self._dsn = str(path)
        self._initialize()

    @contextmanager
    def _transaction(self):
        if self._pg:
            import psycopg

            with psycopg.connect(self._dsn, connect_timeout=10) as connection:
                yield connection
        elif self._memory is not None:
            with self._lock, self._memory:
                yield self._memory
        else:
            connection = sqlite3.connect(self._dsn, timeout=20)
            try:
                with connection:
                    yield connection
            finally:
                connection.close()

    def _sql(self, query: str) -> str:
        return query.replace("?", "%s") if self._pg else query

    def _initialize(self):
        # Schema v1. The versioned table keeps future migrations independent.
        sequence = "BIGSERIAL" if self._pg else "INTEGER"
        with self._transaction() as db:
            if self._pg:
                # Avoid simultaneous CREATE TABLE races at worker startup.
                db.execute("SELECT pg_advisory_xact_lock(87033091)")
            elif self._memory is None:
                db.execute("PRAGMA journal_mode = WAL")
            db.execute(f"""
                CREATE TABLE IF NOT EXISTS palimpsest_v1 (
                    seq {sequence} PRIMARY KEY,
                    kind TEXT NOT NULL,
                    record_id TEXT NOT NULL,
                    body TEXT NOT NULL,
                    finding TEXT,
                    predecessor TEXT,
                    UNIQUE (kind, record_id),
                    UNIQUE (finding, predecessor)
                )
            """)
            db.execute("""CREATE INDEX IF NOT EXISTS palimpsest_v1_kind
                          ON palimpsest_v1 (kind, seq)""")
            db.execute("""CREATE INDEX IF NOT EXISTS palimpsest_v1_finding
                          ON palimpsest_v1 (finding, seq)""")

    def _insert(self, db, kind, key, record, finding=None, predecessor=None):
        if not isinstance(record, dict):
            raise ValueError("Expected a JSON object")
        body = json.dumps(record, allow_nan=False, ensure_ascii=False, separators=(",", ":"))
        cursor = db.execute(self._sql("""
            INSERT INTO palimpsest_v1 (kind, record_id, body, finding, predecessor)
            VALUES (?, ?, ?, ?, ?) ON CONFLICT DO NOTHING
        """), (kind, key, body, finding, predecessor))
        return cursor.rowcount == 1

    def put(self, kind: str, id: str, record: dict) -> bool:
        """Append under a unique (kind, id) pair. Review writes must name a parent."""
        if kind == "review":
            raise ValueError("Use append_review with the last seen review id")
        with self._transaction() as db:
            return self._insert(db, kind, id, record)

    def get(self, kind: str, id: str) -> dict | None:
        with self._transaction() as db:
            row = db.execute(self._sql("""
                SELECT body FROM palimpsest_v1 WHERE kind = ? AND record_id = ?
            """), (kind, id)).fetchone()
            return None if row is None else json.loads(row[0])

    def all(self, kind: str) -> list[dict]:
        with self._transaction() as db:
            rows = db.execute(self._sql("""
                SELECT body FROM palimpsest_v1 WHERE kind = ? ORDER BY seq
            """), (kind,))
            return [json.loads(row[0]) for row in rows]

    def append_review(self, record: dict, previous_id: str | None) -> bool:
        """Compare and append. False denotes a stale parent or a duplicate write.

        The empty predecessor is reserved for a first review. Each finding may
        have only one initial review and one successor for each predecessor.
        The unique constraint enforces this even across independent processes.
        """
        if not all(isinstance(record.get(field), str) and record[field].strip()
                   for field in ("id", "finding_id", "created_at")):
            raise ValueError("Review needs id, finding_id and created_at")
        finding = record["finding_id"]
        with self._transaction() as db:
            if not self._pg:
                db.execute("BEGIN IMMEDIATE")
            row = db.execute(self._sql("""
                SELECT record_id FROM palimpsest_v1 WHERE finding = ? ORDER BY seq DESC LIMIT 1
            """), (finding,)).fetchone()
            if previous_id != (row[0] if row else None):
                return False
            return self._insert(db, "review", record["id"], record, finding, previous_id or "")

    def close(self):
        if self._memory is not None:
            with self._lock:
                self._memory.close()
