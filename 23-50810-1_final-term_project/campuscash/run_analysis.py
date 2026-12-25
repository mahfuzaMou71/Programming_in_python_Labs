"""run_analysis.py - runs the whole data-science workflow and saves the results.

Usage:  python run_analysis.py
Creates: data/student_spending_processed.csv, outputs/figures/*.png, outputs/results.txt
"""

import os

import data_science as ds


def main():
    os.makedirs(os.path.join(ds.BASE, "outputs"), exist_ok=True)
    raw = ds.load_raw()
    report = ["=== 1. DATA UNDERSTANDING ===", ds.understand(raw)]

    df, log = ds.clean(raw)
    ds.save_clean(df)
    report += ["", "=== 2. CLEANING AND PREPARATION ===", *log,
               f"Processed file saved: {ds.CLEAN_FILE}"]

    shares = ds.category_shares(df)
    report += ["", "=== 3. EDA ===", "Average spending share per CampusCash category: " + str(shares),
               f"Average total spending: {df['total_spending'].mean():.0f}   "
               f"Average income + aid: {df['total_income'].mean():.0f}",
               f"Students spending more than income + aid: {df['overspends'].mean() * 100:.1f}%",
               "Correlation of total spending with: "
               + df[["monthly_income", "financial_aid", "age", "tuition"]]
               .corrwith(df["total_spending"]).round(3).to_dict().__str__()]
    figures = ds.eda_plots(df)
    report.append(f"{len(figures)} figures saved in outputs/figures")

    cluster_text, _ = ds.cluster_students(df)
    report += ["", "=== 4. MODELLING ===", cluster_text, "", ds.model_overspending(df), "",
               ds.model_total_spending(df)]

    text = "\n".join(report)
    with open(os.path.join(ds.BASE, "outputs", "results.txt"), "w", encoding="utf-8") as file:
        file.write(text)
    print(text)


if __name__ == "__main__":
    main()
