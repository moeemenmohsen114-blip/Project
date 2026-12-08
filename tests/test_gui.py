"""GUI tests: open the real window, click buttons and type in fields like a student would.

Pop-up boxes (messagebox) are replaced by fakes so the tests never wait for a click.
If this computer has no screen (or Python was installed without Tkinter), the tests are skipped.
"""
import os
import tempfile
import tkinter as tk
import unittest
from datetime import date
from unittest.mock import patch

try:
    import tkinter as tk

    _root = tk.Tk()
    _root.destroy()
    import gui
except (ImportError, tk.TclError):
    gui = None

from budget import ALL_SPENDING, BudgetTracker
from limits import OK, WARNING
from models import EXPENSE, INCOME
from storage import load

TODAY = date.today()
THIS_MONTH = TODAY.strftime("%Y-%m")


class HelperTests(unittest.TestCase):
    @unittest.skipIf(gui is None, "Tkinter / display not available")
    def test_shift_month_crosses_years(self):
        self.assertEqual(gui.shift_month("2026-12", 1), "2027-01")
        self.assertEqual(gui.shift_month("2026-01", -1), "2025-12")
        self.assertEqual(gui.shift_month("2026-05", 0), "2026-05")

    @unittest.skipIf(gui is None, "Tkinter / display not available")
    def test_month_title(self):
        self.assertEqual(gui.month_title("2026-12"), "December 2026")


@unittest.skipIf(gui is None, "Tkinter / display not available")
class GuiTestCase(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.folder.name, "budget.json")
        self.root = tk.Tk()
        self.root.withdraw()
        self.messagebox = patch("gui.messagebox").start()
        self.tracker = BudgetTracker()
        self.app = gui.BudgetApp(self.root, self.tracker, self.path)

    def tearDown(self):
        patch.stopall()
        self.root.destroy()
        self.folder.cleanup()

    def add(self, kind, amount, category="Food", note=""):
        dialog = self.app.open_add(kind)
        dialog.amount.set(amount)
        if kind == EXPENSE:
            dialog.category.set(category)
        dialog.note.set(note)
        dialog.save()
        return dialog

    def table_rows(self):
        return [self.app.table.item(iid, "values") for iid in self.app.table.get_children()]


