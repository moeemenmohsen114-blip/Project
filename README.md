# Student Budget Tracker (Python)

Students run out of pocket money before the month ends and cannot see where it went.
This app records income and expenses in **EGP**, shows a monthly summary per category,
and **warns at 80 %** / **alerts at 100 %** of a monthly limit.

Plain Python 3.10+ only. Nothing to install to run the app.

## Run the app

**Window version (recommended):**

```bash
python gui.py
```

**Text menu version:**

```bash
python main.py
```

Your data is saved automatically in `budget_data.json` after every change.
Both versions use the same logic (`budget.py`) and the same data file format.

### Using the window

- **◀ / ▶** at the top switch month, **This month** jumps back to today.
- The three cards show **income, expenses and balance** for the chosen month.
- A **yellow bar** appears when a limit reaches 80 %, a **red bar** at 100 %.
  You also get a pop-up the moment an expense pushes a limit over 80 % or 100 %.
- **Transactions** tab: *+ Add expense*, *+ Add income*, *Edit*, *Delete*.
  Double-click a row (or press Enter) to edit it, press Delete to delete it.
  Shortcuts: **Ctrl+E** new expense, **Ctrl+I** new income.
- **Summary** tab: spending per category and how much of each limit is used.
- **Limits & categories** tab: set or remove monthly limits, add your own categories.

## Run the tests

```bash
python -m unittest            # 103 tests
```

The 28 window tests need a screen and Tkinter. Where those are missing
(for example on a server) they are skipped automatically.

Test coverage (optional, needs `pip install coverage`):

```bash
python -m coverage run -m unittest
python -m coverage report -m
```

## Project structure

| File | What it does |
|------|--------------|
| `money.py` | Key rule: every amount becomes a `Decimal` with exactly 2 decimals |
| `models.py` | The `Transaction` data class |
| `limits.py` | Key rule: OK / WARNING (80 %) / ALERT (100 %) |
| `budget.py` | All the business logic (`BudgetTracker`) |
| `storage.py` | Saves and loads the JSON file |
| `main.py` | The text menu – only asks and prints, no rules |
| `gui.py` | The window (Tkinter) – only shows and reads input, no rules |
| `tests/` | One test file per group of user stories |
| `docs/PRODUCT_BACKLOG.md` | User stories, points, acceptance criteria, links to code and tests |
| `docs/SPRINT_PLAN.md` | 3 sprints, Definition of Done, retrospective template |

## Clean-code choices

- **Logic separated from the user interface** → `budget.py` can be tested without typing anything,
  and the window and the text menu share exactly the same rules.
- **`Decimal`, not `float`** → `0.10 + 0.20` is exactly `0.30`.
- **Validate first, then change** → a wrong value never leaves a half-edited transaction.
- **Safe saving** → the file is written to a temporary file first, so a crash never damages your data.
- **Every function has one job** and every test name says what it checks.
