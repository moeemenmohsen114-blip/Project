
from datetime import date
from decimal import Decimal

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from budget import ALL_SPENDING, BudgetTracker
from limits import ALERT, WARNING
from storage import load, save

scenarios("features/budget_tracker.feature")

TEST_DATE = date(2026, 12, 9)


@pytest.fixture
def tracker():
    return BudgetTracker()


@pytest.fixture
def state():
    return {}


# Scenario 1: Add an expense and check the remaining budget

@given("the user has an available budget of 1000")
def available_budget(tracker):
    tracker.set_limit("1000")


@when(parsers.parse("the user adds an expense of {amount:d}"))
def add_expense(tracker, state, amount):
    transaction = tracker.add_expense(
        amount,
        "Food",
        on_date=TEST_DATE,
    )
    state["transaction"] = transaction


@then("the expense should be saved")
def expense_saved(tracker, state):
    transaction = state["transaction"]
    assert transaction in tracker.list_transactions()
    assert transaction.amount == Decimal("200.00")


@then("the remaining budget should be 800")
def remaining_budget(tracker):
    statuses = tracker.limit_statuses("2026-12")
    overall = next(
        status for status in statuses
        if status.name == ALL_SPENDING
    )
    assert overall.remaining == Decimal("800.00")


# Scenario 2: Exceed a category spending limit

@given(parsers.parse("the category limit is {amount:d}"))
def category_limit(tracker, amount):
    tracker.set_limit(amount, "Food")


@when(parsers.parse("the user adds an expense of {amount:d}"))
def add_expense_again(tracker, state, amount):
    transaction = tracker.add_expense(
        amount,
        "Food",
        on_date=TEST_DATE,
    )
    state["transaction"] = transaction


@then("the application should display a warning")
def application_displays_warning(tracker):
    warnings = tracker.warnings("2026-12")
    assert warnings
    assert any(status.level in (WARNING, ALERT) for status in warnings)


# Scenario 3: Add income

@given(parsers.parse("the current balance is {amount:d}"))
def current_balance(tracker, amount):
    tracker.add_income(amount, on_date=TEST_DATE)


@when(parsers.parse("the user adds income of {amount:d}"))
def add_income(tracker, amount):
    tracker.add_income(amount, on_date=TEST_DATE)


@then(parsers.parse("the balance should become {amount:d}"))
def balance_becomes(tracker, amount):
    assert tracker.balance("2026-12") == Decimal(f"{amount}.00")


# Scenario 4: Delete a transaction

@given("a transaction exists")
def existing_transaction(tracker, state):
    transaction = tracker.add_expense(
        100,
        "Food",
        on_date=TEST_DATE,
    )
    state["transaction_id"] = transaction.id


@when("the user deletes that transaction")
def delete_transaction(tracker, state):
    tracker.delete(state["transaction_id"])


@then("the transaction should no longer appear")
def transaction_no_longer_appears(tracker, state):
    transaction_ids = [
        transaction.id
        for transaction in tracker.list_transactions()
    ]
    assert state["transaction_id"] not in transaction_ids


# Scenario 5: Save and restore transactions

@given("transactions have been saved")
def transactions_saved(tracker, state, tmp_path):
    tracker.add_income(1000, on_date=TEST_DATE)
    tracker.add_expense(200, "Food", on_date=TEST_DATE)

    state["file_path"] = tmp_path / "budget_data.json"
    save(tracker, state["file_path"])


@when("the application restarts")
def application_restarts(state):
    state["reloaded_tracker"] = load(state["file_path"])


@then("the saved transactions should still exist")
def saved_transactions_exist(state):
    restored = state["reloaded_tracker"]

    assert len(restored.transactions) == 2
    assert restored.total_income("2026-12") == Decimal("1000.00")
    assert restored.total_expenses("2026-12") == Decimal("200.00")
