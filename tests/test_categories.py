"""US-05 choose a category, US-06 default categories, US-07 create own categories."""
import unittest
from datetime import date

from budget import DEFAULT_CATEGORIES, BudgetTracker


class DefaultCategoryTests(unittest.TestCase):
    """US-06: default categories ready on first launch."""

    def test_new_tracker_has_default_categories(self):
        tracker = BudgetTracker()
        for name in ["Food", "Transport", "Books"]:
            self.assertIn(name, tracker.categories)

    def test_trackers_do_not_share_the_same_list(self):
        first = BudgetTracker()
        first.add_category("Gym")
        self.assertNotIn("Gym", BudgetTracker().categories)
        self.assertNotIn("Gym", DEFAULT_CATEGORIES)


class ChooseCategoryTests(unittest.TestCase):
    """US-05: choose a category for each transaction."""

    def setUp(self):
        self.tracker = BudgetTracker()

    def test_expense_needs_a_known_category(self):
        with self.assertRaises(ValueError):
            self.tracker.add_expense(10, "Gym", date(2026, 12, 1))

    def test_category_name_ignores_case_and_spaces(self):
        t = self.tracker.add_expense(10, "  fOOd ", date(2026, 12, 1))
        self.assertEqual(t.category, "Food")


class CreateCategoryTests(unittest.TestCase):
    """US-07: create my own categories."""

    def test_reserved_names_are_refused(self):
        # "Income" would mix with real income, "All spending" with the overall limit.
        for name in ["Income", " all spending "]:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "reserved"):
                BudgetTracker().add_category(name)

    def setUp(self):
        self.tracker = BudgetTracker()

    def test_new_category_can_be_used(self):
        self.tracker.add_category("Gym")
        t = self.tracker.add_expense(300, "gym", date(2026, 12, 1))
        self.assertEqual(t.category, "Gym")

    def test_name_is_trimmed(self):
        self.assertEqual(self.tracker.add_category("  Coffee  "), "Coffee")

    def test_duplicate_is_rejected(self):
        with self.assertRaises(ValueError):
            self.tracker.add_category("FOOD")

    def test_empty_name_is_rejected(self):
        with self.assertRaises(ValueError):
            self.tracker.add_category("   ")


if __name__ == "__main__":
    unittest.main()
