
import os
import tempfile
import unittest
from unittest.mock import patch

import database


class SchedulingPreferenceTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(
            self.temp_dir.name,
            "test_taskpilot.db"
        )

        self.db_patch = patch.object(
            database,
            "DB_NAME",
            self.db_path
        )
        self.db_patch.start()

        database.initialize_database()

    def tearDown(self):
        self.db_patch.stop()
        self.temp_dir.cleanup()

    def valid_preferences(self):
        preferences = {}

        for day in database.DAYS_OF_WEEK:
            preferences[day] = {
                "is_working_day": True,
                "start_time": "08:30",
                "end_time": "17:30",
                "break_duration": 45,
            }

        preferences["Sunday"] = {
            "is_working_day": False,
            "start_time": None,
            "end_time": None,
            "break_duration": 45,
        }

        return preferences

    def test_valid_bulk_save(self):
        preferences = self.valid_preferences()

        result = database.update_all_scheduling_preferences(
            preferences
        )

        self.assertTrue(result)

        saved = database.get_scheduling_preferences()
        saved_map = {
            item["day_of_week"]: item
            for item in saved
        }

        self.assertEqual(
            saved_map["Monday"]["start_time"],
            "08:30"
        )
        self.assertEqual(
            saved_map["Monday"]["end_time"],
            "17:30"
        )
        self.assertEqual(
            saved_map["Monday"]["break_duration"],
            45
        )

        print("PASS: All seven preferences saved.")

    def test_invalid_preference_rejected(self):
        preferences = self.valid_preferences()

        preferences["Wednesday"]["end_time"] = "07:00"

        with self.assertRaises(ValueError):
            database.update_all_scheduling_preferences(
                preferences
            )

        saved = database.get_scheduling_preferences()
        saved_map = {
            item["day_of_week"]: item
            for item in saved
        }

        self.assertEqual(
            saved_map["Monday"]["start_time"],
            "09:00"
        )

        print("PASS: Invalid preferences rejected.")

    def test_missing_day_rejected(self):
        preferences = self.valid_preferences()
        del preferences["Sunday"]

        with self.assertRaises(ValueError):
            database.update_all_scheduling_preferences(
                preferences
            )

        saved = database.get_scheduling_preferences()

        self.assertEqual(len(saved), 7)

        print("PASS: Missing day rejected.")

    def test_database_failure_rolls_back_every_day(self):
        preferences = self.valid_preferences()

        connection = database.get_connection()

        try:
            connection.execute("""
                CREATE TRIGGER reject_thursday_update
                BEFORE UPDATE ON scheduling_preferences
                WHEN OLD.day_of_week = 'Thursday'
                BEGIN
                    SELECT RAISE(
                        ABORT,
                        'Simulated database failure'
                    );
                END;
            """)
            connection.commit()
        finally:
            connection.close()

        with self.assertRaises(Exception):
            database.update_all_scheduling_preferences(
                preferences
            )

        saved = database.get_scheduling_preferences()
        saved_map = {
            item["day_of_week"]: item
            for item in saved
        }

        for day in database.DAYS_OF_WEEK:
            if day == "Sunday":
                self.assertEqual(
                    saved_map[day]["is_working_day"],
                    0
                )
            else:
                self.assertEqual(
                    saved_map[day]["start_time"],
                    "09:00"
                )
                self.assertEqual(
                    saved_map[day]["break_duration"],
                    60
                )

        print("PASS: Failed bulk save rolled back completely.")

    def test_preferences_persist(self):
        preferences = self.valid_preferences()

        database.update_all_scheduling_preferences(
            preferences
        )

        saved = database.get_scheduling_preferences()
        saved_map = {
            item["day_of_week"]: item
            for item in saved
        }

        self.assertEqual(
            saved_map["Friday"]["start_time"],
            "08:30"
        )

        print("PASS: Saved preferences persist in SQLite.")

    def test_reset_restores_defaults(self):
        database.update_all_scheduling_preferences(
            self.valid_preferences()
        )

        database.reset_scheduling_preferences()

        saved = database.get_scheduling_preferences()
        saved_map = {
            item["day_of_week"]: item
            for item in saved
        }

        for day in database.DAYS_OF_WEEK:
            self.assertEqual(
                saved_map[day]["break_duration"],
                60
            )

            if day == "Sunday":
                self.assertEqual(
                    saved_map[day]["is_working_day"],
                    0
                )
                self.assertIsNone(
                    saved_map[day]["start_time"]
                )
                self.assertIsNone(
                    saved_map[day]["end_time"]
                )
            else:
                self.assertEqual(
                    saved_map[day]["is_working_day"],
                    1
                )
                self.assertEqual(
                    saved_map[day]["start_time"],
                    "09:00"
                )
                self.assertEqual(
                    saved_map[day]["end_time"],
                    "18:00"
                )

        print("PASS: Reset restores all default preferences.")


if __name__ == "__main__":
    unittest.main(verbosity=2)
