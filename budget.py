"""Business logic of the Student Budget Tracker.

Every rule of the app lives here, so it can be unit-tested without the menu.
Story numbers (US-01 ...) match docs/PRODUCT_BACKLOG.md.
"""
from datetime import date, datetime
from decimal import Decimal

from limits import OK, LimitStatus
from models import EXPENSE, INCOME, Transaction
from money import to_money

DEFAULT_CATEGORIES = ["Food", "Transport", "Books", "Rent", "Entertainment", "Other"]
INCOME_CATEGORY = "Income"
ALL_SPENDING = "All spending"
ZERO = Decimal("0.00")


def check_month(text: str) -> str:
    """Validate a month like '2026-12' (or '2026-1') and return it as 'YYYY-MM'."""
    try:
        return datetime.strptime(text.strip(), "%Y-%m").strftime("%Y-%m")
    except ValueError:
        raise ValueError("Month must look like 2026-12") from None


class BudgetTracker:
    def __init__(self):
        self.transactions: list[Transaction] = []
        self.categories: list[str] = list(DEFAULT_CATEGORIES)  # US-06
        self.overall_limit: Decimal | None = None
        self.category_limits: dict[str, Decimal] = {}
        self._next_id = 1

    # ------------------------------------------------------------------
    # Categories (US-05, US-06, US-07)
    # ------------------------------------------------------------------
    def add_category(self, name: str) -> str:
        """US-07: create your own category."""
        name = name.strip()
        if not name:
            raise ValueError("Category name cannot be empty")
        if name.lower() in (INCOME_CATEGORY.lower(), ALL_SPENDING.lower()):
            raise ValueError(f"'{name}' is a reserved name, please choose another")
        if self._find_category(name):
            raise ValueError(f"Category '{name}' already exists")
        self.categories.append(name)
        return name

    def _find_category(self, name: str) -> str | None:
        """Find a category ignoring upper/lower case ('food' finds 'Food')."""
        for existing in self.categories:
            if existing.lower() == name.strip().lower():
                return existing
        return None

    def _require_category(self, name: str) -> str:
        found = self._find_category(name)
        if found is None:
            raise ValueError(f"Unknown category '{name}'. Add it first.")
        return found

    # ------------------------------------------------------------------
    # Transactions (US-01 add, US-02 edit, US-03 delete, US-04 list)
    # ------------------------------------------------------------------
    def add_income(self, amount, on_date: date | None = None, note: str = "") -> Transaction:
        return self._add(INCOME, amount, INCOME_CATEGORY, on_date, note)

    def add_expense(self, amount, category: str, on_date: date | None = None, note: str = "") -> Transaction:
        return self._add(EXPENSE, amount, self._require_category(category), on_date, note)

    def _add(self, kind, amount, category, on_date, note) -> Transaction:
        transaction = Transaction(
            id=self._next_id,
            kind=kind,
            amount=to_money(amount),
            category=category,
            date=on_date or date.today(),
            note=note.strip(),
        )
        self._next_id += 1  # ids are never reused, even after a delete
        self.transactions.append(transaction)
        return transaction

    def get(self, transaction_id: int) -> Transaction:
        for transaction in self.transactions:
            if transaction.id == transaction_id:
                return transaction
        raise ValueError(f"No transaction with id {transaction_id}")

    def edit(self, transaction_id: int, amount=None, category=None, on_date=None, note=None) -> Transaction:
        """Change only the fields that are given (None = keep the old value)."""
        transaction = self.get(transaction_id)

        # Check everything first, so a bad value never leaves a half-edited transaction.
        new_amount = transaction.amount if amount is None else to_money(amount)
        new_category = transaction.category
        if category is not None:
            if transaction.kind == INCOME:
                raise ValueError("Income does not have a category")
            new_category = self._require_category(category)

        transaction.amount = new_amount
        transaction.category = new_category
        if on_date is not None:
            transaction.date = on_date
        if note is not None:
            transaction.note = note.strip()
        return transaction

    def delete(self, transaction_id: int) -> None:
        self.transactions.remove(self.get(transaction_id))

    def list_transactions(self, month: str | None = None) -> list[Transaction]:
        """Newest first. Give a month like '2026-12' to see only that month."""
        chosen = [t for t in self.transactions if month is None or t.month == month]
        return sorted(chosen, key=lambda t: (t.date, t.id), reverse=True)

    # ------------------------------------------------------------------
    # Monthly summary (US-08, US-09)
    # ------------------------------------------------------------------
    def _in_month(self, month: str, kind: str) -> list[Transaction]:
        return [t for t in self.transactions if t.month == month and t.kind == kind]

    def total_income(self, month: str) -> Decimal:
        return sum((t.amount for t in self._in_month(month, INCOME)), ZERO)

    def total_expenses(self, month: str) -> Decimal:
        return sum((t.amount for t in self._in_month(month, EXPENSE)), ZERO)

    def balance(self, month: str) -> Decimal:
        return self.total_income(month) - self.total_expenses(month)

    def spending_by_category(self, month: str) -> dict[str, Decimal]:
        """Total spent per category in one month, biggest first."""
        totals: dict[str, Decimal] = {}
        for t in self._in_month(month, EXPENSE):
            totals[t.category] = totals.get(t.category, ZERO) + t.amount
        return dict(sorted(totals.items(), key=lambda item: item[1], reverse=True))

    # ------------------------------------------------------------------
    # Limits and warnings (US-10, US-11)
    # ------------------------------------------------------------------
    def set_limit(self, amount, category: str | None = None) -> Decimal:
        """Set a monthly limit for one category, or for all spending if category is None."""
        amount = to_money(amount)
        if category is None:
            self.overall_limit = amount
        else:
            self.category_limits[self._require_category(category)] = amount
        return amount

    def remove_limit(self, category: str | None = None) -> None:
        if category is None:
            self.overall_limit = None
        else:
            self.category_limits.pop(self._require_category(category), None)

    def limit_statuses(self, month: str) -> list[LimitStatus]:
        statuses = []
        if self.overall_limit is not None:
            statuses.append(LimitStatus(ALL_SPENDING, self.total_expenses(month), self.overall_limit))
        spending = self.spending_by_category(month)
        for category, limit in self.category_limits.items():
            statuses.append(LimitStatus(category, spending.get(category, ZERO), limit))
        return statuses

    def warnings(self, month: str) -> list[LimitStatus]:
        """Only the limits that are at WARNING (80 %+) or ALERT (100 %+)."""
        return [status for status in self.limit_statuses(month) if status.level != OK]

    # ------------------------------------------------------------------
    # Saving (US-12) - convert to / from plain data, storage.py writes the file
    # ------------------------------------------------------------------
    def to_dict(self) -> dict:
        return {
            "categories": self.categories,
            "overall_limit": None if self.overall_limit is None else str(self.overall_limit),
            "category_limits": {name: str(amount) for name, amount in self.category_limits.items()},
            "transactions": [t.to_dict() for t in self.transactions],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "BudgetTracker":
        tracker = cls()
        tracker.categories = list(data["categories"])
        if data.get("overall_limit") is not None:
            tracker.overall_limit = to_money(data["overall_limit"])
        tracker.category_limits = {name: to_money(amount) for name, amount in data.get("category_limits", {}).items()}
        tracker.transactions = [Transaction.from_dict(item) for item in data["transactions"]]
        tracker._next_id = max((t.id for t in tracker.transactions), default=0) + 1
        return tracker
