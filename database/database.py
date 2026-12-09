"""SQLite storage for the Study Planner. No Streamlit code in here."""
import sqlite3
from contextlib import closing
from datetime import date, datetime, timedelta
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[1] / "studymind.db"


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with closing(_connect()) as conn, conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                title        TEXT NOT NULL,
                subject      TEXT NOT NULL DEFAULT '',
                due_date     TEXT NOT NULL,
                minutes      INTEGER NOT NULL DEFAULT 30,
                done         INTEGER NOT NULL DEFAULT 0,
                completed_at TEXT,
                created_at   TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def add_task(title: str, subject: str, due_date: date, minutes: int) -> None:
    add_tasks([{"title": title, "subject": subject, "due_date": due_date, "minutes": minutes}])


def add_tasks(tasks: list[dict]) -> None:
    rows = [(t["title"].strip(), t.get("subject", "").strip(), str(t["due_date"]), int(t["minutes"])) for t in tasks]
    with closing(_connect()) as conn, conn:
        conn.executemany("INSERT INTO tasks (title, subject, due_date, minutes) VALUES (?, ?, ?, ?)", rows)


def get_tasks() -> list[sqlite3.Row]:
    with closing(_connect()) as conn:
        return conn.execute("SELECT * FROM tasks ORDER BY due_date, done, id").fetchall()


def set_done(task_id: int, done: bool) -> None:
    stamp = datetime.now().isoformat(sep=" ", timespec="seconds") if done else None
    with closing(_connect()) as conn, conn:
        conn.execute("UPDATE tasks SET done = ?, completed_at = ? WHERE id = ?", (int(done), stamp, task_id))


def delete_task(task_id: int) -> None:
    with closing(_connect()) as conn, conn:
        conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))


def clear_completed() -> None:
    with closing(_connect()) as conn, conn:
        conn.execute("DELETE FROM tasks WHERE done = 1")


def task_counts() -> tuple[int, int]:
    """Return (total, done)."""
    with closing(_connect()) as conn:
        row = conn.execute("SELECT COUNT(*) AS total, COALESCE(SUM(done), 0) AS done FROM tasks").fetchone()
    return row["total"], int(row["done"])


def minutes_by_weekday(today: date | None = None) -> list[int]:
    """Minutes of completed tasks for Mon..Sun of the current week."""
    today = today or date.today()
    monday = today - timedelta(days=today.weekday())
    totals = [0] * 7
    with closing(_connect()) as conn:
        rows = conn.execute(
            "SELECT minutes, completed_at FROM tasks WHERE done = 1 AND completed_at >= ?", (str(monday),)
        ).fetchall()
    for row in rows:
        day = date.fromisoformat(row["completed_at"][:10])
        if monday <= day <= monday + timedelta(days=6):
            totals[day.weekday()] += row["minutes"]
    return totals