import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "reviews.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create the reviews table if it doesn't exist."""
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS reviews (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            language    TEXT    NOT NULL,
            depth       TEXT    NOT NULL,
            code        TEXT    NOT NULL,
            result      TEXT    NOT NULL,
            created_at  TEXT    NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def save_review(code: str, language: str, depth: str, result: str):
    """Persist a completed review to the database."""
    conn = get_connection()
    conn.execute(
        "INSERT INTO reviews (language, depth, code, result, created_at) VALUES (?, ?, ?, ?, ?)",
        (language, depth, code, result, datetime.utcnow().isoformat()),
    )
    conn.commit()
    conn.close()


def get_history(limit: int = 10) -> list[dict]:
    """Return the most recent reviews."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM reviews ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]