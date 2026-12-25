# CampusCash (final-term extension)

Mid-term app: Tkinter expense tracker (main.py, gui.py, manager.py, storage.py, validation.py, models.py, analysis.py).

## Added for the final term
| File | Purpose |
|------|---------|
| data/student_spending_Dataset.csv | Original dataset (1000 students, 17 columns) |
| data/student_spending_processed.csv | Cleaned dataset created by run_analysis.py |
| data_science.py | Load, understand, clean, category mapping, EDA plots, clustering, classification, regression |
| benchmark.py | Compares the user's own spending shares with the average student |
| run_analysis.py | Runs the whole workflow, writes outputs/results.txt and outputs/figures/*.png |
| gui.py / manager.py / models.py / storage.py / validation.py | New "Paid by" field (payment method) and a new "Insights" tab |

## Run
    pip install -r requirements.txt
    python run_analysis.py     # data-science workflow (figures + results)
    python main.py             # the app (Insights tab compares you with the dataset)

Dataset column -> app category: housing->Rent, food->Food, transportation->Transport,
books_supplies->Books, entertainment->Entertainment, personal_care/technology/health_wellness/miscellaneous->Other.
preferred_payment_method -> the new payment_method field. Tuition is per term and not used in monthly totals.
