
"""
TaskPilot AI - Deterministic Scheduling Engine
Phase 9.1

This module allocates pending tasks into configured working hours,
respects breaks, deadlines and priorities, and validates the result.
"""

from datetime import date, datetime, time, timedelta


PRIORITY_ORDER = {
    "High": 1,
    "Medium": 2,
    "Low": 3,
}


def parse_date(value):
    """Convert supported date formats into a date object."""

    if value is None or value == "":
        return None

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    return date.fromisoformat(str(value)[:10])


def parse_time(value):
    """Convert HH:MM strings into time objects."""

    if isinstance(value, time):
        return value

    return datetime.strptime(str(value), "%H:%M").time()


def calculate_available_minutes(preference):
    """Calculate usable working minutes after subtracting breaks."""

    if not bool(int(preference.get("is_working_day", 0))):
        return 0

    start = parse_time(preference["start_time"])
    end = parse_time(preference["end_time"])

    start_minutes = start.hour * 60 + start.minute
    end_minutes = end.hour * 60 + end.minute

    break_minutes = int(preference.get("break_duration", 0))

    if end_minutes <= start_minutes:
        raise ValueError("End time must be after start time.")

    if break_minutes < 0:
        raise ValueError("Break duration cannot be negative.")

    available = end_minutes - start_minutes - break_minutes

    if available < 0:
        raise ValueError("Break exceeds available working hours.")

    return available


def analyze_deadline_capacity(
    tasks,
    preferences,
    start_date,
    max_days=60,
):
    """
    Phase 9.4.3 - Analyze available capacity before task deadlines.

    Returns a feasibility report for tasks with known durations.
    This is an advisory analysis and does not modify tasks.
    """

    if not isinstance(start_date, date):
        start_date = parse_date(start_date)

    if max_days < 1:
        raise ValueError("max_days must be at least 1.")

    preference_map = {
        item["day_of_week"]: item
        for item in preferences
    }

    working_capacity = {}

    for offset in range(max_days):

        current_date = start_date + timedelta(days=offset)
        day_name = current_date.strftime("%A")

        preference = preference_map.get(day_name)

        if not preference:
            continue

        capacity = calculate_available_minutes(preference)

        if capacity > 0:
            working_capacity[current_date] = capacity

    reports = []

    for task in tasks:

        if bool(task.get("completed", False)):
            continue

        duration = task.get("estimated_duration")
        deadline = parse_date(task.get("deadline"))

        if duration is None or deadline is None:
            continue

        duration = int(duration)

        if duration <= 0:
            continue

        if deadline < start_date:
            available_capacity = 0
        else:
            available_capacity = sum(
                capacity
                for day, capacity in working_capacity.items()
                if day <= deadline
            )

        reports.append({
            "task_id": task.get("id"),
            "title": task.get("title", "Untitled"),
            "deadline": deadline.isoformat(),
            "required_minutes": duration,
            "available_minutes": available_capacity,
            "individually_feasible": (
                duration <= available_capacity
            ),
        })

    return reports



def prioritize_tasks(tasks, today=None):
    """
    Phase 9.4.1 - Intelligent Priority Engine.

    Ranks pending tasks using:
    1. Deadline urgency
    2. User-defined priority
    3. Deadline date
    4. Priority level
    5. Task title
    6. Task ID

    Higher scores indicate earlier scheduling.
    Results are deterministic.
    """

    today = today or date.today()

    pending = [
        task.copy()
        for task in tasks
        if not bool(task.get("completed", False))
    ]

    priority_points = {
        "High": 300,
        "Medium": 200,
        "Low": 100,
    }

    def calculate_urgency(deadline):

        if deadline is None:
            return 0

        days_remaining = (deadline - today).days

        # Overdue tasks receive maximum urgency.
        # Older overdue deadlines receive a small additional score.
        if days_remaining < 0:
            return 1000 + min(abs(days_remaining), 30)

        # Deadline is today.
        if days_remaining == 0:
            return 800

        # Deadline within two days.
        if days_remaining <= 2:
            return 800 - (days_remaining * 100)

        # Deadline within seven days.
        if days_remaining <= 7:
            return 600 - ((days_remaining - 2) * 40)

        # Deadline within fourteen days.
        if days_remaining <= 14:
            return 400 - ((days_remaining - 7) * (200 / 7))

        # No immediate deadline urgency.
        return 0
    

    def sorting_key(task):

        deadline = parse_date(task.get("deadline"))

        priority = str(
            task.get("priority", "Low")
        ).strip().title()

        if priority not in priority_points:
            priority = "Low"

        urgency_score = calculate_urgency(deadline)

        priority_score = priority_points[priority]

        total_score = urgency_score + priority_score

        deadline_rank = (
            deadline if deadline is not None else date.max
        )

        return (
            -total_score,
            deadline_rank,
            PRIORITY_ORDER[priority],
            str(task.get("title", "")).strip().lower(),
            str(task.get("id", "")),
        )

    return sorted(pending, key=sorting_key)


