"""Anonymous pilot counters and feedback for the current app instance."""

from contextlib import closing
import json
import sqlite3
import time

from settings import ROOT

DB_PATH = ROOT / "pilot.sqlite3"

EVENT_SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY,
    country TEXT NOT NULL,
    mode TEXT NOT NULL,
    kind TEXT NOT NULL,
    elapsed_ms INTEGER,
    checklist INTEGER
)
"""

FEEDBACK_SCHEMA = """
CREATE TABLE IF NOT EXISTS answer_feedback (
    answer_id TEXT PRIMARY KEY,
    country TEXT NOT NULL,
    mode TEXT NOT NULL,
    thumbs INTEGER NOT NULL CHECK (thumbs IN (0, 1)),
    comment TEXT NOT NULL,
    checklist INTEGER CHECK (checklist BETWEEN 0 AND 5)
)
"""

SESSION_SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    sid TEXT PRIMARY KEY,
    state_json TEXT NOT NULL,
    updated_at REAL NOT NULL
)
"""


def record(country, mode, kind, *, elapsed_ms=None):
    try:
        with closing(sqlite3.connect(DB_PATH, timeout=3)) as db, db:
            db.execute(EVENT_SCHEMA)
            db.execute(
                "INSERT INTO events (country, mode, kind, elapsed_ms) VALUES (?, ?, ?, ?)",
                (country, mode, kind, elapsed_ms),
            )
        return True
    except sqlite3.Error:
        return False


def save_feedback(answer_id, country, mode, thumbs, comment, *, checklist=None):
    try:
        with closing(sqlite3.connect(DB_PATH, timeout=3)) as db, db:
            db.execute(FEEDBACK_SCHEMA)
            db.execute(
                """
                INSERT INTO answer_feedback (answer_id, country, mode, thumbs, comment, checklist)
                VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(answer_id) DO NOTHING
                """,
                (answer_id, country, mode, thumbs, comment, checklist),
            )
        return True
    except sqlite3.Error:
        return False


def totals():
    try:
        with closing(sqlite3.connect(DB_PATH, timeout=3)) as db, db:
            db.execute(EVENT_SCHEMA)
            db.execute(FEEDBACK_SCHEMA)
            return db.execute(
                """
                WITH activity AS (
                    SELECT country, mode, kind, elapsed_ms, checklist, NULL AS thumbs FROM events
                    UNION ALL
                    SELECT country, mode, 'feedback', NULL, checklist, thumbs FROM answer_feedback
                )
                SELECT country, mode,
                    COUNT(*) FILTER (WHERE kind = 'answer'),
                    COUNT(*) FILTER (WHERE kind = 'error'),
                    COUNT(*) FILTER (WHERE kind = 'feedback'),
                    COUNT(*) FILTER (WHERE kind = 'feedback' AND thumbs = 1),
                    COUNT(*) FILTER (WHERE kind = 'feedback' AND thumbs = 0),
                    AVG(elapsed_ms) FILTER (WHERE kind = 'answer'),
                    AVG(checklist) FILTER (WHERE kind = 'feedback')
                FROM activity GROUP BY country, mode ORDER BY country, mode
                """
            ).fetchall()
    except sqlite3.Error:
        return None


def save_session(sid, state):
    """Persist a user's form inputs, active answer, and session history by sid."""
    try:
        payload = json.dumps(state, ensure_ascii=False)
        with closing(sqlite3.connect(DB_PATH, timeout=3)) as db, db:
            db.execute(SESSION_SCHEMA)
            db.execute(
                """
                INSERT INTO sessions (sid, state_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(sid) DO UPDATE SET
                    state_json = excluded.state_json,
                    updated_at = excluded.updated_at
                """,
                (sid, payload, time.time()),
            )
        return True
    except (sqlite3.Error, TypeError, ValueError):
        return False


def load_session(sid):
    """Load persisted form inputs, active answer, and session history for sid."""
    try:
        with closing(sqlite3.connect(DB_PATH, timeout=3)) as db, db:
            db.execute(SESSION_SCHEMA)
            row = db.execute("SELECT state_json FROM sessions WHERE sid = ?", (sid,)).fetchone()
        if not row:
            return None
        data = json.loads(row[0])
        return data if isinstance(data, dict) else None
    except (sqlite3.Error, TypeError, ValueError):
        return None
