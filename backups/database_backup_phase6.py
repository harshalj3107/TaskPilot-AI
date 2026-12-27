
import sqlite3
from datetime import date

DB_NAME = "taskpilot.db"


def initialize_database():
    connection = sqlite3.connect(DB_NAME)

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                priority TEXT,
                deadline TEXT,
                completed INTEGER DEFAULT 0
            )
        """)

        connection.commit()

    finally:
        connection.close()


def load_tasks():
    connection = sqlite3.connect(DB_NAME)
    connection.row_factory = sqlite3.Row

    try:
        rows = connection.execute(
            "SELECT * FROM tasks ORDER BY id"
        ).fetchall()

        tasks = []

        for row in rows:
            deadline_value = row["deadline"]

            try:
                deadline = (
                    date.fromisoformat(deadline_value)
                    if deadline_value
                    else date.today()
                )
            except ValueError:
                deadline = date.today()

            tasks.append({
                "id": row["id"],
                "title": row["title"],
                "priority": row["priority"],
                "deadline": deadline,
                "completed": bool(row["completed"])
            })

        return tasks

    finally:
        connection.close()



def save_tasks(tasks):
    connection = sqlite3.connect(DB_NAME)

    try:
        # Insert new tasks or update existing tasks
        connection.executemany("""
            INSERT INTO tasks
            (id, title, priority, deadline, completed)
            VALUES (?, ?, ?, ?, ?)

            ON CONFLICT(id) DO UPDATE SET
                title = excluded.title,
                priority = excluded.priority,
                deadline = excluded.deadline,
                completed = excluded.completed
        """, [
            (
                task["id"],
                task["title"],
                task["priority"],
                str(task.get("deadline") or date.today()),
                int(task["completed"])
            )
            for task in tasks
        ])

        # Remove database records no longer in the task list
        if tasks:
            task_ids = [task["id"] for task in tasks]
            placeholders = ",".join("?" for _ in task_ids)

            connection.execute(
                f"DELETE FROM tasks WHERE id NOT IN ({placeholders})",
                task_ids
            )
        else:
            connection.execute("DELETE FROM tasks")

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