def generate_schedule(
    tasks,
    preferences,
    start_date=None,
    max_days=60,
    duration_estimates=None,
):
    """
    Generate a deterministic, deadline-aware and workload-balanced schedule.

    User-provided durations take precedence over AI estimates.
    Tasks are allocated to the least-loaded eligible working day.
    """

    start_date = start_date or date.today()
    duration_estimates = duration_estimates or {}

    if not isinstance(start_date, date):
        start_date = parse_date(start_date)

    if max_days < 1:
        raise ValueError("max_days must be at least 1.")

    preference_map = {
        item["day_of_week"]: item
        for item in preferences
    }

    pending = prioritize_tasks(tasks, start_date)

    scheduled = []
    breaks = []
    unscheduled = []
    remaining = []

    # Step 1: Resolve task durations.
    for task in pending:

        task_id = task.get("id")
        user_duration = task.get("estimated_duration")

        if user_duration is not None:
            duration = int(user_duration)
            source = "User-provided"

        elif task_id in duration_estimates:
            duration = int(duration_estimates[task_id])
            source = "AI estimate"

        else:
            unscheduled.append({
                "task_id": task_id,
                "title": task.get("title", "Untitled"),
                "reason": "Duration not specified or estimated.",
            })
            continue

        if duration <= 0:
            unscheduled.append({
                "task_id": task_id,
                "title": task.get("title", "Untitled"),
                "reason": "Duration must be greater than zero.",
            })
            continue

        task["_schedule_duration"] = duration
        task["_duration_source"] = source

        remaining.append(task)

    # Step 2: Prepare available working days and time slots.
    working_days = []

    for day_offset in range(max_days):

        current_date = start_date + timedelta(days=day_offset)
        day_name = current_date.strftime("%A")

        preference = preference_map.get(day_name)

        if not preference:
            continue

        if not bool(int(preference.get("is_working_day", 0))):
            continue

        start = parse_time(preference["start_time"])
        end = parse_time(preference["end_time"])

        available_minutes = calculate_available_minutes(
            preference
        )

        if available_minutes == 0:
            continue

        break_minutes = int(
            preference.get("break_duration", 0)
        )

        start_dt = datetime.combine(current_date, start)
        end_dt = datetime.combine(current_date, end)

        day_breaks = []
        slots = []

        if break_minutes:

            total_minutes = int(
                (end_dt - start_dt).total_seconds() / 60
            )

            break_start = start_dt + timedelta(
                minutes=(total_minutes - break_minutes) / 2
            )

            break_end = break_start + timedelta(
                minutes=break_minutes
            )

            break_item = {
                "date": current_date.isoformat(),
                "start": break_start.strftime("%H:%M"),
                "end": break_end.strftime("%H:%M"),
                "duration": break_minutes,
            }

            breaks.append(break_item)
            day_breaks.append(break_item)

            slot_ranges = [
                (start_dt, break_start),
                (break_end, end_dt),
            ]

        else:
            slot_ranges = [(start_dt, end_dt)]

        for slot_start, slot_end in slot_ranges:

            slots.append({
                "start": slot_start,
                "end": slot_end,
                "cursor": slot_start,
            })

        working_days.append({
            "date": current_date,
            "capacity": available_minutes,
            "load": 0,
            "slots": slots,
        })

    # Step 3: Assign tasks to the least-loaded eligible day.
    for task in remaining:

        duration = task["_schedule_duration"]
        deadline = parse_date(task.get("deadline"))

        eligible_days = []

        for day in working_days:

            current_date = day["date"]

            # Preserve overdue-task handling.
            if deadline and deadline >= start_date:
                if current_date > deadline:
                    continue

            # Ensure at least one continuous slot can fit the task.
            fitting_slots = [
                slot
                for slot in day["slots"]
                if (
                    slot["end"] - slot["cursor"]
                ).total_seconds() / 60 >= duration
            ]

            if not fitting_slots:
                continue

            eligible_days.append((day, fitting_slots))

        if not eligible_days:
            unscheduled.append({
                "task_id": task.get("id"),
                "title": task.get("title", "Untitled"),
                "reason": (
                    "No suitable available time slot before "
                    "the scheduling horizon or task deadline."
                ),
            })
            continue

        
        # Phase 9.4.2 - Smart Workload Balancing

        def workload_score(item):
            day, fitting_slots = item

            # Calculate projected workload after assigning this task.
            projected_load = day["load"] + duration

            projected_utilization = (
                projected_load / day["capacity"]
            )

            current_utilization = (
                day["load"] / day["capacity"]
            )

            return (
                projected_utilization,
                current_utilization,
                day["date"],
            )


        # Select the eligible day with the lowest projected workload.
        # Current utilization and date provide deterministic tie-breaking.
        selected_day, fitting_slots = min(
            eligible_days,
            key=workload_score,
        )


        # Use the first available slot that fits.
        selected_slot = fitting_slots[0]

        task_start = selected_slot["cursor"]

        task_end = task_start + timedelta(
            minutes=duration
        )

        scheduled.append({
            "task_id": task.get("id"),
            "title": task.get("title", "Untitled"),
            "date": selected_day["date"].isoformat(),
            "start": task_start.strftime("%H:%M"),
            "end": task_end.strftime("%H:%M"),
            "duration": duration,
            "duration_source": task["_duration_source"],
            "priority": task.get("priority", "Low"),
            "deadline": (
                deadline.isoformat()
                if deadline else None
            ),
        })

        # Update daily workload and slot availability.
        selected_slot["cursor"] = task_end
        selected_day["load"] += duration

    # Step 4: Generate final summary.
    result = {
        "schedule": scheduled,
        "breaks": breaks,
        "unscheduled": unscheduled,
        "summary": {
            "total_pending": len(pending),
            "scheduled_count": len(scheduled),
            "unscheduled_count": len(unscheduled),
            "total_scheduled_minutes": sum(
                item["duration"] for item in scheduled
            ),
        },
    }

    # Step 5: Validate the generated schedule.
    result["validation_errors"] = validate_schedule(
        scheduled,
        preferences,
        breaks,
    )

    return result



