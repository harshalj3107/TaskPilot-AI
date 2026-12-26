
from datetime import date, timedelta

from scheduler import prioritize_tasks


def run_priority_tests():
    today = date(2026, 12, 26)

    tasks = [
        {
            "title": "Low Priority Overdue",
            "priority": "Low",
            "deadline": (today - timedelta(days=1)).isoformat(),
        },
        {
            "title": "Due Today",
            "priority": "Low",
            "deadline": today.isoformat(),
        },
        {
            "title": "Due in Two Days",
            "priority": "Low",
            "deadline": (today + timedelta(days=2)).isoformat(),
        },
        {
            "title": "Due in Seven Days",
            "priority": "Low",
            "deadline": (today + timedelta(days=7)).isoformat(),
        },
        {
            "title": "High Priority No Deadline",
            "priority": "High",
            "deadline": None,
        },
        {
            "title": "Medium Priority No Deadline",
            "priority": "Medium",
            "deadline": None,
        },
        {
            "title": "Completed Task",
            "priority": "High",
            "deadline": (today - timedelta(days=1)).isoformat(),
            "completed": True,
        },
    ]

    result = prioritize_tasks(tasks, today=today)

    titles = [task["title"] for task in result]

    print("\n===== PRIORITY ENGINE TESTS =====")

    expected_order = [
        "Low Priority Overdue",
        "Due Today",
        "Due in Two Days",
        "Due in Seven Days",
        "High Priority No Deadline",
        "Medium Priority No Deadline",
    ]

    assert titles == expected_order
    print("PASS: Deadline urgency ordering.")

    assert "Completed Task" not in titles
    print("PASS: Completed tasks excluded.")

    assert len(result) == 6
    print("PASS: Correct pending task count.")

    # Deterministic tie-breaking
    tied_tasks = [
        {"title": "Zebra", "priority": "High"},
        {"title": "Apple", "priority": "High"},
        {"title": "Mango", "priority": "High"},
    ]

    first = prioritize_tasks(tied_tasks, today=today)
    second = prioritize_tasks(tied_tasks, today=today)

    first_order = [task["title"] for task in first]
    second_order = [task["title"] for task in second]

    assert first_order == second_order
    assert first_order == ["Apple", "Mango", "Zebra"]

    print("PASS: Deterministic tie-breaking.")

    print("\nALL PRIORITY TESTS PASSED!")


if __name__ == "__main__":
    run_priority_tests()
