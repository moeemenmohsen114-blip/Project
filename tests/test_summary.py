"""US-08 monthly summary per category, US-09 switch between months."""
import unittest
from datetime import date
from decimal import Decimal

from budget import BudgetTracker, check_month


class MonthlySummaryTests(unittest.TestCase):
    """US-08: As a student, I want a monthly summary per category."""

    def setUp(self):
        self.tracker = BudgetTracker()
        self.tracker.add_income("3000", date(2026, 12, 1))
        self.tracker.add_expense("100", "Food", date(2026, 12, 2))
        self.tracker.add_expense("50.25", "Food", date(2026, 12, 3))
        self.tracker.add_expense("400", "Transport", date(2026, 12, 4))
        self.tracker.add_expense("999", "Food", date(2026, 11, 30))  # other month

    def test_spending_per_category(self):
        self.assertEqual(
            self.tracker.spending_by_category("2026-12"),
            {"Transport": Decimal("400.00"), "Food": Decimal("150.25")},
        )

    def test_biggest_category_comes_first(self):
        self.assertEqual(list(self.tracker.spending_by_category("2026-12")), ["Transport", "Food"])

    def test_income_is_not_spending(self):
        self.assertNotIn("Income", self.tracker.spending_by_category("2026-12"))

    def test_totals_and_balance(self):
        self.assertEqual(self.tracker.total_income("2026-12"), Decimal("3000.00"))
        self.assertEqual(self.tracker.total_expenses("2026-12"), Decimal("550.25"))
        self.assertEqual(self.tracker.balance("2026-12"), Decimal("2449.75"))

    def test_totals_keep_two_decimals(self):
        tracker = BudgetTracker()
        tracker.add_expense("0.10", "Food", date(2026, 12, 1))
        tracker.add_expense("0.20", "Food", date(2026, 12, 1))
        self.assertEqual(str(tracker.total_expenses("2026-12")), "0.30")


class SwitchMonthTests(unittest.TestCase):
    """US-09: As a student, I want to switch between months."""

    def setUp(self):
        self.tracker = BudgetTracker()
        self.tracker.add_expense("100", "Food", date(2026, 12, 2))
        self.tracker.add_expense("70", "Food", date(2026, 11, 2))

    def test_each_month_has_its_own_totals(self):
        self.assertEqual(self.tracker.total_expenses("2026-12"), Decimal("100.00"))
        self.assertEqual(self.tracker.total_expenses("2026-11"), Decimal("70.00"))

    def test_empty_month_is_zero(self):
        self.assertEqual(str(self.tracker.total_expenses("2025-01")), "0.00")
        self.assertEqual(self.tracker.spending_by_category("2025-01"), {})

    def test_check_month_accepts_and_normalises(self):
        self.assertEqual(check_month("2026-12"), "2026-12")
        self.assertEqual(check_month(" 2026-1 "), "2026-01")

    def test_check_month_rejects_bad_text(self):
        for bad in ["2026-13", "december", "12-2026", ""]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                check_month(bad)


if __name__ == "__main__":
    unittest.main()
