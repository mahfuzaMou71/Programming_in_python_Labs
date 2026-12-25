"""models.py - the data model: the category tuple and the Expense class."""


CATEGORIES = ("Food", "Transport", "Books", "Rent", "Entertainment", "Other")
# same payment methods as the dataset column preferred_payment_method
PAYMENT_METHODS = ("Cash", "Credit/Debit Card", "Mobile Payment App")


class Expense:
    """One spending record (the main data entity of the program)."""

    def __init__(self, expense_id, date, category, amount, note="", payment_method=""):
        self.expense_id = expense_id    
        self.date = date                
        self.category = category        
        self.amount = float(amount)    
        self.note = note                
        self.payment_method = payment_method   # new: how it was paid (old records: empty)

    def to_dict(self):
        """Turn the object into a dictionary so it can be saved in a JSON file."""
        return {"id": self.expense_id, "date": self.date, "category": self.category,
                "amount": self.amount, "note": self.note,
                "payment_method": self.payment_method}
