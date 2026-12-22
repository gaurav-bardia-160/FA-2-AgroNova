"""Anonymous pilot counters and feedback for the current app instance."""

from contextlib import closing
import sqlite3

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
