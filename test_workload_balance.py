
from datetime import date

from scheduler import generate_schedule


preferences = []

for day in [
    "Monday", "Tuesday", "Wednesday",
    "Thursday", "Friday", "Saturday", "Sunday"
]:
    preferences.append({
        "day_of_week": day,
        "is_working_day": 1 if day in [
            "Monday", "Tuesday", "Wednesday"
        ] else 0,
        "start_time": "09:00",
        "end_time": "18:00",
        "break_duration": 60,
    })


tasks = [
    {
        "id": 1,
        "title": "Task A",
        "priority": "High",
        "deadline": None,
        "completed": False,
        "estimated_duration": 120,
    },
    {
        "id": 2,
        "title": "Task B",
        "priority": "Medium",
        "deadline": None,
        "completed": False,
        "estimated_duration": 120,
    },
    {
        "id": 3,
        "title": "Task C",
        "priority": "Low",
        "deadline": None,
        "completed": False,
        "estimated_duration": 120,
    },
    {
        "id": 4,
        "title": "Task D",
        "priority": "Medium",
        "deadline": None,
        "completed": False,
        "estimated_duration": 120,
    },
    {
        "id": 5,
        "title": "Task E",
        "priority": "Low",
        "deadline": None,
        "completed": False,
        "estimated_duration": 120,
    },
    {
        "id": 6,
        "title": "Task F",
        "priority": "Low",
        "deadline": None,
        "completed": False,
        "estimated_duration": 120,
    },
]


result = generate_schedule(
    tasks=tasks,
    preferences=preferences,
    start_date=date(2026, 12, 28),
    max_days=3,
)


daily_load = {}

for item in result["schedule"]:
    daily_load[item["date"]] = (
        daily_load.get(item["date"], 0)
        + item["duration"]
    )


print("\n===== WORKLOAD DISTRIBUTION =====")

for day, minutes in sorted(daily_load.items()):
    print(f"{day}: {minutes} minutes")


assert len(result["schedule"]) == 6
print("PASS: All six tasks scheduled.")

expected_load = {
    "2026-12-28": 240,
    "2026-12-29": 240,
    "2026-12-30": 240,
}

assert daily_load == expected_load, (
    f"Expected balanced workload {expected_load}, "
    f"but received {daily_load}"
)

print("PASS: Workload evenly distributed across three days.")

assert max(daily_load.values()) <= 480
print("PASS: Daily workload stays within capacity.")

assert not result["validation_errors"]
print("PASS: Schedule validation successful.")

print("\nWORKLOAD TESTS COMPLETED!")
