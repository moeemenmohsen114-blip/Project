"""Student Budget Tracker - desktop window.

Built with Tkinter, which comes with Python, so there is still nothing to install.
Like main.py, this file only shows things and reads what the student types.
All rules (checks, totals, 80 % / 100 % limits) stay in budget.py.

Run:  python gui.py
"""
import os
import tkinter as tk
from datetime import date, datetime
from tkinter import font as tkfont
from tkinter import messagebox, ttk

from budget import ALL_SPENDING
from limits import ALERT, OK, WARNING
from main import parse_date
from models import EXPENSE, INCOME
from money import format_egp
from storage import DEFAULT_FILE, load, save

APP_NAME = "Student Budget Tracker"
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), DEFAULT_FILE)

# Colours
BG = "#F3F5F9"
CARD = "#FFFFFF"
BORDER = "#E3E7EE"
TEXT = "#1F2933"
MUTED = "#6B7280"
PRIMARY = "#1F6F5C"
PRIMARY_DARK = "#17574A"
GREEN = "#15803D"
RED = "#B91C1C"
AMBER = "#B45309"
BLUE = "#3B6FD8"
TRACK = "#E9EDF3"
LEVEL_COLOURS = {OK: GREEN, WARNING: AMBER, ALERT: RED}
BANNER_COLOURS = {WARNING: ("#FEF3C7", AMBER), ALERT: ("#FEE2E2", RED)}
LEVEL_RANK = {OK: 0, WARNING: 1, ALERT: 2}


def shift_month(month: str, delta: int) -> str:
    """'2026-12' moved by delta months: shift_month('2026-12', 1) == '2027-01'."""
    year, number = map(int, month.split("-"))
    index = year * 12 + number - 1 + delta
    return f"{index // 12:04d}-{index % 12 + 1:02d}"


def month_title(month: str) -> str:
    """'2026-12' -> 'December 2026'."""
    return datetime.strptime(month, "%Y-%m").strftime("%B %Y")


# ---------------------------------------------------------------------------
# Add / edit dialog
# ---------------------------------------------------------------------------
class TransactionDialog(tk.Toplevel):
    """Small window to add a new transaction or edit an existing one."""

    def __init__(self, app, kind: str, transaction=None):
        super().__init__(app.root)
        self.app = app
        self.transaction = transaction
        self.kind = transaction.kind if transaction else kind
        editing = transaction is not None
        word = "income" if self.kind == INCOME else "expense"

        self.title(f"{'Edit' if editing else 'Add'} {word}")
        self.configure(bg=CARD, padx=24, pady=20)
        self.resizable(False, False)
        self.transient(app.root)

        categories = app.tracker.categories
        self.amount = tk.StringVar(value=str(transaction.amount) if editing else "")
        self.category = tk.StringVar(value=transaction.category if editing else categories[0])
        self.date = tk.StringVar(value=(transaction.date if editing else date.today()).isoformat())
        self.note = tk.StringVar(value=transaction.note if editing else "")
        self.error = tk.StringVar()

        colour = GREEN if self.kind == INCOME else RED
        tk.Label(self, text=f"{'Edit' if editing else 'New'} {word}", bg=CARD, fg=colour,
                 font=app.fonts["h2"]).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 14))

        self.amount_entry = ttk.Entry(self, textvariable=self.amount, width=30)
        self._row(1, "Amount (EGP)", self.amount_entry)
        if self.kind == EXPENSE:
            self.category_box = ttk.Combobox(self, textvariable=self.category, values=categories,
                                             state="readonly", width=28)
            self._row(2, "Category", self.category_box)
        self._row(3, "Date", ttk.Entry(self, textvariable=self.date, width=30), hint="YYYY-MM-DD")
        placeholder = "e.g. pocket money" if self.kind == INCOME else "e.g. lunch with friends"
        self._row(5, "Note (optional)", ttk.Entry(self, textvariable=self.note, width=30), hint=placeholder)

        tk.Label(self, textvariable=self.error, bg=CARD, fg=RED, font=app.fonts["small"],
                 wraplength=300, justify="left").grid(row=7, column=0, columnspan=2, sticky="w", pady=(8, 0))

        buttons = tk.Frame(self, bg=CARD)
        buttons.grid(row=8, column=0, columnspan=2, sticky="e", pady=(14, 0))
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="Save", style="Accent.TButton", command=self.save).pack(side="left")

        self.bind("<Return>", lambda _event: self.save())
        self.bind("<Escape>", lambda _event: self.destroy())
        self.amount_entry.focus_set()

    def _row(self, row: int, label: str, widget, hint: str = "") -> None:
        tk.Label(self, text=label, bg=CARD, fg=TEXT, font=self.app.fonts["body"]).grid(
            row=row, column=0, sticky="w", padx=(0, 16), pady=4)
        widget.grid(row=row, column=1, sticky="we", pady=4)
        if hint:
            tk.Label(self, text=hint, bg=CARD, fg=MUTED, font=self.app.fonts["small"]).grid(
                row=row + 1, column=1, sticky="w")

    def save(self) -> None:
        """Ask budget.py to add or change the transaction; show its error message if something is wrong."""
        tracker = self.app.tracker
        try:
            on_date = parse_date(self.date.get().strip())
            before = self.app.levels(on_date.strftime("%Y-%m"))
            if self.transaction is not None:
                category = self.category.get() if self.kind == EXPENSE else None
                saved = tracker.edit(self.transaction.id, amount=self.amount.get(), category=category,
                                     on_date=on_date, note=self.note.get())
            elif self.kind == INCOME:
                saved = tracker.add_income(self.amount.get(), on_date, self.note.get())
            else:
                saved = tracker.add_expense(self.amount.get(), self.category.get(), on_date, self.note.get())
        except ValueError as error:
            self.error.set(str(error))
            return
        self.destroy()
        self.app.transaction_saved(saved, before, "Updated" if self.transaction else "Added")