class TransactionWindowTests(GuiTestCase):
    def test_empty_month_shows_a_hint(self):
        self.assertEqual(self.table_rows(), [])
        self.assertIn("No transactions", self.app.empty_label.cget("text"))
        self.assertEqual(self.app.card_values["Balance"].cget("text"), "0.00 EGP")

    def test_add_income_and_expense_updates_list_cards_and_file(self):
        self.add(INCOME, "3000", note="pocket money")
        self.add(EXPENSE, "250.5", "Transport", "metro")

        rows = self.table_rows()
        self.assertEqual(len(rows), 2)
        self.assertIn("+ 3,000.00 EGP", [row[3] for row in rows])
        self.assertEqual(self.app.card_values["Expenses"].cget("text"), "250.50 EGP")
        self.assertEqual(self.app.card_values["Balance"].cget("text"), "2,749.50 EGP")
        self.assertIn("saved", self.app.status.get())
        self.assertEqual(len(load(self.path).transactions), 2)  # US-12: saved to the file

    def test_bad_input_shows_error_in_the_dialog_and_keeps_it_open(self):
        dialog = self.add(EXPENSE, "abc")
        self.assertEqual(dialog.error.get(), "'abc' is not a valid amount")
        self.assertTrue(dialog.winfo_exists())
        dialog.amount.set("10")
        dialog.date.set("08/12/2026")
        dialog.save()
        self.assertEqual(dialog.error.get(), "Date must look like 2026-12-01")
        self.assertEqual(self.tracker.transactions, [])

    def test_negative_balance_is_shown_in_red(self):
        self.add(EXPENSE, "50")
        self.assertEqual(self.app.card_values["Balance"].cget("fg"), gui.RED)

    def test_edit_selected_transaction(self):
        self.add(EXPENSE, "100", "Food", "lunch")
        transaction_id = self.tracker.transactions[0].id
        self.app.table.selection_set(str(transaction_id))

        dialog = self.app.open_edit()
        self.assertEqual(dialog.amount.get(), "100.00")
        dialog.amount.set("120")
        dialog.category.set("Books")
        dialog.save()

        edited = self.tracker.get(transaction_id)
        self.assertEqual((str(edited.amount), edited.category), ("120.00", "Books"))
        self.assertIn("Updated", self.app.status.get())

    def test_edit_income_has_no_category_box(self):
        self.add(INCOME, "500")
        self.app.table.selection_set(str(self.tracker.transactions[0].id))
        dialog = self.app.open_edit()
        self.assertFalse(hasattr(dialog, "category_box"))
        dialog.note.set("salary")
        dialog.save()
        self.assertEqual(self.tracker.transactions[0].note, "salary")

    def test_edit_or_delete_without_selection_asks_to_select(self):
        self.assertIsNone(self.app.open_edit())
        self.app.delete_selected()
        self.assertIn("Select a transaction", self.app.status.get())

    def test_delete_asks_first(self):
        self.add(EXPENSE, "10")
        self.app.table.selection_set(str(self.tracker.transactions[0].id))

        self.messagebox.askyesno.return_value = False
        self.app.delete_selected()
        self.assertEqual(len(self.tracker.transactions), 1)

        self.messagebox.askyesno.return_value = True
        self.app.delete_selected()
        self.assertEqual(self.tracker.transactions, [])
        self.assertIn("deleted", self.app.status.get())

    def test_transaction_in_another_month_switches_the_view_there(self):
        dialog = self.app.open_add(EXPENSE)
        dialog.amount.set("10")
        dialog.date.set("2025-03-15")
        dialog.save()
        self.assertEqual(self.app.month, "2025-03")
        self.assertEqual(self.app.month_label.cget("text"), "March 2025")

    def dialogs(self):
        return [w for w in self.root.winfo_children() if isinstance(w, gui.TransactionDialog)]

    def press(self, widget, key):
        self.root.deiconify()
        widget.focus_force()
        self.root.update()
        widget.event_generate(key)
        self.root.update()

    def test_keyboard_shortcuts_open_dialogs(self):
        self.press(self.root, "<Control-e>")
        self.press(self.root, "<Control-i>")
        self.assertEqual(sorted(d.kind for d in self.dialogs()), [EXPENSE, INCOME])

    def test_keys_on_the_list_edit_and_delete(self):
        self.add(EXPENSE, "10")
        self.app.table.selection_set(str(self.tracker.transactions[0].id))
        self.press(self.app.table, "<Return>")
        self.assertEqual(len(self.dialogs()), 1)
        self.dialogs()[0].destroy()

        self.messagebox.askyesno.return_value = True
        self.press(self.app.table, "<Delete>")
        self.assertEqual(self.tracker.transactions, [])

    def test_enter_saves_and_escape_closes_the_dialog(self):
        dialog = self.app.open_add(INCOME)
        dialog.amount.set("25")
        self.press(dialog.amount_entry, "<Return>")
        self.assertEqual(len(self.tracker.transactions), 1)
        dialog = self.app.open_add(INCOME)
        self.press(dialog.amount_entry, "<Escape>")
        self.assertFalse(dialog.winfo_exists())


class MonthNavigationTests(GuiTestCase):
    def test_previous_next_and_back_to_this_month(self):
        self.app.previous_month()
        self.assertEqual(self.app.month, gui.shift_month(THIS_MONTH, -1))
        self.app.next_month()
        self.app.next_month()
        self.assertEqual(self.app.month, gui.shift_month(THIS_MONTH, 1))
        self.app.this_month()
        self.assertEqual(self.app.month, THIS_MONTH)

    def test_each_month_shows_only_its_transactions(self):
        self.add(EXPENSE, "10")
        self.app.next_month()
        self.assertEqual(self.table_rows(), [])