def validate_schedule(schedule, preferences, breaks=None):
    """Check working hours, break conflicts and overlapping tasks."""

    errors = []
    breaks = breaks or []

    preference_map = {
        item["day_of_week"]: item
        for item in preferences
    }

    grouped = {}

    for item in schedule:

        current_date = parse_date(item["date"])
        day_name = current_date.strftime("%A")

        preference = preference_map.get(day_name)

        if not preference:
            errors.append(
                f"No preferences found for {day_name}."
            )
            continue

        if not bool(int(preference.get("is_working_day", 0))):
            errors.append(
                f"{item['title']} is scheduled on a non-working day."
            )
            continue

        start = parse_time(item["start"])
        end = parse_time(item["end"])

        work_start = parse_time(preference["start_time"])
        work_end = parse_time(preference["end_time"])

        if start < work_start or end > work_end or end <= start:
            errors.append(
                f"{item['title']} violates working hours."
            )

        grouped.setdefault(item["date"], []).append(item)

        for break_item in breaks:
            if break_item["date"] != item["date"]:
                continue

            break_start = parse_time(break_item["start"])
            break_end = parse_time(break_item["end"])

            if start < break_end and end > break_start:
                errors.append(
                    f"{item['title']} overlaps with the scheduled break."
                )

    for day, items in grouped.items():

        items.sort(key=lambda item: item["start"])

        for previous, current in zip(items, items[1:]):

            if parse_time(current["start"]) < parse_time(
                previous["end"]
            ):
                errors.append(
                    f"Overlapping tasks on {day}: "
                    f"{previous['title']} and {current['title']}."
                )

    return errors


def format_schedule(result):
    """Create a readable text representation of the timetable."""

    lines = ["TASKPILOT AI - GENERATED SCHEDULE", "=" * 38]

    grouped = {}

    for item in result["schedule"]:
        grouped.setdefault(item["date"], []).append(item)

    for day in sorted(grouped):

        lines.append(f"\n{day}")

        for item in grouped[day]:
            lines.append(
                f"{item['start']} - {item['end']} | "
                f"{item['title']} | "
                f"{item['duration']} min | "
                f"{item['priority']} | "
                f"{item['duration_source']}"
            )

        for break_item in result["breaks"]:
            if break_item["date"] == day:
                lines.append(
                    f"{break_item['start']} - "
                    f"{break_item['end']} | BREAK"
                )

    lines.append("\nSUMMARY")
    lines.append(str(result["summary"]))

    if result["unscheduled"]:
        lines.append("\nUNSCHEDULED TASKS")

        for task in result["unscheduled"]:
            lines.append(
                f"- {task['title']}: {task['reason']}"
            )

    if result["validation_errors"]:
        lines.append("\nVALIDATION ERRORS")

        lines.extend(result["validation_errors"])
    else:
        lines.append("\nValidation: PASSED")

    return "\n".join(lines)
