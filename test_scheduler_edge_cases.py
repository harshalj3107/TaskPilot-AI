from datetime import date

from scheduler import (
    generate_schedule,
    validate_schedule,
    calculate_available_minutes,
)


START_DATE = date(2026, 12, 28)


def make_preferences(working_days=None):
    working_days = working_days or ["Monday", "Tuesday"]

    return [
        {
            "day_of_week": day,
            "is_working_day": 1 if day in working_days else 0,
            "start_time": "09:00",
            "end_time": "18:00",
            "break_duration": 60,
        }
        for day in [
            "Monday", "Tuesday", "Wednesday",
            "Thursday", "Friday", "Saturday", "Sunday"
        ]
    ]


def make_task(task_id, duration, deadline=None):
    return {
        "id": task_id,
        "title": f"Task {task_id}",
        "priority": "Medium",
        "deadline": deadline,
        "completed": False,
        "estimated_duration": duration,
    }


def run_edge_case_tests():

    preferences = make_preferences()

    print("\n===== SCHEDULER EDGE CASE TESTS =====")

    # 1. Zero-duration task
    result = generate_schedule(
        [make_task(1, 0)],
        preferences,
        START_DATE,
        max_days=2,
    )

    assert len(result["schedule"]) == 0
    assert len(result["unscheduled"]) == 1
    print("PASS: Zero-duration task rejected.")

    # 2. Negative-duration task
    result = generate_schedule(
        [make_task(2, -30)],
        preferences,
        START_DATE,
        max_days=2,
    )

    assert len(result["schedule"]) == 0
    assert len(result["unscheduled"]) == 1
    print("PASS: Negative-duration task rejected.")

    # 3. Missing duration
    task = make_task(3, None)

    result = generate_schedule(
        [task],
        preferences,
        START_DATE,
        max_days=2,
    )

    assert len(result["unscheduled"]) == 1
    print("PASS: Missing duration handled.")

    # 4. Task longer than any continuous available slot
    result = generate_schedule(
        [make_task(4, 250)],
        preferences,
        START_DATE,
        max_days=2,
    )

    assert len(result["schedule"]) == 0
    assert len(result["unscheduled"]) == 1
    print("PASS: Oversized continuous task rejected.")

    # 5. Overdue task should be scheduled as early as possible
    result = generate_schedule(
        [
            make_task(
                5,
                120,
                deadline="2026-12-27",
            )
        ],
        preferences,
        START_DATE,
        max_days=2,
    )

    assert len(result["schedule"]) == 1
    assert result["schedule"][0]["date"] == "2026-12-28"
    print("PASS: Overdue task scheduled at earliest opportunity.")

    # 6. Deadline before the next working day
    tuesday_only = make_preferences(["Tuesday"])

    result = generate_schedule(
        [
            make_task(
                6,
                120,
                deadline="2026-12-28",
            )
        ],
        tuesday_only,
        START_DATE,
        max_days=2,
    )

    assert len(result["schedule"]) == 0
    assert len(result["unscheduled"]) == 1
    print("PASS: Deadline-ineligible task left unscheduled.")

    # 7. Non-working days excluded
    result = generate_schedule(
        [make_task(7, 120)],
        make_preferences(["Tuesday"]),
        START_DATE,
        max_days=2,
    )

    assert result["schedule"][0]["date"] == "2026-12-29"
    print("PASS: Non-working days excluded.")

    # 8. Insufficient total scheduling capacity
    tasks = [
        make_task(i, 120)
        for i in range(1, 10)
    ]

    result = generate_schedule(
        tasks,
        preferences,
        START_DATE,
        max_days=2,
    )

    assert len(result["schedule"]) == 8
    assert len(result["unscheduled"]) == 1
    print("PASS: Insufficient capacity handled.")

    # 9. Invalid break duration
    invalid_preference = {
        "is_working_day": 1,
        "start_time": "09:00",
        "end_time": "18:00",
        "break_duration": 600,
    }

    try:
        calculate_available_minutes(invalid_preference)
        assert False, "Expected ValueError."
    except ValueError:
        print("PASS: Excessive break duration rejected.")

    # 10. Deterministic schedule
    tasks = [
        make_task(10, 120),
        make_task(11, 120),
        make_task(12, 120),
    ]

    first = generate_schedule(
        tasks, preferences, START_DATE, max_days=2
    )

    second = generate_schedule(
        tasks, preferences, START_DATE, max_days=2
    )

    assert first["schedule"] == second["schedule"]
    print("PASS: Scheduling is deterministic.")

    # 11. Overlapping tasks detected by validator
    overlapping_schedule = [
        {
            "title": "Task A",
            "date": "2026-12-28",
            "start": "09:00",
            "end": "11:00",
        },
        {
            "title": "Task B",
            "date": "2026-12-28",
            "start": "10:00",
            "end": "12:00",
        },
    ]

    errors = validate_schedule(
        overlapping_schedule,
        preferences,
        [],
    )

    assert any("Overlapping tasks" in error for error in errors)
    print("PASS: Overlapping tasks detected.")

    print("\nALL EDGE CASE TESTS PASSED!")


if __name__ == "__main__":
    run_edge_case_tests()