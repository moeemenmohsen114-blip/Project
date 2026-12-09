"""Money helpers.

Key rule: amounts are stored with exactly 2 decimals.
We use Decimal instead of float, because float cannot store values like 0.10
exactly (0.1 + 0.2 == 0.30000000000000004 with floats).
"""
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

CENT = Decimal("0.01")


def to_money(value) -> Decimal:
    """Turn input like '12.5', 7 or ' 3.1 ' into a positive Decimal with 2 decimals.

    Raises ValueError if the value is not a number or is not greater than zero.
    """
    try:
        amount = Decimal(str(value).strip())
    except InvalidOperation:
        raise ValueError(f"'{value}' is not a valid amount") from None

    if not amount.is_finite():
        raise ValueError("Amount must be a real number")

    try:
        amount = amount.quantize(CENT, rounding=ROUND_HALF_UP)
    except InvalidOperation:
        # Decimal can hold only 28 digits, so a value like 1e30 cannot get 2 decimals.
        raise ValueError("Amount is too large") from None
    if amount <= 0:
        raise ValueError("Amount must be greater than zero")
    return amount


def format_egp(amount: Decimal) -> str:
    """Show an amount the way a student reads it: 1,234.50 EGP"""
    return f"{amount:,.2f} EGP"
