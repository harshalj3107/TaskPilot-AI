
import sqlite3
from datetime import date, datetime

DB_NAME = "taskpilot.db"

# Used to distinguish an omitted duration from an explicit None.
_UNSET = object()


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
                category TEXT DEFAULT 'Other',
                estimated_duration INTEGER DEFAULT NULL
            )
        """)

        columns = [
            row[1]
            for row in connection.execute(
                "PRAGMA table_info(tasks)"
            ).fetchall()
        ]

        # Migration: Add category to older databases.
        if "category" not in columns:
            connection.execute("""
                ALTER TABLE tasks
                ADD COLUMN category TEXT DEFAULT 'Other'
            """)

        # Phase 9: Add estimated duration.
        if "estimated_duration" not in columns:
            connection.execute("""
                ALTER TABLE tasks
                ADD COLUMN estimated_duration INTEGER DEFAULT NULL
            """)

        # Initialize scheduling preferences table.
        connection.execute("""
            CREATE TABLE IF NOT EXISTS scheduling_preferences (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                day_of_week TEXT NOT NULL UNIQUE,
                is_working_day INTEGER NOT NULL DEFAULT 1,
                start_time TEXT,
                end_time TEXT,
                break_duration INTEGER NOT NULL DEFAULT 60,
                created_at TEXT,
                updated_at TEXT
            )
        """)

        # Insert default scheduling preferences.
        now = datetime.now().isoformat(timespec="seconds")

        default_preferences = [
            ("Monday", 1, "09:00", "18:00", 60),
            ("Tuesday", 1, "09:00", "18:00", 60),
            ("Wednesday", 1, "09:00", "18:00", 60),
            ("Thursday", 1, "09:00", "18:00", 60),
            ("Friday", 1, "09:00", "18:00", 60),
            ("Saturday", 1, "09:00", "18:00", 60),
            ("Sunday", 0, None, None, 60)
        ]

        connection.executemany("""
            INSERT OR IGNORE INTO scheduling_preferences (
                day_of_week,
                is_working_day,
                start_time,
                end_time,
                break_duration,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, [
            (*preference, now, now)
            for preference in default_preferences
        ])

        connection.commit()

    except Exception:
        connection.rollback()
        raise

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
                "category": row["category"] or "Other",
                "estimated_duration": row["estimated_duration"]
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
            INSERT INTO tasks (
                id,
                title,
                priority,
                deadline,
                completed,
                category,
                estimated_duration
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)

            ON CONFLICT(id) DO UPDATE SET
                title = excluded.title,
                priority = excluded.priority,
                deadline = excluded.deadline,
                completed = excluded.completed,
                category = excluded.category,
                estimated_duration = excluded.estimated_duration
        """, [
            (
                task["id"],
                task["title"],
                task["priority"],
                serialize_deadline(task.get("deadline")),
                int(task["completed"]),
                task.get("category") or "Other",
                task.get("estimated_duration")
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
    category=None,
    estimated_duration=_UNSET
):
    connection = get_connection()

    try:
        if estimated_duration is _UNSET:
            # Preserve duration when older callers omit the argument.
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

        else:
            # Explicit None clears the estimated duration.
            cursor = connection.execute("""
                UPDATE tasks
                SET title = ?,
                    priority = ?,
                    deadline = ?,
                    completed = ?,
                    category = COALESCE(?, category),
                    estimated_duration = ?
                WHERE id = ?
            """, (
                title,
                priority,
                serialize_deadline(deadline),
                int(completed),
                category,
                estimated_duration,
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
                "category": row["category"] or "Other",
                "estimated_duration": row["estimated_duration"]
            })

        return results

    finally:
        connection.close()


# --------------------------------------------------
# PHASE 8 - SCHEDULING PREFERENCES
# --------------------------------------------------

DAYS_OF_WEEK = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday"
]


# --------------------------------------------------
# VALIDATE SCHEDULING INPUTS
# --------------------------------------------------

def validate_scheduling_preference(
    is_working_day,
    start_time,
    end_time,
    break_duration
):
    if is_working_day not in (0, 1, False, True):
        raise ValueError("Invalid working day value.")

    if not isinstance(break_duration, int) or isinstance(break_duration, bool):
        raise ValueError("Break duration must be an integer.")

    if not 0 <= break_duration <= 1440:
        raise ValueError("Break duration must be between 0 and 1440 minutes.")

    if is_working_day:
        if not start_time or not end_time:
            raise ValueError("Working days require start and end times.")

        try:
            start = datetime.strptime(start_time, "%H:%M")
            end = datetime.strptime(end_time, "%H:%M")
        except (ValueError, TypeError):
            raise ValueError("Time must be in HH:MM format.")

        if end <= start:
            raise ValueError("End time must be later than start time.")

    else:
        start_time = None
        end_time = None

    return start_time, end_time


# --------------------------------------------------
# GET ALL SCHEDULING PREFERENCES
# --------------------------------------------------

def get_scheduling_preferences():
    connection = get_connection()

    try:
        rows = connection.execute("""
            SELECT *
            FROM scheduling_preferences
            ORDER BY
                CASE day_of_week
                    WHEN 'Monday' THEN 1
                    WHEN 'Tuesday' THEN 2
                    WHEN 'Wednesday' THEN 3
                    WHEN 'Thursday' THEN 4
                    WHEN 'Friday' THEN 5
                    WHEN 'Saturday' THEN 6
                    WHEN 'Sunday' THEN 7
                END
        """).fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()


# --------------------------------------------------
# UPDATE ONE DAY'S SCHEDULING PREFERENCE
# --------------------------------------------------

def update_scheduling_preference(
    day_of_week,
    is_working_day,
    start_time=None,
    end_time=None,
    break_duration=60
):
    day_of_week = str(day_of_week).strip().capitalize()

    if day_of_week not in DAYS_OF_WEEK:
        raise ValueError("Invalid day of the week.")

    start_time, end_time = validate_scheduling_preference(
        is_working_day,
        start_time,
        end_time,
        break_duration
    )

    connection = get_connection()

    try:
        cursor = connection.execute("""
            UPDATE scheduling_preferences
            SET is_working_day = ?,
                start_time = ?,
                end_time = ?,
                break_duration = ?,
                updated_at = ?
            WHERE day_of_week = ?
        """, (
            int(is_working_day),
            start_time,
            end_time,
            break_duration,
            datetime.now().isoformat(timespec="seconds"),
            day_of_week
        ))

        connection.commit()
        return cursor.rowcount > 0

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def update_all_scheduling_preferences(preferences):
    """
    Atomically update all seven scheduling preferences.

    Expected format:
    {
        "Monday": {
            "is_working_day": True,
            "start_time": "09:00",
            "end_time": "18:00",
            "break_duration": 60
        },
        ...
    }
    """

    if not isinstance(preferences, dict):
        raise ValueError("Preferences must be supplied as a dictionary.")

    normalized_preferences = {}

    for day, settings in preferences.items():

        normalized_day = str(day).strip().capitalize()

        if normalized_day not in DAYS_OF_WEEK:
            raise ValueError(f"Invalid day of the week: {day}")

        if normalized_day in normalized_preferences:
            raise ValueError(f"Duplicate preference for {normalized_day}.")

        if not isinstance(settings, dict):
            raise ValueError(f"Invalid settings for {normalized_day}.")

        is_working_day = settings.get("is_working_day")
        start_time = settings.get("start_time")
        end_time = settings.get("end_time")
        break_duration = settings.get("break_duration")

        start_time, end_time = validate_scheduling_preference(
            is_working_day,
            start_time,
            end_time,
            break_duration
        )

        normalized_preferences[normalized_day] = (
            int(is_working_day),
            start_time,
            end_time,
            break_duration
        )

    missing_days = set(DAYS_OF_WEEK) - set(normalized_preferences)

    if missing_days:
        raise ValueError(
            "Missing preferences for: "
            + ", ".join(sorted(missing_days))
        )

    connection = get_connection()

    try:
        now = datetime.now().isoformat(timespec="seconds")

        for day in DAYS_OF_WEEK:

            is_working, start, end, duration = (
                normalized_preferences[day]
            )

            cursor = connection.execute("""
                UPDATE scheduling_preferences
                SET is_working_day = ?,
                    start_time = ?,
                    end_time = ?,
                    break_duration = ?,
                    updated_at = ?
                WHERE day_of_week = ?
            """, (
                is_working,
                start,
                end,
                duration,
                now,
                day
            ))

            if cursor.rowcount != 1:
                raise RuntimeError(
                    f"Could not update preferences for {day}."
                )

        connection.commit()
        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()



# --------------------------------------------------
# RESET SCHEDULING PREFERENCES
# --------------------------------------------------

def reset_scheduling_preferences():
    connection = get_connection()

    try:
        now = datetime.now().isoformat(timespec="seconds")

        default_preferences = [
            ("Monday", 1, "09:00", "18:00", 60),
            ("Tuesday", 1, "09:00", "18:00", 60),
            ("Wednesday", 1, "09:00", "18:00", 60),
            ("Thursday", 1, "09:00", "18:00", 60),
            ("Friday", 1, "09:00", "18:00", 60),
            ("Saturday", 1, "09:00", "18:00", 60),
            ("Sunday", 0, None, None, 60)
        ]

        connection.executemany("""
            UPDATE scheduling_preferences
            SET is_working_day = ?,
                start_time = ?,
                end_time = ?,
                break_duration = ?,
                updated_at = ?
            WHERE day_of_week = ?
        """, [
            (
                is_working,
                start,
                end,
                duration,
                now,
                day
            )
            for day, is_working, start, end, duration
            in default_preferences
        ])

        connection.commit()
        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
