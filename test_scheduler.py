
from datetime import date

from scheduler import (
    generate_schedule,
    format_schedule,
)

preferences = []

for day in [
    "Monday", "Tuesday", "Wednesday",
    "Thursday", "Friday", "Saturday", "Sunday"
]:
    preferences.append({
        "day_of_week": day,
        "is_working_day": 1 if day in ["Monday", "Tuesday"] else 0,
        "start_time": "09:00",
        "end_time": "18:00",
        "break_duration": 60,
    })


tasks = [
    {
        "id": 1,
        "title": "Digital Electronics",
        "priority": "High",
        "deadline": None,
        "completed": False,
        "estimated_duration": 120,
    },
    {
        "id": 2,
        "title": "Verilog Practice",
        "priority": "High",
        "deadline": None,
        "completed": False,
        "estimated_duration": 120,
    },
    {
        "id": 3,
        "title": "VLSI Assignment",
        "priority": "Medium",
        "deadline": None,
        "completed": False,
        "estimated_duration": 120,
    },
    {
        "id": 4,
        "title": "Project Research",
        "priority": "Medium",
        "deadline": None,
        "completed": False,
        "estimated_duration": 120,
    },
    {
        "id": 5,
        "title": "Revision",
        "priority": "Low",
        "deadline": None,
        "completed": False,
        "estimated_duration": 120,
    },
    {
        "id": 6,
        "title": "Completed Task",
        "priority": "High",
        "deadline": None,
        "completed": True,
        "estimated_duration": 60,
    },
    {
        "id": 7,
        "title": "AI Estimated Task",
        "priority": "Medium",
        "deadline": None,
        "completed": False,
        "estimated_duration": None,
    },
    {
        "id": 8,
        "title": "Missing Duration Task",
        "priority": "Low",
        "deadline": None,
        "completed": False,
        "estimated_duration": None,
    },
]


result = generate_schedule(
    tasks=tasks,
    preferences=preferences,
    start_date=date(2026, 12, 28),
    max_days=14,
    duration_estimates={
        7: 30
    },
)

print("\n===== GENERATED SCHEDULE =====")
print(format_schedule(result))

print("\n===== TEST RESULTS =====")

assert len(result["schedule"]) == 6
print("PASS: Six tasks scheduled.")

assert len(result["unscheduled"]) == 1
print("PASS: Missing-duration task identified.")

assert all(
    item["title"] != "Completed Task"
    for item in result["schedule"]
)
print("PASS: Completed tasks excluded.")

assert any(
    item["duration_source"] == "AI estimate"
    for item in result["schedule"]
)
print("PASS: AI-estimated duration identified.")

assert not result["validation_errors"]
print("PASS: No scheduling conflicts.")

working_dates = [
    "2026-12-28",
    "2026-12-29",
    "2027-01-04",
    "2027-01-05",
]

assert all(
    item["date"] in working_dates
    for item in result["schedule"]
)

assert all(
    date.fromisoformat(item["date"]).weekday() in [0, 1]
    for item in result["schedule"]
)

print("PASS: Non-working days excluded.")

assert any(
    item["start"] == "13:00" and item["end"] == "14:00"
    for item in result["breaks"]
)
print("PASS: Break correctly allocated.")

print("\nALL TESTS COMPLETED SUCCESSFULLY!")
