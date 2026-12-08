"""Monthly limits.

Key rule: WARNING at 80 % of a limit, ALERT at 100 %.
"""
from dataclasses import dataclass
from decimal import ROUND_DOWN, Decimal

from money import format_egp

WARNING_AT = Decimal("80")  # percent
ALERT_AT = Decimal("100")  # percent

OK = "OK"
WARNING = "WARNING"
ALERT = "ALERT"


def limit_level(spent: Decimal, limit: Decimal) -> str:
    """Return OK, WARNING or ALERT for the money spent against a limit.

    We compare with multiplication (spent * 100 >= limit * 80) instead of
    dividing, so there is no rounding error at the exact 80 % / 100 % border.
    """
    if spent * 100 >= limit * ALERT_AT:
        return ALERT
    if spent * 100 >= limit * WARNING_AT:
        return WARNING
    return OK


@dataclass
class LimitStatus:
    """How much of one limit has been used in one month."""

    name: str  # a category name, or "All spending"
    spent: Decimal
    limit: Decimal

    @property
    def level(self) -> str:
        return limit_level(self.spent, self.limit)

    @property
    def percent(self) -> Decimal:
        """Rounded DOWN, so the number shown always agrees with the level:
        799.99 of 1000 shows 79.9 % (OK), never 80.0 %."""
        return (self.spent * 100 / self.limit).quantize(Decimal("0.1"), rounding=ROUND_DOWN)

    @property
    def remaining(self) -> Decimal:
        return self.limit - self.spent

    def message(self) -> str:
        used = f"{format_egp(self.spent)} of {format_egp(self.limit)} ({self.percent}%)"
        if self.level == ALERT:
            return f"ALERT: {self.name} limit reached - {used}"
        if self.level == WARNING:
            return f"WARNING: {self.name} is close to the limit - {used}, {format_egp(self.remaining)} left"
        return f"{self.name}: {used}"
