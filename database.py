import os
import sqlite3
from datetime import date, datetime

from dotenv import load_dotenv
from supabase import create_client


# --------------------------------------------------
# SUPABASE CONFIGURATION
# --------------------------------------------------

load_dotenv(override=True)

SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip()
SUPABASE_KEY = (
    os.getenv("SUPABASE_KEY", "").strip()
    or os.getenv("SUPABASE_SECRET_KEY", "").strip()
)

DB_NAME = "taskpilot.db"

DAYS_OF_WEEK = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]

_UNSET = object()


def get_connection():
    """Return the configured Supabase client."""
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise RuntimeError(
            "Supabase configuration is missing. Check SUPABASE_URL "
            "and SUPABASE_KEY in your .env file."
        )

    if SUPABASE_KEY.startswith("sb_publishable_"):
        raise RuntimeError(
            "The backend database client needs the Supabase Secret key, "
            "not the Publishable key. Keep the Secret key only on the server."
        )

    return create_client(SUPABASE_URL, SUPABASE_KEY)


# Create one client for this Python process.
supabase = get_connection()


# --------------------------------------------------
# SHARED HELPERS
# --------------------------------------------------

def serialize_deadline(value):
    if value is None or value == "":
        return None

    if isinstance(value, datetime):
        return value.date().isoformat()

    if isinstance(value, date):
        return value.isoformat()

    return str(value)


def _parse_deadline(value):
    if not value:
        return None

    try:
        return date.fromisoformat(str(value))
    except (ValueError, TypeError):
        return None


def _task_from_row(row):
    return {
        "id": row["id"],
        "title": row["title"],
        "priority": row.get("priority"),
        "deadline": _parse_deadline(row.get("deadline")),
        "completed": bool(row.get("completed", False)),
        "category": row.get("category") or "Other",
        "estimated_duration": row.get("estimated_duration"),
    }


def _task_to_row(task):
    return {
        "id": int(task["id"]),
        "title": task["title"],
        "priority": task.get("priority"),
        "deadline": serialize_deadline(task.get("deadline")),
        "completed": bool(task.get("completed", False)),
        "category": task.get("category") or "Other",
        "estimated_duration": task.get("estimated_duration"),
    }


def _now():
    return datetime.now().isoformat(timespec="seconds")


def _default_preferences():
    now = _now()
    defaults = [
        ("Monday", True, "09:00", "18:00", 60),
        ("Tuesday", True, "09:00", "18:00", 60),
        ("Wednesday", True, "09:00", "18:00", 60),
        ("Thursday", True, "09:00", "18:00", 60),
        ("Friday", True, "09:00", "18:00", 60),
        ("Saturday", True, "09:00", "18:00", 60),
        ("Sunday", False, None, None, 60),
    ]

    return [
        {
            "day_of_week": day,
            "is_working_day": working,
            "start_time": start,
            "end_time": end,
            "break_duration": duration,
            "created_at": now,
            "updated_at": now,
        }
        for day, working, start, end, duration in defaults
    ]


# --------------------------------------------------
# INITIALIZE DATABASE
# --------------------------------------------------

def initialize_database():
    """
    Ensure the seven default scheduling-preference rows exist.
    The SQL tables themselves are created in the Supabase SQL Editor.
    """
    response = (
        supabase.table("scheduling_preferences")
        .select("day_of_week")
        .execute()
    )

    existing_days = {
        row["day_of_week"]
        for row in (response.data or [])
    }

    missing = [
        row for row in _default_preferences()
        if row["day_of_week"] not in existing_days
    ]

    if missing:
        supabase.table("scheduling_preferences").insert(missing).execute()


# --------------------------------------------------
# LOAD ALL TASKS
# --------------------------------------------------

def load_tasks():
    response = (
        supabase.table("tasks")
        .select("*")
        .order("id")
        .execute()
    )

    return [_task_from_row(row) for row in (response.data or [])]


# --------------------------------------------------
# SAVE / UPSERT TASKS
# --------------------------------------------------

