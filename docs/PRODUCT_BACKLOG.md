# Product Backlog – Student Budget Tracker

**Problem:** Students run out of pocket money before the month ends and cannot see where it went.
**Users:** Student · (optional) roommate for shared expenses
**Key rule:** Warning at 80 % of a limit and alert at 100 %; amounts are stored with exactly 2 decimals.

Story points use the Fibonacci scale (1, 2, 3, 5, 8). Total MVP: **37 points**.

| ID | User story | Pts | Acceptance criteria (Given / When / Then) | Code | Tests |
|----|-----------|-----|-------------------------------------------|------|-------|
| US-01 | As a student, I want to add an income or expense transaction in EGP, so that I can record my money. | 3 | When I enter an amount like `45.5`, it is saved as `45.50 EGP` with a date, category and note. Zero, negative or text amounts are rejected and nothing is saved. | `budget.add_income`, `budget.add_expense` | `test_transactions.AddTransactionTests` |
| US-02 | As a student, I want to edit a transaction, so that I can fix mistakes. | 2 | I can change amount, category, date or note. Fields I skip stay the same. A bad value changes nothing. | `budget.edit` | `test_transactions.EditTransactionTests` |
| US-03 | As a student, I want to delete a transaction, so that wrong entries disappear. | 2 | The chosen transaction is removed; the others stay. Ids are never reused. | `budget.delete` | `test_transactions.DeleteTransactionTests` |
| US-04 | As a student, I want to see my transactions in a list sorted by date, so that I can review my history. | 3 | The list shows the newest first and can be filtered to one month. | `budget.list_transactions` | `test_transactions.ListTransactionTests` |
| US-05 | As a student, I want to choose a category (transport, food, books…) for each transaction, so that my spending is organized. | 2 | Every expense has a known category; `food` matches `Food`. Unknown categories are rejected. | `budget._require_category` | `test_categories.ChooseCategoryTests` |
| US-06 | As a student, I want default categories ready on first launch, so that I can start without setup. | 2 | A new tracker has Food, Transport, Books, Rent, Entertainment, Other. | `budget.DEFAULT_CATEGORIES` | `test_categories.DefaultCategoryTests` |
| US-07 | As a student, I want to create my own categories, so that they match my life. | 3 | I can add a new name; empty names and duplicates (any case) are rejected. | `budget.add_category` | `test_categories.CreateCategoryTests` |
| US-08 | As a student, I want a monthly summary per category, so that I can see where my money goes. | 5 | For a month I see income, expenses, balance and the total per category, biggest first. | `budget.spending_by_category`, `total_*`, `balance` | `test_summary.MonthlySummaryTests` |
| US-09 | As a student, I want to switch between months, so that I can compare my spending. | 2 | Each month has its own totals; an invalid month like `2026-13` is rejected. | `budget.check_month` | `test_summary.SwitchMonthTests` |
| US-10 | As a student, I want to set a monthly spending limit, so that I stay in control. | 3 | I can set a limit for one category (e.g. Food) or for all spending. | `budget.set_limit`, `remove_limit` | `test_limits.SetLimitTests` |
| US-11 | As a student, I want a warning when I reach 80 % of my limit and an alert when I exceed it, so that I know when to slow down. | 5 | Below 80 % → OK. At 80 % → WARNING. At 100 % or more → ALERT. Shown right after adding an expense and at start-up. | `limits.limit_level`, `budget.warnings` | `test_limits.LimitLevelTests`, `WarningTests` |
| US-12 | As a student, I want my data saved between sessions, so that I don't lose it. | 5 | Data is saved after every action and loaded at start. A damaged file gives a clear message instead of a crash. | `storage.save`, `storage.load` | `test_storage.StorageTests` |
| US-13 | As a student, I want a simple window with buttons, so that the app is easy to use without typing commands. | 5 | Cards show income/expenses/balance for the month. I can add, edit and delete transactions, switch months, set limits and add categories with buttons. A coloured bar shows warnings (yellow 80 %, red 100 %) and a pop-up appears when an expense crosses a limit. Wrong input shows a message and nothing is saved. | `gui.BudgetApp`, `gui.TransactionDialog` | `test_gui` |

## Stretch goals (not started – for later sprints)

| Idea | Note |
|------|------|
| Charts | Partly done: the window's Summary tab draws bar charts per category and per limit. A pie chart or month-to-month chart could come next. |
| Split shared expenses with roommates | New story, needs a "who paid / who owes" model. |
| CSV export | Small story: write `list_transactions(month)` to a `.csv` file. |
