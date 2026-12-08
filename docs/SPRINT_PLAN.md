# Sprint Plan – Student Budget Tracker

The MVP (37 story points) is split into three short sprints.
Each sprint ends with working, tested software that a student could already use.

## Sprint 1 – "Record my money" (15 points)

**Sprint goal:** A student can add, fix, remove and see transactions, and nothing is lost when the app closes.

| Story | Points |
|-------|--------|
| US-01 Add income / expense | 3 |
| US-02 Edit a transaction | 2 |
| US-03 Delete a transaction | 2 |
| US-04 List sorted by date | 3 |
| US-12 Save between sessions | 5 |

## Sprint 2 – "Where did my money go?" (14 points)

**Sprint goal:** A student can see spending per category for any month.

| Story | Points |
|-------|--------|
| US-05 Choose a category | 2 |
| US-06 Default categories | 2 |
| US-07 Own categories | 3 |
| US-08 Monthly summary per category | 5 |
| US-09 Switch between months | 2 |

## Sprint 3 – "Stop me before I overspend" (8 points)

**Sprint goal:** A student is warned at 80 % and alerted at 100 % of a monthly limit.

| Story | Points |
|-------|--------|
| US-10 Set a monthly limit | 3 |
| US-11 80 % warning / 100 % alert | 5 |

## Definition of Done (applies to every story)

- [ ] The acceptance criteria in `PRODUCT_BACKLOG.md` are met.
- [ ] The logic is in `budget.py` / `limits.py` / `money.py`, not in the menu.
- [ ] Unit tests exist for the normal case **and** for wrong input.
- [ ] All tests pass: `python -m unittest`
- [ ] Test coverage of the logic files stays at 100 %.
- [ ] Amounts are `Decimal` with exactly 2 decimals (never `float`).
- [ ] Code is readable: clear names, short functions, a docstring for each module.

## Definition of Ready (before a story enters a sprint)

- The story is written as *As a … I want … so that …*
- It has acceptance criteria and a point estimate.
- It is small enough to finish inside one sprint.

## Daily stand-up questions

1. What did I finish yesterday?
2. What will I do today?
3. Is anything blocking me?

## Sprint review & retrospective (template)

| | Notes |
|---|---|
| Stories finished | |
| Points done (velocity) | |
| What went well | |
| What to improve | |
| Action for next sprint | |
