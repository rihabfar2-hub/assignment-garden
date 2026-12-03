"""SQLite persistence layer for Assignment Garden.

Database access is kept separate from Flask routes and game rules (DRY/orthogonality).
"""
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(os.environ.get("DATABASE_PATH", Path(__file__).with_name("quest.db")))
SCHEMA = """
CREATE TABLE IF NOT EXISTS assignments (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    module TEXT DEFAULT '',
    weight INTEGER NOT NULL CHECK (weight BETWEEN 1 AND 100),
    due TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY,
    assignment_id INTEGER NOT NULL REFERENCES assignments(id) ON DELETE CASCADE,
    text TEXT NOT NULL,
    done INTEGER NOT NULL DEFAULT 0,
    completed_at TEXT
);
"""


@contextmanager
def connect(path=DB_PATH):
    """Yield a configured connection and always close it."""
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(path=DB_PATH):
    """Create tables and safely migrate databases from earlier versions."""
    with connect(path) as conn:
        conn.executescript(SCHEMA)
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(tasks)")}
        if "completed_at" not in columns:
            conn.execute("ALTER TABLE tasks ADD COLUMN completed_at TEXT")


def add_assignment(title, module, weight, due, steps, path=DB_PATH):
    """Create an assignment and its initial tasks in one transaction."""
    with connect(path) as conn:
        cur = conn.execute(
            "INSERT INTO assignments (title, module, weight, due) VALUES (?, ?, ?, ?)",
            (title, module, weight, due),
        )
        conn.executemany(
            "INSERT INTO tasks (assignment_id, text) VALUES (?, ?)",
            [(cur.lastrowid, step) for step in steps],
        )
        return cur.lastrowid


def list_assignments(path=DB_PATH):
    """Return assignments with their tasks, ordered by deadline."""
    with connect(path) as conn:
        items = [dict(row) for row in conn.execute(
            "SELECT * FROM assignments ORDER BY due, id"
        )]
        for assignment in items:
            assignment["tasks"] = [dict(row) for row in conn.execute(
                "SELECT * FROM tasks WHERE assignment_id = ? ORDER BY id",
                (assignment["id"],),
            )]
    return items


def add_task(assignment_id, text, path=DB_PATH):
    with connect(path) as conn:
        conn.execute(
            "INSERT INTO tasks (assignment_id, text) VALUES (?, ?)",
            (assignment_id, text),
        )


def toggle_task(task_id, path=DB_PATH):
    """Toggle completion and record/clear the completion date."""
    with connect(path) as conn:
        conn.execute(
            """UPDATE tasks
               SET done = 1 - done,
                   completed_at = CASE WHEN done = 0 THEN datetime('now') ELSE NULL END
               WHERE id = ?""",
            (task_id,),
        )


def delete_task(task_id, path=DB_PATH):
    with connect(path) as conn:
        conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))


def delete_assignment(assignment_id, path=DB_PATH):
    with connect(path) as conn:
        conn.execute("DELETE FROM assignments WHERE id = ?", (assignment_id,))


def weekly_completed_count(path=DB_PATH):
    """Count tasks completed since the start of the current week (Monday)."""
    with connect(path) as conn:
        row = conn.execute(
            """SELECT COUNT(*) AS total FROM tasks
               WHERE completed_at >= datetime('now', 'weekday 0', '-6 days')"""
        ).fetchone()
    return row["total"]


def completed_task_count(path=DB_PATH):
    with connect(path) as conn:
        return conn.execute("SELECT COUNT(*) FROM tasks WHERE done = 1").fetchone()[0]
