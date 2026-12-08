"""Key rule: amounts are stored with exactly 2 decimals."""
import unittest
from decimal import Decimal

from money import format_egp, to_money


class ToMoneyTests(unittest.TestCase):
    def test_whole_number_gets_two_decimals(self):
        self.assertEqual(str(to_money("50")), "50.00")

    def test_one_decimal_is_padded(self):
        self.assertEqual(str(to_money("12.5")), "12.50")

    def test_extra_decimals_are_rounded_half_up(self):
        self.assertEqual(str(to_money("10.005")), "10.01")
        self.assertEqual(str(to_money("10.004")), "10.00")

    def test_accepts_numbers_and_ignores_spaces(self):
        self.assertEqual(str(to_money(7)), "7.00")
        self.assertEqual(str(to_money("  3.1 ")), "3.10")

    def test_no_float_errors(self):
        self.assertEqual(to_money("0.1") + to_money("0.2"), Decimal("0.30"))

    def test_rejects_text_and_empty(self):
        for bad in ["abc", "", "12,5"]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                to_money(bad)

    def test_rejects_zero_and_negative(self):
        for bad in ["0", "-5", "0.004"]:  # 0.004 rounds to 0.00
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                to_money(bad)

    def test_rejects_amount_too_large_for_two_decimals(self):
        for bad in ["1e30", "99999999999999999999999999999"]:
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "too large"):
                to_money(bad)

    def test_rejects_infinity_and_nan(self):
        for bad in ["inf", "nan"]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                to_money(bad)


class FormatTests(unittest.TestCase):
    def test_format_egp(self):
        self.assertEqual(format_egp(Decimal("1234.5")), "1,234.50 EGP")


if __name__ == "__main__":
    unittest.main()
