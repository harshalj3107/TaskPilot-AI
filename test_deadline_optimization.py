
from datetime import date

from scheduler import analyze_deadline_capacity


preferences = [
    {
        "day_of_week": day,
        "is_working_day": 1 if day in [
            "Monday", "Tuesday"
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


tasks = [
    {
        "id": 1,
        "title": "Monday Deadline",
        "estimated_duration": 120,
        "deadline": "2026-12-28",
        "completed": False,
    },
    {
        "id": 2,
        "title": "Tuesday Deadline",
        "estimated_duration": 180,
        "deadline": "2026-12-29",
        "completed": False,
    },
    {
        "id": 3,
        "title": "Completed Task",
        "estimated_duration": 120,
        "deadline": "2026-12-28",
        "completed": True,
    },
]


def run_tests():

    print("\n===== DEADLINE OPTIMIZATION TESTS =====")

    reports = analyze_deadline_capacity(
        tasks,
        preferences,
        date(2026, 12, 28),
        max_days=2,
    )

    assert len(reports) == 2
    print("PASS: Completed tasks excluded.")

    monday = reports[0]

    assert monday["available_minutes"] == 480
    assert monday["individually_feasible"] is True
    print("PASS: Monday deadline capacity calculated.")

    tuesday = reports[1]

    assert tuesday["available_minutes"] == 960
    assert tuesday["individually_feasible"] is True
    print("PASS: Tuesday cumulative capacity calculated.")

    print("\nALL DEADLINE OPTIMIZATION TESTS PASSED!")


if __name__ == "__main__":
    run_tests()
