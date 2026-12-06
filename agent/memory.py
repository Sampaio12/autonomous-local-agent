"""Persistent memory: SQLite storage for facts, tasks and lessons.

The agent remembers three things across runs:
- ``facts``   — key/value knowledge it has learned (with a source).
- ``tasks``   — goals it has run, their status and outcome score.
- ``lessons`` — what self-evaluation concluded, so the next run
  starts smarter instead of repeating the same mistake.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path


class Memory:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.path))
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._init_schema()

    def _init_schema(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS facts (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT 'user'
            );
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                goal TEXT NOT NULL,
                status TEXT NOT NULL,
                score REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS lessons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lesson TEXT NOT NULL,
                context TEXT NOT NULL DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        self._conn.commit()

    # -- facts ------------------------------------------------------
    def remember(self, key: str, value: str, source: str = "user") -> None:
        self._conn.execute(
            "INSERT INTO facts(key, value, source) VALUES(?,?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value, source=excluded.source",
            (key, value, source),
        )
        self._conn.commit()

    def recall(self, key: str) -> str | None:
        row = self._conn.execute("SELECT value FROM facts WHERE key=?", (key,)).fetchone()
        return row[0] if row else None

    def all_facts(self) -> dict[str, str]:
        return dict(self._conn.execute("SELECT key, value FROM facts").fetchall())

    # -- tasks ------------------------------------------------------
    def record_task(self, goal: str, status: str, score: float | None = None) -> int:
        cur = self._conn.execute(
            "INSERT INTO tasks(goal, status, score) VALUES(?,?,?)", (goal, status, score)
        )
        self._conn.commit()
        return cur.lastrowid

    def task_history(self) -> list[dict]:
        rows = self._conn.execute(
            "SELECT id, goal, status, score, created_at FROM tasks ORDER BY id"
        ).fetchall()
        return [
            {"id": r[0], "goal": r[1], "status": r[2], "score": r[3], "created_at": r[4]}
            for r in rows
        ]

    # -- lessons ----------------------------------------------------
    def add_lesson(self, lesson: str, context: str = "") -> int:
        cur = self._conn.execute(
            "INSERT INTO lessons(lesson, context) VALUES(?,?)", (lesson, context)
        )
        self._conn.commit()
        return cur.lastrowid

    def lessons(self) -> list[dict]:
        rows = self._conn.execute(
            "SELECT id, lesson, context, created_at FROM lessons ORDER BY id"
        ).fetchall()
        return [
            {"id": r[0], "lesson": r[1], "context": r[2], "created_at": r[3]} for r in rows
        ]

    def close(self) -> None:
        self._conn.close()
