"""manager.py - ExpenseManager: keeps the records and does every operati
"""

import analysis
import benchmark
import storage
import validation
from models import Expense


class RecordNotFoundError(Exception):
    """when an expense ID does not exis"""


class ExpenseManager:
    def __init__(self, path):
        self.path = path
        self.expenses = []         
        self.used_ids = set()       
        self.last_error = ""        
        self.last_insights_error = ""
        self.student_shares = {}    # average student category shares (from the dataset)


    def load(self):
        """Load the saved data Returns a list of warning messages."""
        self.expenses, warnings = storage.load_expenses(self.path)
        self.used_ids = {expense.expense_id for expense in self.expenses}
        return warnings

    def save(self):
        self.last_error = storage.save_expenses(self.path, self.expenses)

    
    def make_id(self):
        """next free ID  E014."""
        number = len(self.expenses) + 1
        while f"E{number:03d}" in self.used_ids:
            number += 1
        return f"E{number:03d}"

    def add_expense(self, date_text, category_text, amount_text, note_text="",
                    payment_text="Cash"):
        """Check the input, add a new expense and save it."""
        date = validation.validate_date(date_text)
        category = validation.validate_category(category_text)
        amount = validation.validate_amount(amount_text)
        note = validation.validate_note(note_text)
        payment = validation.validate_payment_method(payment_text)

        expense = Expense(self.make_id(), date, category, amount, note, payment)
        self.expenses.append(expense)
        self.used_ids.add(expense.expense_id)
        self.save()
        return expense

    def find_by_id(self, expense_id):
        """Return the expense with this ID or raise RecordNotFoundError."""
        for expense in self.expenses:
            if expense.expense_id == expense_id:
                return expense
        raise RecordNotFoundError(f"No expense with ID {expense_id} was found.")

    def change_amount(self, expense_id, amount_text):
        """Change the amount of an existing expense."""
        amount = validation.validate_amount(amount_text)
        expense = self.find_by_id(expense_id)
        expense.amount = amount
        self.save()
        return expense

    def delete_expense(self, expense_id):
        """Remove an expense."""
        expense = self.find_by_id(expense_id)
        self.expenses.remove(expense)
        self.used_ids.discard(expense_id)
        self.save()

    def search(self, category="All"):
        """Return the expenses of one category newest first."""
        results = []
        for expense in self.expenses:
            if category == "All" or expense.category == category:
                results.append(expense)
        results.sort(key=lambda e: e.date, reverse=True)
        return results

    # ------------------------------------------------------------ summary
    def summary_text(self):
        """Build the summary shown on the Summary tab."""
        if not self.expenses:
            return "No expenses yet."
        stats = analysis.basic_stats([e.amount for e in self.expenses])
        totals = analysis.category_totals(self.expenses)
        percents = analysis.category_percentages(totals)

        lines = [
            f"Number of expenses : {stats['count']}",
            f"Total spent        : {stats['total']:,.2f}",
            f"Average expense    : {stats['mean']:,.2f}",
            f"Largest expense    : {stats['max']:,.2f}",
            f"Smallest expense   : {stats['min']:,.2f}",
            "",
            "Spending by category",
        ]
        ranked = sorted(totals.items(), key=lambda pair: pair[1], reverse=True)
        for category, total in ranked:
            lines.append(f"  {category:<14}{total:>12,.2f}   {percents[category]:5.1f}%")

        paid = {}
        for expense in self.expenses:
            if expense.payment_method:
                paid[expense.payment_method] = paid.get(expense.payment_method, 0.0) + expense.amount
        if paid:
            lines.append("")
            lines.append("Spending by payment method")
            for method, total in sorted(paid.items(), key=lambda pair: pair[1], reverse=True):
                lines.append(f"  {method:<20}{total:>10,.2f}")

        top = ranked[0][0]
        lines.append("")
        if percents[top] > 50:
            lines.append(f"Warning: more than half of your money went on {top}.")
        else:
            lines.append(f"Your biggest spending category is {top}.")
        return "\n".join(lines)

    # ------------------------------------------------------------ insights
    def load_student_shares(self):
        """Load the dataset averages once. The libraries are imported here so the
        app still starts if pandas / scikit-learn are not installed."""
        if not self.student_shares:
            try:
                import data_science
                self.student_shares = data_science.load_benchmark()
            except ImportError:
                self.student_shares = {}
                self.last_insights_error = ("Install the libraries first:\n"
                                            "pip install -r requirements.txt")

    def benchmark_rows(self):
        """Rows (category, your %, average student %, difference) for the Insights tab."""
        self.load_student_shares()
        return benchmark.compare(self.expenses, self.student_shares)

    def benchmark_text(self):
        """Text comparison of the user's spending with the average student in the dataset."""
        self.load_student_shares()
        if not self.student_shares and self.last_insights_error:
            return self.last_insights_error
        return benchmark.comparison_text(self.expenses, self.student_shares)