# ---------------------------------------------------------------------------
# Main window
# ---------------------------------------------------------------------------
class BudgetApp:
    def __init__(self, root: tk.Tk, tracker, data_file: str = DATA_FILE):
        self.root = root
        self.tracker = tracker
        self.data_file = data_file
        self.month = date.today().strftime("%Y-%m")
        self.status = tk.StringVar(value="Tip: double-click a transaction to edit it.")
        self._set_up_style()
        self._build_header()
        # Packed before the tabs, so the tabs can never push it out of the window.
        tk.Label(root, textvariable=self.status, bg=BG, fg=MUTED, anchor="w",
                 font=self.fonts["small"]).pack(side="bottom", fill="x", padx=22, pady=(0, 8))
        self._build_cards()
        self.banner = tk.Frame(root, bg=BG)
        self.banner.pack(fill="x", padx=20)
        self._build_tabs()
        root.bind("<Control-e>", lambda _event: self.open_add(EXPENSE))
        root.bind("<Control-i>", lambda _event: self.open_add(INCOME))
        self.refresh()

    # ----- look and feel ---------------------------------------------------
    def _set_up_style(self) -> None:
        root = self.root
        root.title(APP_NAME)
        root.geometry("1040x700")
        root.minsize(900, 600)
        root.configure(bg=BG)

        family = tkfont.nametofont("TkDefaultFont").actual("family")
        self.fonts = {
            "title": (family, 17, "bold"),
            "h2": (family, 13, "bold"),
            "big": (family, 20, "bold"),
            "body": (family, 10),
            "bold": (family, 10, "bold"),
            "small": (family, 9),
        }

        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", background=BG, foreground=TEXT, font=self.fonts["body"])
        style.configure("TButton", padding=(14, 7), background="#E6E9EF", borderwidth=0, focuscolor=BG)
        style.map("TButton", background=[("active", "#D7DCE4")])
        style.configure("Accent.TButton", background=PRIMARY, foreground="white", font=self.fonts["bold"])
        style.map("Accent.TButton", background=[("active", PRIMARY_DARK)])
        style.configure("Income.TButton", background="#DCFCE7", foreground=GREEN, font=self.fonts["bold"])
        style.map("Income.TButton", background=[("active", "#BBF7D0")])
        style.configure("Danger.TButton", background="#FEE2E2", foreground=RED)
        style.map("Danger.TButton", background=[("active", "#FECACA")])
        style.configure("Header.TButton", background=PRIMARY_DARK, foreground="white", padding=(10, 5))
        style.map("Header.TButton", background=[("active", "#0F4238")])
        style.configure("TEntry", padding=6, fieldbackground="white", bordercolor=BORDER)
        style.configure("TCombobox", padding=5, fieldbackground="white", bordercolor=BORDER)
        style.map("TCombobox", fieldbackground=[("readonly", "white")])
        style.configure("Treeview", rowheight=30, background=CARD, fieldbackground=CARD, borderwidth=0,
                        bordercolor=CARD, lightcolor=CARD, darkcolor=CARD)
        style.configure("Treeview.Heading", font=self.fonts["bold"], background="#EEF1F6",
                        foreground=MUTED, relief="flat", padding=(8, 6))
        style.map("Treeview", background=[("selected", "#DCE7FB")], foreground=[("selected", TEXT)])
        style.configure("TNotebook", background=BG, borderwidth=1, bordercolor=BORDER,
                        lightcolor=CARD, darkcolor=BORDER, tabmargins=(0, 0, 0, 0))
        style.configure("TNotebook.Tab", padding=(18, 8), background="#E6E9EF", foreground=MUTED,
                        font=self.fonts["bold"], bordercolor=BORDER, lightcolor="#E6E9EF", darkcolor=BORDER)
        style.map("TNotebook.Tab", background=[("selected", CARD)], foreground=[("selected", PRIMARY)],
                  lightcolor=[("selected", CARD)], expand=[("selected", (0, 0, 0, 0))])
        style.configure("Vertical.TScrollbar", background="#D7DCE4", troughcolor=CARD, bordercolor=CARD,
                        lightcolor="#D7DCE4", darkcolor="#D7DCE4", arrowcolor=MUTED, gripcount=0)
        style.map("Vertical.TScrollbar", background=[("active", "#C3C9D3")])
        style.configure("Card.TFrame", background=CARD)

    # ----- layout ------------------------------------------------------------
    def _build_header(self) -> None:
        header = tk.Frame(self.root, bg=PRIMARY, padx=20, pady=14)
        header.pack(fill="x")
        tk.Label(header, text=APP_NAME, bg=PRIMARY, fg="white", font=self.fonts["title"]).pack(side="left")
        ttk.Button(header, text="This month", style="Header.TButton", command=self.this_month).pack(side="right")
        ttk.Button(header, text="▶", width=3, style="Header.TButton", command=self.next_month).pack(side="right", padx=(0, 12))
        self.month_label = tk.Label(header, bg=PRIMARY, fg="white", font=self.fonts["h2"], width=15)
        self.month_label.pack(side="right")
        ttk.Button(header, text="◀", width=3, style="Header.TButton", command=self.previous_month).pack(side="right")

    def _build_cards(self) -> None:
        row = tk.Frame(self.root, bg=BG)
        row.pack(fill="x", padx=20, pady=(16, 10))
        self.card_values = {}
        for column, name in enumerate(["Income", "Expenses", "Balance"]):
            row.columnconfigure(column, weight=1, uniform="cards")
            card = tk.Frame(row, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=18, pady=12)
            card.grid(row=0, column=column, sticky="we", padx=(0 if column == 0 else 8, 0))
            tk.Label(card, text=name.upper(), bg=CARD, fg=MUTED, font=self.fonts["small"]).pack(anchor="w")
            value = tk.Label(card, bg=CARD, font=self.fonts["big"])
            value.pack(anchor="w")
            self.card_values[name] = value

    def _build_tabs(self) -> None:
        self.tabs = ttk.Notebook(self.root)
        self.tabs.pack(fill="both", expand=True, padx=20, pady=(6, 8))
        transactions, summary, limits = (tk.Frame(self.tabs, bg=CARD, padx=16, pady=14) for _ in range(3))
        self.tabs.add(transactions, text="Transactions")
        self.tabs.add(summary, text="Summary")
        self.tabs.add(limits, text="Limits & categories")
        self._build_transactions_tab(transactions)
        self._build_summary_tab(summary)
        self._build_limits_tab(limits)

    def _build_transactions_tab(self, tab) -> None:
        toolbar = tk.Frame(tab, bg=CARD)
        toolbar.pack(fill="x", pady=(0, 10))
        ttk.Button(toolbar, text="+  Add expense", style="Accent.TButton",
                   command=lambda: self.open_add(EXPENSE)).pack(side="left")
        ttk.Button(toolbar, text="+  Add income", style="Income.TButton",
                   command=lambda: self.open_add(INCOME)).pack(side="left", padx=8)
        ttk.Button(toolbar, text="Delete", style="Danger.TButton", command=self.delete_selected).pack(side="right")
        ttk.Button(toolbar, text="Edit", command=self.open_edit).pack(side="right", padx=8)

        holder = tk.Frame(tab, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        holder.pack(fill="both", expand=True)
        columns = {"date": ("Date", 110, "w"), "type": ("Type", 90, "w"), "category": ("Category", 150, "w"),
                   "amount": ("Amount", 140, "e"), "note": ("Note", 300, "w")}
        self.table = ttk.Treeview(holder, columns=list(columns), show="headings", selectmode="browse")
        for key, (title, width, anchor) in columns.items():
            self.table.heading(key, text=title, anchor=anchor)
            self.table.column(key, width=width, anchor=anchor, stretch=key == "note")
        self.table.tag_configure(INCOME, foreground=GREEN)
        self.table.tag_configure(EXPENSE, foreground=TEXT)
        self.table.tag_configure("odd", background="#FAFBFD")
        scroll = ttk.Scrollbar(holder, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        self.table.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.table.bind("<Double-1>", lambda _event: self.open_edit())
        self.table.bind("<Return>", lambda _event: self.open_edit())
        self.table.bind("<Delete>", lambda _event: self.delete_selected())

        self.empty_label = tk.Label(holder, bg=CARD, fg=MUTED, font=self.fonts["body"], justify="center")

    def _build_summary_tab(self, tab) -> None:
        tab.columnconfigure(0, weight=3, uniform="summary")
        tab.columnconfigure(1, weight=2, uniform="summary")
        tab.rowconfigure(1, weight=1)
        tk.Label(tab, text="Spending by category", bg=CARD, fg=TEXT, font=self.fonts["h2"]).grid(
            row=0, column=0, sticky="w", pady=(0, 8))
        tk.Label(tab, text="Monthly limits", bg=CARD, fg=TEXT, font=self.fonts["h2"]).grid(
            row=0, column=1, sticky="w", padx=(24, 0), pady=(0, 8))
        self.spending_canvas = tk.Canvas(tab, bg=CARD, highlightthickness=0)
        self.spending_canvas.grid(row=1, column=0, sticky="nsew")
        self.limits_canvas = tk.Canvas(tab, bg=CARD, highlightthickness=0)
        self.limits_canvas.grid(row=1, column=1, sticky="nsew", padx=(24, 0))
        self.spending_canvas.bind("<Configure>", lambda _event: self.draw_spending())
        self.limits_canvas.bind("<Configure>", lambda _event: self.draw_limits())

    def _build_limits_tab(self, tab) -> None:
        tab.columnconfigure(0, weight=3, uniform="limits")
        tab.columnconfigure(1, weight=2, uniform="limits")
        tab.rowconfigure(0, weight=1)

        left = tk.Frame(tab, bg=CARD)
        left.grid(row=0, column=0, sticky="nsew")
        tk.Label(left, text="Set a monthly limit", bg=CARD, fg=TEXT, font=self.fonts["h2"]).pack(anchor="w")
        tk.Label(left, text="You get a warning at 80 % and an alert at 100 % of the limit.",
                 bg=CARD, fg=MUTED, font=self.fonts["small"]).pack(anchor="w", pady=(2, 10))
        form = tk.Frame(left, bg=CARD)
        form.pack(anchor="w", fill="x")
        self.limit_target = tk.StringVar(value=ALL_SPENDING)
        self.limit_amount = tk.StringVar()
        self.limit_target_box = ttk.Combobox(form, textvariable=self.limit_target, state="readonly", width=20)
        self.limit_target_box.pack(side="left")
        limit_entry = ttk.Entry(form, textvariable=self.limit_amount, width=14)
        limit_entry.pack(side="left", padx=8)
        limit_entry.bind("<Return>", lambda _event: self.set_limit())
        tk.Label(form, text="EGP", bg=CARD, fg=MUTED).pack(side="left")
        ttk.Button(form, text="Save limit", style="Accent.TButton", command=self.set_limit).pack(side="left", padx=(12, 0))
        self.limit_message = tk.Label(left, bg=CARD, fg=RED, font=self.fonts["small"])
        self.limit_message.pack(anchor="w", pady=(6, 10))

        holder = tk.Frame(left, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        holder.pack(fill="both", expand=True)
        self.limits_table = ttk.Treeview(holder, columns=["name", "limit"], show="headings",
                                         selectmode="browse", height=6)
        self.limits_table.heading("name", text="Applies to", anchor="w")
        self.limits_table.heading("limit", text="Monthly limit", anchor="e")
        self.limits_table.column("limit", anchor="e", width=140, stretch=False)
        self.limits_table.pack(fill="both", expand=True)
        ttk.Button(left, text="Remove selected limit", style="Danger.TButton",
                   command=self.remove_limit).pack(anchor="w", pady=(10, 0))

        right = tk.Frame(tab, bg=CARD)
        right.grid(row=0, column=1, sticky="nsew", padx=(28, 0))
        tk.Label(right, text="Categories", bg=CARD, fg=TEXT, font=self.fonts["h2"]).pack(anchor="w")
        tk.Label(right, text="Add your own, e.g. Gym or Phone credit.", bg=CARD, fg=MUTED,
                 font=self.fonts["small"]).pack(anchor="w", pady=(2, 10))
        add_row = tk.Frame(right, bg=CARD)
        add_row.pack(fill="x")
        self.new_category = tk.StringVar()
        category_entry = ttk.Entry(add_row, textvariable=self.new_category)
        category_entry.pack(side="left", fill="x", expand=True)
        category_entry.bind("<Return>", lambda _event: self.add_category())
        ttk.Button(add_row, text="Add", style="Accent.TButton", command=self.add_category).pack(side="left", padx=(8, 0))
        self.category_message = tk.Label(right, bg=CARD, fg=RED, font=self.fonts["small"])
        self.category_message.pack(anchor="w", pady=(6, 10))
        self.category_list = tk.Listbox(right, bg=CARD, fg=TEXT, font=self.fonts["body"], relief="flat",
                                        highlightthickness=1, highlightbackground=BORDER, activestyle="none",
                                        selectbackground="#DCE7FB", selectforeground=TEXT)
        self.category_list.pack(fill="both", expand=True)

    # ----- showing data --------------------------------------------------------
    def refresh(self) -> None:
        """Redraw everything for the chosen month."""
        tracker, month = self.tracker, self.month
        self.month_label.configure(text=month_title(month))

        balance = tracker.balance(month)
        self.card_values["Income"].configure(text=format_egp(tracker.total_income(month)), fg=GREEN)
        self.card_values["Expenses"].configure(text=format_egp(tracker.total_expenses(month)), fg=RED)
        self.card_values["Balance"].configure(text=format_egp(balance), fg=TEXT if balance >= 0 else RED)

        self._show_banner()
        self._show_transactions()
        self.draw_spending()
        self.draw_limits()
        self._show_limits_tab()

    def _show_banner(self) -> None:
        for child in self.banner.winfo_children():
            child.destroy()
        self.banner.configure(height=1)  # an empty frame would keep its old height
        for status in self.tracker.warnings(self.month):
            background, colour = BANNER_COLOURS[status.level]
            tk.Label(self.banner, text=("⚠  " if status.level == WARNING else "⛔  ") + status.message(),
                     bg=background, fg=colour, font=self.fonts["bold"], anchor="w",
                     padx=14, pady=8).pack(fill="x", pady=(0, 6))

    def _show_transactions(self) -> None:
        self.table.delete(*self.table.get_children())
        transactions = self.tracker.list_transactions(self.month)
        for row, t in enumerate(transactions):
            sign = "+" if t.kind == INCOME else "−"
            tags = (t.kind, "odd") if row % 2 else (t.kind,)
            self.table.insert("", "end", iid=str(t.id), tags=tags, values=(
                t.date.isoformat(), t.kind.capitalize(), t.category, f"{sign} {format_egp(t.amount)}", t.note))
        if transactions:
            self.empty_label.place_forget()
        else:
            self.empty_label.configure(
                text=f"No transactions in {month_title(self.month)} yet.\nClick “+ Add expense” or “+ Add income” to start.")
            self.empty_label.place(relx=0.5, rely=0.45, anchor="center")

    def draw_spending(self) -> None:
        canvas = self.spending_canvas
        canvas.delete("all")
        width = max(canvas.winfo_width(), 320)
        spending = self.tracker.spending_by_category(self.month)
        if not spending:
            canvas.create_text(0, 10, anchor="nw", text="No spending this month yet.", fill=MUTED, font=self.fonts["body"])
            return
        total = sum(spending.values())
        biggest = max(spending.values())
        y = 4
        for name, amount in spending.items():
            canvas.create_text(0, y, anchor="nw", text=name, fill=TEXT, font=self.fonts["bold"])
            canvas.create_text(width, y, anchor="ne", fill=MUTED, font=self.fonts["body"],
                               text=f"{format_egp(amount)}   {amount * 100 / total:.0f}%")
            canvas.create_rectangle(0, y + 24, width, y + 34, fill=TRACK, width=0)
            canvas.create_rectangle(0, y + 24, width * float(amount / biggest), y + 34, fill=BLUE, width=0)
            y += 52

    def draw_limits(self) -> None:
        canvas = self.limits_canvas
        canvas.delete("all")
        width = max(canvas.winfo_width(), 240)
        statuses = self.tracker.limit_statuses(self.month)
        if not statuses:
            canvas.create_text(0, 10, anchor="nw", width=width, fill=MUTED, font=self.fonts["body"],
                               text="No limits yet. Set one in the “Limits & categories” tab.")
            return
        y = 4
        for status in statuses:
            colour = LEVEL_COLOURS[status.level]
            canvas.create_text(0, y, anchor="nw", text=status.name, fill=TEXT, font=self.fonts["bold"])
            canvas.create_text(width, y, anchor="ne", text=f"{status.percent}%", fill=colour, font=self.fonts["bold"])
            filled = width * min(float(status.percent) / 100, 1.0)
            canvas.create_rectangle(0, y + 24, width, y + 34, fill=TRACK, width=0)
            canvas.create_rectangle(0, y + 24, filled, y + 34, fill=colour, width=0)
            left = format_egp(status.remaining) + " left" if status.remaining > 0 else "Limit reached"
            canvas.create_text(0, y + 40, anchor="nw", fill=MUTED, font=self.fonts["small"],
                               text=f"{format_egp(status.spent)} of {format_egp(status.limit)}  ·  {left}")
            y += 70

    def _show_limits_tab(self) -> None:
        categories = self.tracker.categories
        self.limit_target_box.configure(values=[ALL_SPENDING] + categories)
        self.limits_table.delete(*self.limits_table.get_children())
        limits = [(ALL_SPENDING, self.tracker.overall_limit)] + list(self.tracker.category_limits.items())
        for name, amount in limits:
            if amount is not None:
                self.limits_table.insert("", "end", iid=name, values=(name, format_egp(amount)))
        self.category_list.delete(0, "end")
        for name in categories:
            self.category_list.insert("end", "   " + name)

    # ----- month navigation ----------------------------------------------------
    def previous_month(self) -> None:
        self.month = shift_month(self.month, -1)
        self.refresh()

    def next_month(self) -> None:
        self.month = shift_month(self.month, 1)
        self.refresh()

    def this_month(self) -> None:
        self.month = date.today().strftime("%Y-%m")
        self.refresh()

    # ----- actions -----------------------------------------------------------
    def levels(self, month: str) -> dict:
        """Current level (OK / WARNING / ALERT) of every limit in a month."""
        return {status.name: status.level for status in self.tracker.limit_statuses(month)}

    def changed(self, message: str) -> None:
        """Save after every change (US-12), then redraw."""
        try:
            save(self.tracker, self.data_file)
        except OSError as error:
            messagebox.showerror(APP_NAME, f"Could not save your data:\n{error}", parent=self.root)
            self.status.set("Not saved!")
        else:
            self.status.set(f"✓  {message} — saved")
        self.refresh()

    def open_add(self, kind: str) -> TransactionDialog:
        return TransactionDialog(self, kind)

    def open_edit(self):
        transaction = self._selected_transaction()
        return None if transaction is None else TransactionDialog(self, transaction.kind, transaction)

    def transaction_saved(self, transaction, levels_before: dict, verb: str) -> None:
        """Called by the dialog. Shows the month of the transaction and pops up new warnings (US-11)."""
        self.month = transaction.month
        self.changed(f"{verb} {transaction.kind} of {format_egp(transaction.amount)}")
        got_worse = [status for status in self.tracker.warnings(transaction.month)
                     if LEVEL_RANK[status.level] > LEVEL_RANK[levels_before.get(status.name, OK)]]
        if got_worse:
            text = "\n\n".join(status.message() for status in got_worse)
            if any(status.level == ALERT for status in got_worse):
                messagebox.showerror("Limit reached", text, parent=self.root)
            else:
                messagebox.showwarning("Close to your limit", text, parent=self.root)

    def delete_selected(self) -> None:
        transaction = self._selected_transaction()
        if transaction is None:
            return
        question = (f"Delete this {transaction.kind}?\n\n{transaction.date}   {transaction.category}   "
                    f"{format_egp(transaction.amount)}")
        if messagebox.askyesno("Delete transaction", question, parent=self.root):
            self.tracker.delete(transaction.id)
            self.changed("Transaction deleted")

    def _selected_transaction(self):
        selected = self.table.selection()
        if not selected:
            self.status.set("Select a transaction in the list first.")
            return None
        return self.tracker.get(int(selected[0]))

    def set_limit(self) -> None:
        target = self.limit_target.get()
        try:
            amount = self.tracker.set_limit(self.limit_amount.get(), None if target == ALL_SPENDING else target)
        except ValueError as error:
            self.limit_message.configure(text=str(error))
            return
        self.limit_message.configure(text="")
        self.limit_amount.set("")
        self.changed(f"Limit for {target} set to {format_egp(amount)}")

    def remove_limit(self) -> None:
        selected = self.limits_table.selection()
        if not selected:
            self.limit_message.configure(text="Select a limit in the list first.")
            return
        name = selected[0]
        self.tracker.remove_limit(None if name == ALL_SPENDING else name)
        self.limit_message.configure(text="")
        self.changed(f"Limit for {name} removed")

    def add_category(self) -> None:
        try:
            name = self.tracker.add_category(self.new_category.get())
        except ValueError as error:
            self.category_message.configure(text=str(error))
            return
        self.category_message.configure(text="")
        self.new_category.set("")
        self.changed(f"Category '{name}' added")


def main(data_file: str = DATA_FILE):
    root = tk.Tk()
    try:
        tracker = load(data_file)
    except ValueError as error:
        root.withdraw()
        messagebox.showerror(APP_NAME, str(error))
        root.destroy()
        return None
    app = BudgetApp(root, tracker, data_file)
    root.mainloop()
    return app


if __name__ == "__main__":
    main()
