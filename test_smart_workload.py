
from datetime import date

from scheduler import generate_schedule


preferences = [
    {
        "day_of_week": day,
        "is_working_day": 1 if day in [
            "Monday", "Tuesday", "Wednesday"
        ] else 0,
        "start_time": "09:00",
        "end_time": "18:00",
        "break_duration": 60,
    }
    for day in [
        "Monday", "Tuesday", "Wednesday",
        "Thursday", "Friday", "Saturday", "Sunday"
    ]
]


def make_task(task_id, duration):
    return {
        "id": task_id,
        "title": f"Task {task_id}",
        "priority": "Medium",
        "deadline": None,
        "completed": False,
        "estimated_duration": duration,
    }


def run_tests():

    print("\n===== SMART WORKLOAD TESTS =====")

    tasks = [
        make_task(1, 120),
        make_task(2, 120),
        make_task(3, 120),
        make_task(4, 120),
        make_task(5, 120),
        make_task(6, 120),
    ]

    result = generate_schedule(
        tasks=tasks,
        preferences=preferences,
        start_date=date(2026, 12, 28),
        max_days=3,
    )

    daily_load = {}

    for task in result["schedule"]:
        day = task["date"]
        daily_load[day] = (
            daily_load.get(day, 0) + task["duration"]
        )

    assert len(result["schedule"]) == 6
    print("PASS: All tasks scheduled.")

    assert len(set(daily_load.values())) == 1
    print("PASS: Equal tasks evenly distributed.")

    assert max(daily_load.values()) <= 480
    print("PASS: Daily capacity respected.")

    assert not result["validation_errors"]
    print("PASS: Schedule validation successful.")

    # Determinism test.
    second_result = generate_schedule(
        tasks=tasks,
        preferences=preferences,
        start_date=date(2026, 12, 28),
        max_days=3,
    )

    assert result["schedule"] == second_result["schedule"]
    print("PASS: Workload scheduling is deterministic.")

    print("\nALL SMART WORKLOAD TESTS PASSED!")


if __name__ == "__main__":
    run_tests()
