"""Data model: one income or expense transaction."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from money import to_money

INCOME = "income"
EXPENSE = "expense"


@dataclass
class Transaction:
    id: int
    kind: str  # INCOME or EXPENSE
    amount: Decimal  # always positive, always 2 decimals
    category: str
    date: date
    note: str = ""

    @property
    def month(self) -> str:
        """The month this transaction belongs to, e.g. '2026-12'."""
        return self.date.strftime("%Y-%m")

    def to_dict(self) -> dict:
        """Convert to plain data that can be saved as JSON."""
        return {
            "id": self.id,
            "kind": self.kind,
            "amount": str(self.amount),  # saved as text "12.50" so no decimals are lost
            "category": self.category,
            "date": self.date.isoformat(),
            "note": self.note,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Transaction":
        """Rebuild a Transaction from saved JSON data."""
        return cls(
            id=int(data["id"]),
            kind=data["kind"],
            amount=to_money(data["amount"]),
            category=data["category"],
            date=date.fromisoformat(data["date"]),
            note=data.get("note", ""),
        )
