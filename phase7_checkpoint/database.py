
import sqlite3
from datetime import date

DB_NAME = "taskpilot.db"


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

def get_connection():
    connection = sqlite3.connect(DB_NAME)
    connection.row_factory = sqlite3.Row
    return connection

def serialize_deadline(value):
    if value is None or value == "":
        return None

    if isinstance(value, date):
        return value.isoformat()

    return str(value)

# --------------------------------------------------
# INITIALIZE DATABASE
# --------------------------------------------------

def initialize_database():
    connection = get_connection()

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                priority TEXT,
                deadline TEXT,
                completed INTEGER DEFAULT 0,
                category TEXT DEFAULT 'Other'
            )
        """)

        columns = [
            row[1]
            for row in connection.execute(
                "PRAGMA table_info(tasks)"
            ).fetchall()
        ]

        if "category" not in columns:
            connection.execute("""
                ALTER TABLE tasks
                ADD COLUMN category TEXT DEFAULT 'Other'
            """)

        connection.commit()

    finally:
        connection.close()


# --------------------------------------------------
# LOAD ALL TASKS
# --------------------------------------------------

def load_tasks():
    connection = get_connection()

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
                    else None
                )
            except (ValueError, TypeError):
                deadline = None

            tasks.append({
                "id": row["id"],
                "title": row["title"],
                "priority": row["priority"],
                "deadline": deadline,
                "completed": bool(row["completed"]),
                "category": row["category"] or "Other"
            })

        return tasks

    finally:
        connection.close()


# --------------------------------------------------
# SAVE ALL TASKS
# --------------------------------------------------

def save_tasks(tasks):
    connection = get_connection()

    try:
        connection.executemany("""
            INSERT INTO tasks
            (id, title, priority, deadline, completed, category)
            VALUES (?, ?, ?, ?, ?, ?)

            ON CONFLICT(id) DO UPDATE SET
                title = excluded.title,
                priority = excluded.priority,
                deadline = excluded.deadline,
                completed = excluded.completed,
                category = excluded.category
        """, [
            (
                task["id"],
                task["title"],
                task["priority"],
                serialize_deadline(task.get("deadline")),
                int(task["completed"]),
                task.get("category") or "Other"
            )
            for task in tasks
        ])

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


# --------------------------------------------------
# UPDATE ONE TASK
# --------------------------------------------------

def update_task(
    task_id,
    title,
    priority,
    deadline,
    completed,
    category=None
):
    connection = get_connection()

    try:
        cursor = connection.execute("""
            UPDATE tasks
            SET title = ?,
                priority = ?,
                deadline = ?,
                completed = ?,
                category = COALESCE(?, category)
            WHERE id = ?
        """, (
            title,
            priority,
            serialize_deadline(deadline),
            int(completed),
            category,
            task_id
        ))

        connection.commit()
        return cursor.rowcount > 0

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# --------------------------------------------------
# DELETE ONE TASK
# --------------------------------------------------

def delete_task(task_id):
    connection = get_connection()

    try:
        cursor = connection.execute(
            "DELETE FROM tasks WHERE id = ?",
            (task_id,)
        )

        connection.commit()
        return cursor.rowcount > 0

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# --------------------------------------------------
# SEARCH TASKS
# --------------------------------------------------

def search_tasks(keyword):
    connection = get_connection()

    try:
        rows = connection.execute("""
            SELECT * FROM tasks
            WHERE title LIKE ?
            ORDER BY id
        """, (f"%{keyword}%",)).fetchall()

        results = []

        for row in rows:
            try:
                deadline = (
                    date.fromisoformat(row["deadline"])
                    if row["deadline"]
                    else None
                )
            except (ValueError, TypeError):
                deadline = None

            results.append({
                "id": row["id"],
                "title": row["title"],
                "priority": row["priority"],
                "deadline": deadline,
                "completed": bool(row["completed"]),
                "category": row["category"] or "Other"
            })

        return results

    finally:
        connection.close()
