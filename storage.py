"""US-12: keep data between sessions in a JSON file."""
import json
import os

from budget import BudgetTracker

DEFAULT_FILE = "budget_data.json"


def save(tracker: BudgetTracker, path=DEFAULT_FILE) -> None:
    """Write to a temporary file first, then swap it in.

    If the program crashes while writing, the old file is still complete.
    """
    temp_path = f"{path}.tmp"
    with open(temp_path, "w", encoding="utf-8") as file:
        json.dump(tracker.to_dict(), file, indent=2, ensure_ascii=False)
    os.replace(temp_path, path)


def load(path=DEFAULT_FILE) -> BudgetTracker:
    """Load saved data. First launch (no file yet) gives a new tracker with default categories."""
    if not os.path.exists(path):
        return BudgetTracker()
    try:
        with open(path, encoding="utf-8") as file:
            return BudgetTracker.from_dict(json.load(file))
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise ValueError(f"Could not read {path}: the file is damaged") from error
