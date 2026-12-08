"""US-01 add, US-02 edit, US-03 delete, US-04 list transactions."""
import unittest
from datetime import date
from decimal import Decimal

from budget import INCOME_CATEGORY, BudgetTracker
from models import EXPENSE, INCOME

DEC_1 = date(2026, 12, 1)
DEC_5 = date(2026, 12, 5)
NOV_30 = date(2026, 11, 30)


class AddTransactionTests(unittest.TestCase):
    """US-01: As a student, I want to add an income or expense transaction in EGP."""

    def setUp(self):
        self.tracker = BudgetTracker()

    def test_add_expense_stores_all_fields(self):
        t = self.tracker.add_expense("45.5", "Food", DEC_1, "  koshary ")
        self.assertEqual(t.kind, EXPENSE)
        self.assertEqual(t.amount, Decimal("45.50"))
        self.assertEqual(t.category, "Food")
        self.assertEqual(t.date, DEC_1)
        self.assertEqual(t.note, "koshary")
        self.assertEqual(self.tracker.transactions, [t])

    def test_add_income_uses_income_category(self):
        t = self.tracker.add_income(2000, DEC_1, "pocket money")
        self.assertEqual(t.kind, INCOME)
        self.assertEqual(t.category, INCOME_CATEGORY)

    def test_ids_are_unique_and_increase(self):
        first = self.tracker.add_income(100, DEC_1)
        second = self.tracker.add_expense(10, "Food", DEC_1)
        self.assertEqual((first.id, second.id), (1, 2))

    def test_date_defaults_to_today(self):
        t = self.tracker.add_expense(10, "Food")
        self.assertEqual(t.date, date.today())

    def test_invalid_amount_saves_nothing(self):
        with self.assertRaises(ValueError):
            self.tracker.add_expense("-20", "Food", DEC_1)
        self.assertEqual(self.tracker.transactions, [])


class EditTransactionTests(unittest.TestCase):
    """US-02: As a student, I want to edit a transaction, so that I can fix mistakes."""

    def setUp(self):
        self.tracker = BudgetTracker()
        self.expense = self.tracker.add_expense("30", "Food", DEC_1, "lunch")
        self.income = self.tracker.add_income("500", DEC_1)

    def test_edit_amount_keeps_two_decimals(self):
        self.tracker.edit(self.expense.id, amount="35.456")
        self.assertEqual(self.expense.amount, Decimal("35.46"))

    def test_edit_category_date_and_note(self):
        self.tracker.edit(self.expense.id, category="transport", on_date=DEC_5, note=" bus ")
        self.assertEqual(self.expense.category, "Transport")
        self.assertEqual(self.expense.date, DEC_5)
        self.assertEqual(self.expense.note, "bus")

    def test_fields_not_given_stay_the_same(self):
        self.tracker.edit(self.expense.id, note="dinner")
        self.assertEqual(self.expense.amount, Decimal("30.00"))
        self.assertEqual(self.expense.category, "Food")
        self.assertEqual(self.expense.date, DEC_1)

    def test_bad_amount_changes_nothing(self):
        with self.assertRaises(ValueError):
            self.tracker.edit(self.expense.id, amount="abc", note="changed")
        self.assertEqual(self.expense.note, "lunch")

    def test_unknown_category_changes_nothing(self):
        with self.assertRaises(ValueError):
            self.tracker.edit(self.expense.id, amount="99", category="Gym")
        self.assertEqual(self.expense.amount, Decimal("30.00"))

    def test_income_category_cannot_change(self):
        with self.assertRaises(ValueError):
            self.tracker.edit(self.income.id, category="Food")

    def test_unknown_id_raises(self):
        with self.assertRaises(ValueError):
            self.tracker.edit(999, amount="1")


class DeleteTransactionTests(unittest.TestCase):
    """US-03: As a student, I want to delete a transaction, so that wrong entries disappear."""

    def setUp(self):
        self.tracker = BudgetTracker()
        self.keep = self.tracker.add_expense(10, "Food", DEC_1)
        self.remove = self.tracker.add_expense(20, "Food", DEC_1)

    def test_delete_removes_only_that_transaction(self):
        self.tracker.delete(self.remove.id)
        self.assertEqual(self.tracker.transactions, [self.keep])

    def test_delete_unknown_id_raises(self):
        with self.assertRaises(ValueError):
            self.tracker.delete(999)

    def test_ids_are_not_reused_after_delete(self):
        self.tracker.delete(self.remove.id)
        new = self.tracker.add_expense(5, "Food", DEC_1)
        self.assertEqual(new.id, 3)


class ListTransactionTests(unittest.TestCase):
    """US-04: As a student, I want to see my transactions sorted by date."""

    def setUp(self):
        self.tracker = BudgetTracker()
        self.old = self.tracker.add_expense(10, "Food", NOV_30)
        self.newest = self.tracker.add_expense(20, "Food", DEC_5)
        self.middle = self.tracker.add_expense(30, "Food", DEC_1)

    def test_newest_first(self):
        self.assertEqual(self.tracker.list_transactions(), [self.newest, self.middle, self.old])

    def test_same_day_latest_entry_first(self):
        later = self.tracker.add_expense(40, "Food", DEC_5)
        self.assertEqual(self.tracker.list_transactions()[:2], [later, self.newest])

    def test_filter_by_month(self):
        self.assertEqual(self.tracker.list_transactions("2026-11"), [self.old])

    def test_empty_month(self):
        self.assertEqual(self.tracker.list_transactions("2025-01"), [])


if __name__ == "__main__":
    unittest.main()