def save_tasks(tasks):
    """
    Insert or update the supplied tasks.

    This deliberately does not delete tasks omitted from the list.
    The Streamlit app calls save_tasks when adding a task; deletions are
    handled explicitly by delete_task().
    """
    if not tasks:
        return

    rows = [_task_to_row(task) for task in tasks]

    supabase.table("tasks").upsert(
        rows,
        on_conflict="id"
    ).execute()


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
    estimated_duration=_UNSET,
):
    payload = {
        "title": title,
        "priority": priority,
        "deadline": serialize_deadline(deadline),
        "completed": bool(completed),
    }

    if category is not None:
        payload["category"] = category

    if estimated_duration is not _UNSET:
        payload["estimated_duration"] = estimated_duration

    response = (
        supabase.table("tasks")
        .update(payload)
        .eq("id", int(task_id))
        .execute()
    )

    return bool(response.data)


# --------------------------------------------------
# DELETE ONE TASK
# --------------------------------------------------

def delete_task(task_id):
    response = (
        supabase.table("tasks")
        .delete()
        .eq("id", int(task_id))
        .execute()
    )

    return bool(response.data)


# --------------------------------------------------
# SEARCH TASKS
# --------------------------------------------------

def search_tasks(keyword):
    response = (
        supabase.table("tasks")
        .select("*")
        .ilike("title", f"%{keyword}%")
        .order("id")
        .execute()
    )

    return [_task_from_row(row) for row in (response.data or [])]


# --------------------------------------------------
# SCHEDULING PREFERENCES
# --------------------------------------------------

def validate_scheduling_preference(
    is_working_day,
    start_time,
    end_time,
    break_duration,
):
    if is_working_day not in (0, 1, False, True):
        raise ValueError("Invalid working day value.")

    if (
        not isinstance(break_duration, int)
        or isinstance(break_duration, bool)
    ):
        raise ValueError("Break duration must be an integer.")

    if not 0 <= break_duration <= 1440:
        raise ValueError(
            "Break duration must be between 0 and 1440 minutes."
        )

    if is_working_day:
        if not start_time or not end_time:
            raise ValueError(
                "Working days require start and end times."
            )

        try:
            start = datetime.strptime(start_time, "%H:%M")
            end = datetime.strptime(end_time, "%H:%M")
        except (ValueError, TypeError):
            raise ValueError("Time must be in HH:MM format.")

        if end <= start:
            raise ValueError(
                "End time must be later than start time."
            )
    else:
        start_time = None
        end_time = None

    return start_time, end_time


def get_scheduling_preferences():
    response = (
        supabase.table("scheduling_preferences")
        .select("*")
        .execute()
    )

    rows = response.data or []
    order = {day: index for index, day in enumerate(DAYS_OF_WEEK)}

    return sorted(
        rows,
        key=lambda row: order.get(row["day_of_week"], len(order))
    )


def update_scheduling_preference(
    day_of_week,
    is_working_day,
    start_time=None,
    end_time=None,
    break_duration=60,
):
    day_of_week = str(day_of_week).strip().capitalize()

    if day_of_week not in DAYS_OF_WEEK:
        raise ValueError("Invalid day of the week.")

    start_time, end_time = validate_scheduling_preference(
        is_working_day,
        start_time,
        end_time,
        break_duration,
    )

    response = (
        supabase.table("scheduling_preferences")
        .update({
            "is_working_day": bool(is_working_day),
            "start_time": start_time,
            "end_time": end_time,
            "break_duration": break_duration,
            "updated_at": _now(),
        })
        .eq("day_of_week", day_of_week)
        .execute()
    )

    return bool(response.data)


