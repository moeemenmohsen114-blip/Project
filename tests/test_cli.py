"""Acceptance tests: drive the real menu with typed answers, like a student would."""
import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import main
from storage import load


class CliTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.folder.name, "budget.json")

    def tearDown(self):
        self.folder.cleanup()

    def run_app(self, *answers):
        """Run main() with these typed answers and return everything it printed."""
        output = io.StringIO()
        with patch("builtins.input", side_effect=list(answers)), redirect_stdout(output):
            main.main(self.path)
        return output.getvalue()

    def test_full_session_uses_every_menu_option(self):
        output = self.run_app(
            "8", "Gym",                      # add category
            "2", "3000", "", "pocket money", # add income (#1)
            "1", "250.5", "1", "", "lunch",  # add expense in category 1 = Food (#2)
            "7", "1", "300",                 # Food limit 300 -> 83.5 % -> warning
            "7", "", "5000",                 # limit on all spending
            "3",                             # list
            "6",                             # summary
            "4", "2", "260", "", "", "",     # edit #2: amount only
            "4", "1", "", "", "salary",      # edit income: no category question
            "5", "1", "n",                   # delete -> answer no
            "5", "1", "y",                   # delete -> answer yes
            "9", "2020-01",                  # switch month
            "3",                             # empty month
            "0",
        )
        self.assertIn("Category 'Gym' added.", output)
        self.assertIn("WARNING: Food is close to the limit", output)
        self.assertIn("Spending by category:", output)
        self.assertIn("Kept.", output)
        self.assertIn("Deleted.", output)
        self.assertIn("No transactions in 2020-01 yet.", output)

        saved = load(self.path)  # US-12: everything was saved
        [expense] = saved.transactions
        self.assertEqual(str(expense.amount), "260.00")
        self.assertIn("Gym", saved.categories)

    def test_huge_amount_shows_an_error_instead_of_crashing(self):
        output = self.run_app("1", "1e30", "0")
        self.assertIn("Error: Amount is too large", output)
        self.assertIn("Goodbye!", output)

    def test_mistakes_show_an_error_and_the_app_keeps_running(self):
        output = self.run_app(
            "1", "abc",                  # bad amount
            "1", "10", "Pizza", "", "",  # unknown category
            "4", "x",                    # bad id
            "4", "99",                   # id that does not exist
            "2", "10", "yesterday",      # bad date
            "9", "december",             # bad month
            "42",                        # not on the menu
            "0",
        )
        self.assertIn("Error: 'abc' is not a valid amount", output)
        self.assertIn("Error: Unknown category 'Pizza'", output)
        self.assertIn("Error: Please type the transaction number", output)
        self.assertIn("Error: No transaction with id 99", output)
        self.assertIn("Error: Date must look like", output)
        self.assertIn("Error: Month must look like", output)
        self.assertIn("Please choose a number from the menu.", output)
        self.assertIn("Goodbye!", output)

    def test_bad_date_while_editing(self):
        output = self.run_app("2", "10", "", "", "4", "1", "", "31-12-2026", "0")
        self.assertIn("Error: Date must look like", output)

    def test_warning_is_shown_at_start_up(self):
        self.run_app("7", "", "100", "1", "90", "1", "", "", "0")
        output = self.run_app("0")
        self.assertIn("WARNING: All spending", output.splitlines()[0])

    def test_damaged_file_message(self):
        with open(self.path, "w", encoding="utf-8") as file:
            file.write("{broken")
        output = self.run_app()
        self.assertIn("the file is damaged", output)


if __name__ == "__main__":
    unittest.main()
