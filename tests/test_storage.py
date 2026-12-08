"""US-12: As a student, I want my data saved between sessions, so that I don't lose it."""
import json
import os
import tempfile
import unittest
from datetime import date
from decimal import Decimal

from budget import BudgetTracker
from storage import load, save


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.folder.name, "budget.json")

    def tearDown(self):
        self.folder.cleanup()

    def make_tracker(self):
        tracker = BudgetTracker()
        tracker.add_category("Gym")
        tracker.add_income("3000", date(2026, 12, 1), "pocket money")
        tracker.add_expense("12.5", "Gym", date(2026, 12, 2), "protein bar")
        tracker.set_limit("1000", "Food")
        tracker.set_limit("2500")
        return tracker

    def test_first_launch_without_file_gives_defaults(self):
        tracker = load(self.path)
        self.assertEqual(tracker.transactions, [])
        self.assertIn("Food", tracker.categories)

    def test_everything_survives_save_and_load(self):
        original = self.make_tracker()
        save(original, self.path)
        loaded = load(self.path)

        self.assertEqual(loaded.transactions, original.transactions)
        self.assertEqual(loaded.categories, original.categories)
        self.assertEqual(loaded.category_limits, {"Food": Decimal("1000.00")})
        self.assertEqual(loaded.overall_limit, Decimal("2500.00"))

    def test_amounts_are_saved_with_two_decimals(self):
        save(self.make_tracker(), self.path)
        with open(self.path, encoding="utf-8") as file:
            data = json.load(file)
        self.assertEqual(data["transactions"][1]["amount"], "12.50")

    def test_ids_continue_after_loading(self):
        save(self.make_tracker(), self.path)
        new = load(self.path).add_expense("5", "Food", date(2026, 12, 3))
        self.assertEqual(new.id, 3)

    def test_no_temporary_file_is_left(self):
        save(self.make_tracker(), self.path)
        self.assertEqual(os.listdir(self.folder.name), ["budget.json"])

    def test_damaged_file_gives_clear_error(self):
        for content in ["{not json", '{"categories": []}', '"just text"']:
            with open(self.path, "w", encoding="utf-8") as file:
                file.write(content)
            with self.subTest(content=content), self.assertRaises(ValueError):
                load(self.path)


if __name__ == "__main__":
    unittest.main()