def update_all_scheduling_preferences(preferences):
    """
    Update all seven preferences in one upsert request.

    Supabase/PostgreSQL applies the request as one database statement.
    """
    if not isinstance(preferences, dict):
        raise ValueError(
            "Preferences must be supplied as a dictionary."
        )

    normalized = {}

    for day, settings in preferences.items():
        normalized_day = str(day).strip().capitalize()

        if normalized_day not in DAYS_OF_WEEK:
            raise ValueError(
                f"Invalid day of the week: {day}"
            )

        if normalized_day in normalized:
            raise ValueError(
                f"Duplicate preference for {normalized_day}."
            )

        if not isinstance(settings, dict):
            raise ValueError(
                f"Invalid settings for {normalized_day}."
            )

        is_working_day = settings.get("is_working_day")
        start_time = settings.get("start_time")
        end_time = settings.get("end_time")
        break_duration = settings.get("break_duration")

        start_time, end_time = validate_scheduling_preference(
            is_working_day,
            start_time,
            end_time,
            break_duration,
        )

        normalized[normalized_day] = {
            "day_of_week": normalized_day,
            "is_working_day": bool(is_working_day),
            "start_time": start_time,
            "end_time": end_time,
            "break_duration": break_duration,
            "updated_at": _now(),
        }

    missing_days = set(DAYS_OF_WEEK) - set(normalized)

    if missing_days:
        raise ValueError(
            "Missing preferences for: "
            + ", ".join(sorted(missing_days))
        )

    rows = [normalized[day] for day in DAYS_OF_WEEK]

    supabase.table("scheduling_preferences").upsert(
        rows,
        on_conflict="day_of_week",
    ).execute()

    return True


def reset_scheduling_preferences():
    rows = _default_preferences()

    # Preserve the original created_at values for existing rows.
    existing_response = (
        supabase.table("scheduling_preferences")
        .select("day_of_week,created_at")
        .execute()
    )
    created_at_by_day = {
        row["day_of_week"]: row.get("created_at")
        for row in (existing_response.data or [])
    }

    for row in rows:
        old_created_at = created_at_by_day.get(row["day_of_week"])
        if old_created_at:
            row["created_at"] = old_created_at

    supabase.table("scheduling_preferences").upsert(
        rows,
        on_conflict="day_of_week",
    ).execute()

    return True


# --------------------------------------------------
# ONE-TIME SQLITE -> SUPABASE DATA MIGRATION
# --------------------------------------------------

def migrate_sqlite_to_supabase(sqlite_path=DB_NAME):
    """
    Copy existing SQLite tasks and scheduling preferences to Supabase.

    This function is intentionally separate from initialize_database().
    Run it manually once after backing up taskpilot.db.
    It upserts rows and does not delete the SQLite database.
    """
    if not os.path.exists(sqlite_path):
        raise FileNotFoundError(
            f"SQLite database not found: {sqlite_path}"
        )

    connection = sqlite3.connect(sqlite_path)
    connection.row_factory = sqlite3.Row

    try:
        table_names = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }

        migrated_tasks = 0
        migrated_preferences = 0

        if "tasks" in table_names:
            task_rows = connection.execute(
                "SELECT * FROM tasks ORDER BY id"
            ).fetchall()

            tasks = []
            for row in task_rows:
                item = dict(row)
                tasks.append({
                    "id": int(item["id"]),
                    "title": item["title"],
                    "priority": item.get("priority"),
                    "deadline": serialize_deadline(item.get("deadline")),
                    "completed": bool(item.get("completed", 0)),
                    "category": item.get("category") or "Other",
                    "estimated_duration": item.get(
                        "estimated_duration"
                    ),
                })

            if tasks:
                supabase.table("tasks").upsert(
                    tasks,
                    on_conflict="id",
                ).execute()
                migrated_tasks = len(tasks)

        if "scheduling_preferences" in table_names:
            preference_rows = connection.execute(
                "SELECT * FROM scheduling_preferences"
            ).fetchall()

            preferences = []
            for row in preference_rows:
                item = dict(row)
                preferences.append({
                    "day_of_week": item["day_of_week"],
                    "is_working_day": bool(
                        item.get("is_working_day", 0)
                    ),
                    "start_time": item.get("start_time"),
                    "end_time": item.get("end_time"),
                    "break_duration": item.get(
                        "break_duration", 60
                    ),
                    "created_at": item.get("created_at"),
                    "updated_at": item.get("updated_at"),
                })

            if preferences:
                supabase.table(
                    "scheduling_preferences"
                ).upsert(
                    preferences,
                    on_conflict="day_of_week",
                ).execute()
                migrated_preferences = len(preferences)

        return {
            "tasks_migrated": migrated_tasks,
            "preferences_migrated": migrated_preferences,
        }

    finally:
        connection.close()
