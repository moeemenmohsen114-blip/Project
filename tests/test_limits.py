"""US-10 set a monthly limit, US-11 warning at 80 % and alert at 100 %."""
import unittest
from datetime import date
from decimal import Decimal

from budget import ALL_SPENDING, BudgetTracker
from limits import ALERT, OK, WARNING, LimitStatus, limit_level

DEC = date(2026, 12, 1)


class LimitLevelTests(unittest.TestCase):
    """Key rule: warning at 80 % of a limit and alert at 100 %."""

    def check(self, spent, expected):
        self.assertEqual(limit_level(Decimal(spent), Decimal("1000.00")), expected)

    def test_below_80_percent_is_ok(self):
        self.check("0.00", OK)
        self.check("799.99", OK)

    def test_exactly_80_percent_is_warning(self):
        self.check("800.00", WARNING)

    def test_just_below_100_percent_is_warning(self):
        self.check("999.99", WARNING)

    def test_exactly_100_percent_is_alert(self):
        self.check("1000.00", ALERT)

    def test_over_the_limit_is_alert(self):
        self.check("1500.00", ALERT)


class SetLimitTests(unittest.TestCase):
    """US-10: As a student, I want to set a monthly spending limit."""

    def setUp(self):
        self.tracker = BudgetTracker()

    def test_set_category_limit(self):
        self.tracker.set_limit("1000", "food")
        self.assertEqual(self.tracker.category_limits, {"Food": Decimal("1000.00")})

    def test_set_overall_limit(self):
        self.tracker.set_limit("2500.5")
        self.assertEqual(self.tracker.overall_limit, Decimal("2500.50"))

    def test_bad_limit_is_rejected(self):
        with self.assertRaises(ValueError):
            self.tracker.set_limit("0", "Food")
        with self.assertRaises(ValueError):
            self.tracker.set_limit("100", "Gym")

    def test_remove_limits(self):
        self.tracker.set_limit("1000", "Food")
        self.tracker.set_limit("3000")
        self.tracker.remove_limit("Food")
        self.tracker.remove_limit()
        self.assertEqual(self.tracker.limit_statuses("2026-12"), [])

    def test_limit_with_no_spending_is_ok(self):
        self.tracker.set_limit("1000", "Food")
        [status] = self.tracker.limit_statuses("2026-12")
        self.assertEqual((status.spent, status.level), (Decimal("0.00"), OK))


class WarningTests(unittest.TestCase):
    """US-11 / sample story: set a monthly food limit so that I am warned before I overspend."""

    def setUp(self):
        self.tracker = BudgetTracker()
        self.tracker.set_limit("1000", "Food")

    def test_food_limit_story(self):
        self.tracker.add_expense("700", "Food", DEC)
        self.assertEqual(self.tracker.warnings("2026-12"), [])

        self.tracker.add_expense("100", "Food", DEC)  # now 80 %
        [warning] = self.tracker.warnings("2026-12")
        self.assertEqual((warning.name, warning.level), ("Food", WARNING))

        self.tracker.add_expense("200", "Food", DEC)  # now 100 %
        [alert] = self.tracker.warnings("2026-12")
        self.assertEqual(alert.level, ALERT)

    def test_other_categories_do_not_count(self):
        self.tracker.add_expense("5000", "Rent", DEC)
        self.assertEqual(self.tracker.warnings("2026-12"), [])

    def test_other_months_do_not_count(self):
        self.tracker.add_expense("950", "Food", date(2026, 11, 20))
        self.assertEqual(self.tracker.warnings("2026-12"), [])

    def test_overall_limit_counts_all_categories(self):
        self.tracker.set_limit("1000")
        self.tracker.add_expense("500", "Rent", DEC)
        self.tracker.add_expense("350", "Transport", DEC)
        [warning] = self.tracker.warnings("2026-12")
        self.assertEqual((warning.name, warning.spent), (ALL_SPENDING, Decimal("850.00")))


class LimitMessageTests(unittest.TestCase):
    def test_messages(self):
        ok = LimitStatus("Food", Decimal("100.00"), Decimal("1000.00"))
        warning = LimitStatus("Food", Decimal("850.00"), Decimal("1000.00"))
        alert = LimitStatus("Food", Decimal("1200.00"), Decimal("1000.00"))

        self.assertEqual(ok.message(), "Food: 100.00 EGP of 1,000.00 EGP (10.0%)")
        self.assertIn("WARNING", warning.message())
        self.assertIn("150.00 EGP left", warning.message())
        self.assertIn("ALERT", alert.message())
        self.assertIn("(120.0%)", alert.message())

    def test_percent_shown_never_disagrees_with_level(self):
        # Rounding to nearest would show 80.0 % while still OK, and 100.0 % while not yet ALERT.
        just_under_warning = LimitStatus("Food", Decimal("799.99"), Decimal("1000.00"))
        just_under_alert = LimitStatus("Food", Decimal("999.99"), Decimal("1000.00"))

        self.assertEqual((just_under_warning.level, just_under_warning.percent), (OK, Decimal("79.9")))
        self.assertEqual((just_under_alert.level, just_under_alert.percent), (WARNING, Decimal("99.9")))
        self.assertIn("(99.9%)", just_under_alert.message())


if __name__ == "__main__":
    unittest.main()
