"""benchmark.py - compares the user's own CampusCash spending with the average student.

Percentages are compared (not amounts), so the currency of the app and of the
dataset does not matter.
"""

from models import CATEGORIES


def user_shares(expenses):
    """Return {category: share of the user's spending in %}."""
    totals = {name: 0.0 for name in CATEGORIES}
    for expense in expenses:
        totals[expense.category] = totals.get(expense.category, 0.0) + expense.amount
    grand = sum(totals.values())
    if grand == 0:
        return {name: 0.0 for name in totals}
    return {name: round(value / grand * 100, 1) for name, value in totals.items()}


def compare(expenses, student_shares):
    """Return a list of (category, your %, average student %, difference)."""
    mine = user_shares(expenses)
    rows = []
    for name in CATEGORIES:
        average = student_shares.get(name, 0.0)
        rows.append((name, mine.get(name, 0.0), average, round(mine.get(name, 0.0) - average, 1)))
    return rows


def comparison_text(expenses, student_shares):
    if not expenses:
        return "Add some expenses first to compare with the average student."
    if not student_shares:
        return "The dataset file (data/student_spending_Dataset.csv) could not be loaded."
    rows = compare(expenses, student_shares)
    lines = ["Your spending compared with the average student (1000 students)",
             "", f"{'Category':<15}{'You %':>8}{'Average %':>12}{'Difference':>12}"]
    for name, mine, average, diff in rows:
        lines.append(f"{name:<15}{mine:>8.1f}{average:>12.1f}{diff:>+12.1f}")
    biggest = max(rows, key=lambda row: abs(row[3]))
    direction = "more" if biggest[3] > 0 else "less"
    lines += ["", f"Biggest difference: you spend {abs(biggest[3]):.1f} percentage points "
                  f"{direction} of your budget on {biggest[0]} than the average student.",
              "", "Note: only shares are compared, because the dataset and the app use",
              "different currencies and the dataset has no dates."]
    return "\n".join(lines)
