"""Student Budget Tracker - command-line menu.

The menu only asks questions and prints answers.
All rules (checks, totals, limits) live in budget.py so they can be unit-tested.

Run:  python main.py
"""
from datetime import date

from budget import ALL_SPENDING, check_month
from models import EXPENSE, INCOME
from money import format_egp, to_money
from storage import DEFAULT_FILE, load, save


# ---------------------------------------------------------------------------
# Small input helpers
# ---------------------------------------------------------------------------
def ask(prompt: str) -> str:
    return input(prompt).strip()


def parse_date(text: str) -> date:
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise ValueError("Date must look like 2026-12-01") from None


def ask_date() -> date:
    text = ask("Date (YYYY-MM-DD, Enter = today): ")
    return parse_date(text) if text else date.today()


def ask_id(prompt: str) -> int:
    text = ask(prompt)
    if not text.isdigit():
        raise ValueError("Please type the transaction number, e.g. 3")
    return int(text)


def choose_category(tracker) -> str:
    """Show the categories and let the student type a number or a name."""
    for number, name in enumerate(tracker.categories, start=1):
        print(f"  {number}. {name}")
    choice = ask("Category (number or name): ")
    if choice.isdigit() and 1 <= int(choice) <= len(tracker.categories):
        return tracker.categories[int(choice) - 1]
    return choice  # the tracker checks that the name exists


def describe(t) -> str:
    sign = "+" if t.kind == INCOME else "-"
    note = f"  ({t.note})" if t.note else ""
    return f"#{t.id:<3} {t.date}  {sign}{format_egp(t.amount):>14}  {t.category}{note}"


def show_warnings(tracker, month: str) -> None:
    for status in tracker.warnings(month):
        print("  !! " + status.message())


# ---------------------------------------------------------------------------
# Menu actions - each one handles one user story
# ---------------------------------------------------------------------------
def add_expense(tracker, month):  # US-01, US-05
    amount = to_money(ask("Amount in EGP: "))
    category = choose_category(tracker)
    transaction = tracker.add_expense(amount, category, ask_date(), ask("Note (optional): "))
    print(f"Saved: {describe(transaction)}")
    show_warnings(tracker, transaction.month)  # US-11: warn right after spending


def add_income(tracker, month):  # US-01
    amount = to_money(ask("Amount in EGP: "))
    transaction = tracker.add_income(amount, ask_date(), ask("Note (e.g. pocket money): "))
    print(f"Saved: {describe(transaction)}")


def show_transactions(tracker, month):  # US-04
    transactions = tracker.list_transactions(month)
    if not transactions:
        print(f"No transactions in {month} yet.")
    for transaction in transactions:
        print(describe(transaction))


def edit_transaction(tracker, month):  # US-02
    transaction = tracker.get(ask_id("Number of the transaction to edit: "))
    print(describe(transaction))
    print("Press Enter to keep the current value.")
    amount = ask(f"Amount [{transaction.amount}]: ") or None
    category = None
    if transaction.kind == EXPENSE:
        category = ask(f"Category [{transaction.category}]: ") or None
    date_text = ask(f"Date [{transaction.date}]: ")
    on_date = parse_date(date_text) if date_text else None
    note = ask(f"Note [{transaction.note}]: ") or None

    transaction = tracker.edit(transaction.id, amount=amount, category=category, on_date=on_date, note=note)
    print(f"Updated: {describe(transaction)}")
    show_warnings(tracker, transaction.month)


def delete_transaction(tracker, month):  # US-03
    transaction = tracker.get(ask_id("Number of the transaction to delete: "))
    print(describe(transaction))
    if ask("Delete it? (y/n): ").lower() == "y":
        tracker.delete(transaction.id)
        print("Deleted.")
    else:
        print("Kept.")


def show_summary(tracker, month):  # US-08
    expenses = tracker.total_expenses(month)
    print(f"\nSummary for {month}")
    print(f"  Income:   {format_egp(tracker.total_income(month)):>16}")
    print(f"  Expenses: {format_egp(expenses):>16}")
    print(f"  Balance:  {format_egp(tracker.balance(month)):>16}")

    spending = tracker.spending_by_category(month)
    if spending:
        print("\nSpending by category:")
        for category, amount in spending.items():
            bar = "#" * round(amount / expenses * 20)  # simple text chart
            print(f"  {category:<14}{format_egp(amount):>16}  {bar}")

    statuses = tracker.limit_statuses(month)
    if statuses:
        print("\nLimits:")
        for status in statuses:
            print("  " + status.message())


def set_limit(tracker, month):  # US-10
    print("Pick a category, or press Enter for a limit on ALL spending.")
    category = choose_category(tracker) or None
    amount = tracker.set_limit(ask("Monthly limit in EGP: "), category)
    print(f"Limit saved: {category or ALL_SPENDING} = {format_egp(amount)}")
    show_warnings(tracker, month)


def add_category(tracker, month):  # US-07
    name = tracker.add_category(ask("New category name: "))
    print(f"Category '{name}' added.")


def switch_month() -> str:  # US-09
    return check_month(ask("Month to show (YYYY-MM): "))


MENU = {
    "1": ("Add expense", add_expense),
    "2": ("Add income", add_income),
    "3": ("Show transactions", show_transactions),
    "4": ("Edit a transaction", edit_transaction),
    "5": ("Delete a transaction", delete_transaction),
    "6": ("Monthly summary", show_summary),
    "7": ("Set a monthly limit", set_limit),
    "8": ("Add a category", add_category),
}
SWITCH_MONTH = "9"
QUIT = "0"


def print_menu(month: str) -> None:
    print(f"\n===== Student Budget Tracker | {month} =====")
    for key, (label, _action) in MENU.items():
        print(f"{key}. {label}")
    print(f"{SWITCH_MONTH}. Switch month")
    print(f"{QUIT}. Exit")


def main(data_file=DEFAULT_FILE) -> None:
    try:
        tracker = load(data_file)
    except ValueError as error:
        print(error)
        return

    month = date.today().strftime("%Y-%m")
    show_warnings(tracker, month)

    while True:
        print_menu(month)
        choice = ask("Choose an option: ")
        if choice == QUIT:
            print("Goodbye! Your data is saved.")
            return
        try:
            if choice == SWITCH_MONTH:
                month = switch_month()
            elif choice in MENU:
                MENU[choice][1](tracker, month)
                save(tracker, data_file)  # US-12: save after every action
            else:
                print("Please choose a number from the menu.")
        except ValueError as error:
            print(f"Error: {error}")


if __name__ == "__main__":
    main()
