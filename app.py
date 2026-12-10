
"""Student Budget Tracker - web version (Streamlit).

Like gui.py and main.py, this file only shows things and reads input.
All rules (money, 80 % / 100 % limits, totals) stay in budget.py.

Run locally: streamlit run app.py
"""

import json
from datetime import date

import streamlit as st

from budget import ALL_SPENDING, BudgetTracker
from limits import ALERT, WARNING
from models import EXPENSE, INCOME
from money import format_egp

st.set_page_config(
    page_title="Student Budget Tracker",
    page_icon="💰",
    layout="wide",
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def get_tracker() -> BudgetTracker:
    """Each visitor gets their own tracker (kept in the browser session)."""
    if "tracker" not in st.session_state:
        st.session_state.tracker = BudgetTracker()

    return st.session_state.tracker


def shift_month(month: str, delta: int) -> str:
    """Move forward or backward by a number of months."""
    year, number = map(int, month.split("-"))
    index = year * 12 + number - 1 + delta

    return f"{index // 12:04d}-{index % 12 + 1:02d}"


def show_status(status) -> None:
    """Display a budget warning or alert."""
    if status.level == ALERT:
        st.error(status.message())
    elif status.level == WARNING:
        st.warning(status.message())


def run(action, success: str) -> bool:
    """Run a tracker action; show the error text if a rule says no."""
    try:
        action()
    except ValueError as error:
        st.error(str(error))
        return False

    st.session_state.flash = success
    return True


# ---------------------------------------------------------------------------
# Application state
# ---------------------------------------------------------------------------

tracker = get_tracker()

if "month" not in st.session_state:
    st.session_state.month = date.today().strftime("%Y-%m")

month = st.session_state.month


# ---------------------------------------------------------------------------
# Sidebar: month switcher + save / load
# ---------------------------------------------------------------------------

with st.sidebar:
    st.header("Month")

    left, middle, right = st.columns(3)

    if left.button("◀", width="stretch"):
        st.session_state.month = shift_month(month, -1)
        st.rerun()

    if middle.button("Today", width="stretch"):
        st.session_state.month = date.today().strftime("%Y-%m")
        st.rerun()

    if right.button("▶", width="stretch"):
        st.session_state.month = shift_month(month, 1)
        st.rerun()

    st.header("Your data")

    st.download_button(
        "Download backup (JSON)",
        data=json.dumps(
            tracker.to_dict(),
            indent=2,
            ensure_ascii=False,
        ),
        file_name="budget_data.json",
        mime="application/json",
        width="stretch",
    )

    uploaded = st.file_uploader(
        "Restore from backup",
        type="json",
    )

    if uploaded is not None and st.button(
        "Load this file",
        width="stretch",
    ):
        try:
            st.session_state.tracker = BudgetTracker.from_dict(
                json.load(uploaded)
            )
            st.session_state.flash = "Data loaded."
            st.rerun()

        except (ValueError, KeyError, TypeError, AttributeError):
            st.error("Could not read the file: it is damaged.")


# ---------------------------------------------------------------------------
# Header, flash message, totals, warnings
# ---------------------------------------------------------------------------

st.title("💰 Student Budget Tracker")
st.subheader(f"Month: {month}")

if "flash" in st.session_state:
    st.success(st.session_state.pop("flash"))

col1, col2, col3 = st.columns(3)

col1.metric(
    "Income",
    format_egp(tracker.total_income(month)),
)

col2.metric(
    "Expenses",
    format_egp(tracker.total_expenses(month)),
)

col3.metric(
    "Balance",
    format_egp(tracker.balance(month)),
)

for status in tracker.warnings(month):
    show_status(status)


tab_tx, tab_summary, tab_limits = st.tabs(
    ["Transactions", "Summary", "Limits & categories"]
)


# ---------------------------------------------------------------------------
# Transactions tab: US-01, US-02, US-03, US-04
# ---------------------------------------------------------------------------

with tab_tx:
    add_col, income_col = st.columns(2)

    # Add expense
    with add_col.form("add_expense", clear_on_submit=True):
        st.markdown("**+ Add expense**")

        amount = st.text_input("Amount (EGP)")
        category = st.selectbox("Category", tracker.categories)
        when = st.date_input("Date", value=date.today())
        note = st.text_input("Note (optional)")

        if (
            st.form_submit_button("Add expense")
            and run(
                lambda: tracker.add_expense(
                    amount,
                    category,
                    when,
                    note,
                ),
                "Expense added.",
            )
        ):
            st.session_state.month = when.strftime("%Y-%m")
            st.rerun()

    # Add income
    with income_col.form("add_income", clear_on_submit=True):
        st.markdown("**+ Add income**")

        amount_in = st.text_input(
            "Amount (EGP)",
            key="income_amount",
        )

        when_in = st.date_input(
            "Date",
            value=date.today(),
            key="income_date",
        )

        note_in = st.text_input(
            "Note (optional)",
            key="income_note",
        )

        if (
            st.form_submit_button("Add income")
            and run(
                lambda: tracker.add_income(
                    amount_in,
                    when_in,
                    note_in,
                ),
                "Income added.",
            )
        ):
            st.session_state.month = when_in.strftime("%Y-%m")
            st.rerun()

    # Display transactions
    st.markdown("### Transactions this month")

    transactions = tracker.list_transactions(month)

    if not transactions:
        st.info("No transactions in this month yet.")

    else:
        st.dataframe(
            [
                {
                    "ID": transaction.id,
                    "Date": transaction.date.isoformat(),
                    "Type": transaction.kind,
                    "Amount": (
                        ("+" if transaction.kind == INCOME else "-")
                        + format_egp(transaction.amount)
                    ),
                    "Category": transaction.category,
                    "Note": transaction.note,
                }
                for transaction in transactions
            ],
            hide_index=True,
            width="stretch",
        )

        chosen_id = st.selectbox(
            "Pick a transaction to edit or delete",
            [transaction.id for transaction in transactions],
            format_func=lambda i: (
                f"#{i}  {tracker.get(i).date}  "
                f"{format_egp(tracker.get(i).amount)}  "
                f"{tracker.get(i).category}"
            ),
        )

        chosen = tracker.get(chosen_id)

        with st.form("edit_form"):
            new_amount = st.text_input(
                "Amount (EGP)",
                value=str(chosen.amount),
                key=f"e_amount_{chosen_id}",
            )

            if chosen.kind == EXPENSE:
                new_category = st.selectbox(
                    "Category",
                    tracker.categories,
                    index=tracker.categories.index(chosen.category),
                    key=f"e_cat_{chosen_id}",
                )
            else:
                new_category = None

            new_date = st.date_input(
                "Date",
                value=chosen.date,
                key=f"e_date_{chosen_id}",
            )

            new_note = st.text_input(
                "Note",
                value=chosen.note,
                key=f"e_note_{chosen_id}",
            )

            save_col, delete_col = st.columns(2)

            do_save = save_col.form_submit_button("Save changes")
            do_delete = delete_col.form_submit_button("Delete")

        # Save transaction
        if do_save and run(
            lambda: tracker.edit(
                chosen_id,
                amount=new_amount,
                category=new_category,
                on_date=new_date,
                note=new_note,
            ),
            "Transaction updated.",
        ):
            st.rerun()

        # Delete transaction
        if do_delete:
            tracker.delete(chosen_id)
            st.session_state.flash = "Transaction deleted."
            st.rerun()


# ---------------------------------------------------------------------------
# Summary tab: US-08, US-09
# ---------------------------------------------------------------------------

with tab_summary:
    st.markdown("### Spending per category")

    spending = tracker.spending_by_category(month)

    if not spending:
        st.info("No expenses in this month yet.")

    else:
        st.dataframe(
            [
                {
                    "Category": name,
                    "Spent": format_egp(total),
                }
                for name, total in spending.items()
            ],
            hide_index=True,
            width="stretch",
        )

    st.markdown("### Limits used")

    statuses = tracker.limit_statuses(month)

    if not statuses:
        st.info(
            "No limits set. Add one in the "
            "'Limits & categories' tab."
        )

    for status in statuses:
        st.write(f"**{status.name}**: {status.message()}")

        st.progress(
            min(float(status.percent) / 100, 1.0)
        )


# ---------------------------------------------------------------------------
# Limits & categories tab: US-05, US-06, US-07, US-10, US-11
# ---------------------------------------------------------------------------

with tab_limits:
    limit_col, category_col = st.columns(2)

    # Monthly limits
    with limit_col:
        st.markdown("### Monthly limits")

        with st.form("limit_form", clear_on_submit=True):
            target = st.selectbox(
                "Limit for",
                [ALL_SPENDING] + tracker.categories,
            )

            limit_amount = st.text_input("Monthly limit (EGP)")

            set_col, remove_col = st.columns(2)

            do_set = set_col.form_submit_button("Set limit")
            do_remove = remove_col.form_submit_button("Remove limit")

        category_arg = (
            None if target == ALL_SPENDING else target
        )

        if do_set and run(
            lambda: tracker.set_limit(
                limit_amount,
                category_arg,
            ),
            "Limit saved.",
        ):
            st.rerun()

        if do_remove and run(
            lambda: tracker.remove_limit(category_arg),
            "Limit removed.",
        ):
            st.rerun()

    # Categories
    with category_col:
        st.markdown("### Categories")

        st.write(", ".join(tracker.categories))

        with st.form("category_form", clear_on_submit=True):
            new_name = st.text_input("New category name")

            if (
                st.form_submit_button("Add category")
                and run(
                    lambda: tracker.add_category(new_name),
                    "Category added.",
                )
            ):
                st.rerun()
