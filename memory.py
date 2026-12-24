import sqlite3
from pathlib import Path

DB = Path(__file__).with_name("yahuro_memory.db")


def connect():
    return sqlite3.connect(DB)


def initialize():
    with connect() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS memory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                completed INTEGER DEFAULT 0,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)


def remember(text):
    with connect() as db:
        db.execute(
            "INSERT INTO memory(content) VALUES (?)",
            (text,)
        )


def recall():
    with connect() as db:
        rows = db.execute(
            "SELECT content FROM memory ORDER BY id"
        ).fetchall()

    return [row[0] for row in rows]


def add_note(text):
    with connect() as db:
        db.execute(
            "INSERT INTO notes(content) VALUES (?)",
            (text,)
        )


def get_notes():
    with connect() as db:
        return db.execute(
            "SELECT id, content FROM notes ORDER BY id"
        ).fetchall()


def add_task(text):
    with connect() as db:
        db.execute(
            "INSERT INTO tasks(content) VALUES (?)",
            (text,)
        )


def get_tasks():
    with connect() as db:
        return db.execute(
            "SELECT id, content FROM tasks WHERE completed=0 ORDER BY id"
        ).fetchall()


def complete_task(task_id):
    with connect() as db:
        result = db.execute(
            "UPDATE tasks SET completed=1 WHERE id=? AND completed=0",
            (task_id,)
        )
        return result.rowcount > 0


initialize()