class LimitWindowTests(GuiTestCase):
    def set_limit(self, target, amount):
        self.app.limit_target.set(target)
        self.app.limit_amount.set(amount)
        self.app.set_limit()

    def test_set_category_limit_and_overall_limit(self):
        self.set_limit("Food", "1000")
        self.set_limit(ALL_SPENDING, "2000")
        self.assertEqual(self.tracker.category_limits["Food"], 1000)
        self.assertEqual(self.tracker.overall_limit, 2000)
        self.assertEqual(set(self.app.limits_table.get_children()), {"Food", ALL_SPENDING})
        self.assertEqual(self.app.limit_amount.get(), "")  # field cleared after saving

    def test_bad_limit_shows_message(self):
        self.set_limit("Food", "-5")
        self.assertIn("greater than zero", self.app.limit_message.cget("text"))

    def test_remove_limit(self):
        self.app.remove_limit()
        self.assertIn("Select a limit", self.app.limit_message.cget("text"))

        self.set_limit("Food", "100")
        self.set_limit(ALL_SPENDING, "500")
        for name in ["Food", ALL_SPENDING]:
            self.app.limits_table.selection_set(name)
            self.app.remove_limit()
        self.assertEqual((self.tracker.category_limits, self.tracker.overall_limit), ({}, None))

    def test_warning_popup_and_banner_at_80_percent(self):
        self.set_limit("Food", "1000")
        self.add(EXPENSE, "850")
        self.messagebox.showwarning.assert_called_once()
        self.assertIn("WARNING", self.messagebox.showwarning.call_args.args[1])
        [banner] = self.app.banner.winfo_children()
        self.assertIn("WARNING: Food", banner.cget("text"))

    def test_alert_popup_at_100_percent(self):
        self.set_limit("Food", "1000")
        self.add(EXPENSE, "1000")
        self.messagebox.showerror.assert_called_once()
        self.assertIn("ALERT", self.messagebox.showerror.call_args.args[1])

    def test_no_new_popup_when_level_does_not_get_worse(self):
        self.set_limit("Food", "1000")
        self.add(EXPENSE, "850")
        self.add(EXPENSE, "10")  # still WARNING -> no second pop-up
        self.assertEqual(self.messagebox.showwarning.call_count, 1)
        self.assertEqual(self.app.levels(THIS_MONTH), {"Food": WARNING})

    def test_summary_charts_draw_spending_and_limits(self):
        self.assertTrue(self.app.spending_canvas.find_all())  # "no spending" text
        self.set_limit("Food", "100")
        self.set_limit(ALL_SPENDING, "1000")
        self.add(EXPENSE, "120", "Food")
        self.add(EXPENSE, "30", "Books")
        texts = [self.app.limits_canvas.itemcget(item, "text")
                 for item in self.app.limits_canvas.find_all() if self.app.limits_canvas.type(item) == "text"]
        self.assertIn("120.0%", texts)
        self.assertTrue(any("Limit reached" in text for text in texts))
        self.assertTrue(any("left" in text for text in texts))
        self.assertEqual(self.app.levels(THIS_MONTH)[ALL_SPENDING], OK)


class CategoryWindowTests(GuiTestCase):
    def test_add_category_appears_everywhere(self):
        self.app.new_category.set("Gym")
        self.app.add_category()
        self.assertIn("Gym", self.tracker.categories)
        self.assertIn("   Gym", self.app.category_list.get(0, "end"))
        self.assertIn("Gym", self.app.limit_target_box.cget("values"))
        self.assertEqual(self.app.new_category.get(), "")

    def test_duplicate_category_shows_message(self):
        self.app.new_category.set("food")
        self.app.add_category()
        self.assertIn("already exists", self.app.category_message.cget("text"))


class SavingAndStartTests(GuiTestCase):
    def test_save_error_is_reported(self):
        with patch("gui.save", side_effect=OSError("disk full")):
            self.add(INCOME, "10")
        self.messagebox.showerror.assert_called_once()
        self.assertEqual(self.app.status.get(), "Not saved!")

    def test_main_loads_saved_data(self):
        self.add(INCOME, "10")
        with patch.object(tk.Tk, "mainloop"):
            app = gui.main(self.path)
        self.assertEqual(len(app.tracker.transactions), 1)
        app.root.destroy()

    def test_main_reports_damaged_file(self):
        with open(self.path, "w", encoding="utf-8") as file:
            file.write("not json")
        self.assertIsNone(gui.main(self.path))
        self.messagebox.showerror.assert_called_once()


if __name__ == "__main__":
    unittest.main()
