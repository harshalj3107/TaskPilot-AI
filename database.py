
import os
from datetime import date, datetime

from dotenv import load_dotenv


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

load_dotenv(override=True)

SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip()
SUPABASE_PUBLISHABLE_KEY = os.getenv(
    "SUPABASE_PUBLISHABLE_KEY", ""
).strip()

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


def validate_supabase_config():
    """Validate public application configuration."""
    if not SUPABASE_URL or not SUPABASE_PUBLISHABLE_KEY:
        raise RuntimeError(
            "Missing Supabase configuration. Set "
            "SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY."
        )

    if not SUPABASE_PUBLISHABLE_KEY.startswith("sb_publishable_"):
        raise RuntimeError(
            "Use your Supabase Publishable key for the application. "
            "Do not use the Secret key here."
        )


def validate_user_context(client, user_id):
    """Require an authenticated Supabase client and user UUID."""
    if client is None or not user_id:
        raise ValueError(
            "An authenticated Supabase client and user ID are required."
        )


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


def _now():
    return datetime.now().isoformat(timespec="seconds")


def _default_preferences(user_id):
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
            "user_id": user_id,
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
# INITIALIZE USER DATABASE
# --------------------------------------------------

def initialize_database(client, user_id):
    """
    Create missing default scheduling preferences
    for the authenticated user only.
    """
    validate_user_context(client, user_id)

    response = (
        client.table("scheduling_preferences")
        .select("day_of_week")
        .eq("user_id", user_id)
        .execute()
    )

    existing_days = {
        row["day_of_week"]
        for row in (response.data or [])
    }

    missing = [
        row
        for row in _default_preferences(user_id)
        if row["day_of_week"] not in existing_days
    ]

    if missing:
        client.table("scheduling_preferences").insert(
            missing
        ).execute()


# --------------------------------------------------
# TASKS
# --------------------------------------------------

def load_tasks(client, user_id):
    validate_user_context(client, user_id)

    response = (
        client.table("tasks")
        .select("*")
        .eq("user_id", user_id)
        .order("id")
        .execute()
    )

    return [
        _task_from_row(row)
        for row in (response.data or [])
    ]


def add_task(client, user_id, task):
    """
    Insert one task for the authenticated user.
    The database generates the task ID.
    """
    validate_user_context(client, user_id)

    payload = {
        "user_id": user_id,
        "title": task["title"],
        "priority": task.get("priority"),
        "deadline": serialize_deadline(task.get("deadline")),
        "completed": bool(task.get("completed", False)),
        "category": task.get("category") or "Other",
        "estimated_duration": task.get("estimated_duration"),
    }

    response = (
        client.table("tasks")
        .insert(payload)
        .execute()
    )

    if not response.data:
        raise RuntimeError("Task could not be created.")

    return _task_from_row(response.data[0])


def update_task(
    client,
    user_id,
    task_id,
    title,
    priority,
    deadline,
    completed,
    category=None,
    estimated_duration=_UNSET,
):
    validate_user_context(client, user_id)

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
        client.table("tasks")
        .update(payload)
        .eq("id", int(task_id))
        .eq("user_id", user_id)
        .execute()
    )

    return bool(response.data)


def delete_task(client, user_id, task_id):
    validate_user_context(client, user_id)

    response = (
        client.table("tasks")
        .delete()
        .eq("id", int(task_id))
        .eq("user_id", user_id)
        .execute()
    )

    return bool(response.data)


def search_tasks(client, user_id, keyword):
    validate_user_context(client, user_id)

    response = (
        client.table("tasks")
        .select("*")
        .eq("user_id", user_id)
        .ilike("title", f"%{keyword}%")
        .order("id")
        .execute()
    )

    return [
        _task_from_row(row)
        for row in (response.data or [])
    ]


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


def get_scheduling_preferences(client, user_id):
    validate_user_context(client, user_id)

    response = (
        client.table("scheduling_preferences")
        .select("*")
        .eq("user_id", user_id)
        .execute()
    )

    rows = response.data or []
    order = {
        day: index
        for index, day in enumerate(DAYS_OF_WEEK)
    }

    return sorted(
        rows,
        key=lambda row: order.get(
            row["day_of_week"],
            len(order),
        ),
    )


def update_scheduling_preference(
    client,
    user_id,
    day_of_week,
    is_working_day,
    start_time=None,
    end_time=None,
    break_duration=60,
):
    validate_user_context(client, user_id)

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
        client.table("scheduling_preferences")
        .update({
            "is_working_day": bool(is_working_day),
            "start_time": start_time,
            "end_time": end_time,
            "break_duration": break_duration,
            "updated_at": _now(),
        })
        .eq("user_id", user_id)
        .eq("day_of_week", day_of_week)
        .execute()
    )

    return bool(response.data)


def update_all_scheduling_preferences(
    client,
    user_id,
    preferences,
):
    validate_user_context(client, user_id)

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
            "user_id": user_id,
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

    rows = [
        normalized[day]
        for day in DAYS_OF_WEEK
    ]

    client.table("scheduling_preferences").upsert(
        rows,
        on_conflict="user_id,day_of_week",
    ).execute()

    return True


def reset_scheduling_preferences(client, user_id):
    validate_user_context(client, user_id)

    rows = _default_preferences(user_id)

    existing_response = (
        client.table("scheduling_preferences")
        .select("day_of_week,created_at")
        .eq("user_id", user_id)
        .execute()
    )

    created_at_by_day = {
        row["day_of_week"]: row.get("created_at")
        for row in (existing_response.data or [])
    }

    for row in rows:
        old_created_at = created_at_by_day.get(
            row["day_of_week"]
        )

        if old_created_at:
            row["created_at"] = old_created_at

    client.table("scheduling_preferences").upsert(
        rows,
        on_conflict="user_id,day_of_week",
    ).execute()

    return True
