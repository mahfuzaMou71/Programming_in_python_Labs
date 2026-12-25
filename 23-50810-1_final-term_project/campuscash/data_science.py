"""data_science.py - the data-science workflow for the final-term project.

Steps: load -> understand -> clean/prepare -> category mapping -> EDA plots -> modelling.
Source of the data: data/student_spending_Dataset.csv (student spending dataset, 1000 students).
The numbers in the dataset are monthly amounts per student, except tuition (per term).
"""

import os

import matplotlib
matplotlib.use("Agg")          # draw to files; run_analysis.py needs no window
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import silhouette_score
from sklearn.model_selection import cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

BASE = os.path.dirname(os.path.abspath(__file__))
RAW_FILE = os.path.join(BASE, "data", "student_spending_Dataset.csv")
CLEAN_FILE = os.path.join(BASE, "data", "student_spending_processed.csv")
FIG_DIR = os.path.join(BASE, "outputs", "figures")
RANDOM_STATE = 42

# dataset column -> CampusCash category (the link between the dataset and the app)
CATEGORY_MAP = {
    "food": "Food",
    "transportation": "Transport",
    "books_supplies": "Books",
    "housing": "Rent",
    "entertainment": "Entertainment",
    "personal_care": "Other",
    "technology": "Other",
    "health_wellness": "Other",
    "miscellaneous": "Other",
}
SPEND_COLUMNS = list(CATEGORY_MAP.keys())
APP_CATEGORIES = ["Food", "Transport", "Books", "Rent", "Entertainment", "Other"]


# ----------------------------------------------------------- load / understand
def load_raw(path=RAW_FILE):
    return pd.read_csv(path)


def understand(df):
    """Return a text report: shape, types, missing values, duplicates, statistics."""
    lines = [f"Rows, columns : {df.shape}",
             f"Missing values: {int(df.isna().sum().sum())}",
             f"Duplicate rows: {int(df.duplicated().sum())}",
             "", "Column types:", df.dtypes.to_string(), "",
             "Basic statistics:", df.describe().round(1).T.to_string()]
    return "\n".join(lines)


# ------------------------------------------------------------------- cleaning
def clean(df):
    """Clean and prepare the data. Returns (clean dataframe, list of log messages)."""
    log = []
    df = df.copy()

    unnamed = [c for c in df.columns if c.startswith("Unnamed")]
    if unnamed:                       # the file has a leftover index column
        df = df.drop(columns=unnamed)
        log.append(f"Dropped the leftover index column {unnamed}.")

    before = len(df)
    df = df.drop_duplicates()
    log.append(f"Removed {before - len(df)} duplicate rows.")

    missing = int(df.isna().sum().sum())
    df = df.dropna()
    log.append(f"Handled {missing} missing values (dropped rows with gaps).")

    for col in ("gender", "year_in_school", "major", "preferred_payment_method"):
        df[col] = df[col].astype(str).str.strip()
    log.append("Stripped spaces in the text columns.")

    # outliers (IQR rule) are only counted: the values are all in realistic ranges
    numeric = df.select_dtypes(include="number")
    q1, q3 = numeric.quantile(0.25), numeric.quantile(0.75)
    iqr = q3 - q1
    outliers = int(((numeric < q1 - 1.5 * iqr) | (numeric > q3 + 1.5 * iqr)).sum().sum())
    log.append(f"Outliers found with the IQR rule: {outliers} (none removed).")

    # new columns
    df["total_spending"] = df[SPEND_COLUMNS].sum(axis=1)
    df["total_income"] = df["monthly_income"] + df["financial_aid"]
    df["balance"] = df["total_income"] - df["total_spending"]
    df["overspends"] = (df["balance"] < 0).astype(int)
    for app_category in APP_CATEGORIES:
        columns = [c for c, name in CATEGORY_MAP.items() if name == app_category]
        df["app_" + app_category] = df[columns].sum(axis=1)
    log.append("Added total_spending, total_income, balance, overspends and one "
               "column per CampusCash category (app_Food ... app_Other).")
    log.append("Tuition is per term, so it is kept but left out of monthly totals.")
    return df, log


def save_clean(df, path=CLEAN_FILE):
    df.to_csv(path, index=False)


def category_shares(df):
    """Average share (in %) of the monthly spending of one student per CampusCash category."""
    totals = np.array([df["app_" + c].sum() for c in APP_CATEGORIES], dtype=float)
    shares = totals / totals.sum() * 100
    return {name: round(float(s), 1) for name, s in zip(APP_CATEGORIES, shares)}


def load_benchmark():
    """Used by the app: the average student's category shares. Returns {} if no file."""
    try:
        df, _ = clean(load_raw())
    except (OSError, ValueError, KeyError):
        return {}
    return category_shares(df)


# ----------------------------------------------------------------------- EDA
def _save(fig, name):
    os.makedirs(FIG_DIR, exist_ok=True)
    path = os.path.join(FIG_DIR, name)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return path


def eda_plots(df):
    """Create the EDA figures and return their file paths."""
    sns.set_theme(style="whitegrid")
    paths = []

    shares = category_shares(df)
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(list(shares.keys()), list(shares.values()), color="#3b6ea5")
    ax.set_title("Average share of monthly spending by category")
    ax.set_ylabel("% of spending")
    paths.append(_save(fig, "01_category_shares.png"))

    fig, ax = plt.subplots(figsize=(7, 4))
    sns.histplot(df["total_spending"], bins=30, kde=True, ax=ax, color="#3b6ea5")
    ax.set_title("Distribution of total monthly spending")
    ax.set_xlabel("Total monthly spending")
    paths.append(_save(fig, "02_total_spending_distribution.png"))

    fig, ax = plt.subplots(figsize=(9, 7))
    cols = ["age", "monthly_income", "financial_aid", "tuition"] + SPEND_COLUMNS + ["total_spending"]
    sns.heatmap(df[cols].corr(), annot=True, fmt=".2f", cmap="coolwarm", center=0,
                annot_kws={"size": 7}, ax=ax)
    ax.set_title("Correlation heatmap")
    paths.append(_save(fig, "03_correlation_heatmap.png"))

    fig, ax = plt.subplots(figsize=(7, 4))
    order = ["Freshman", "Sophomore", "Junior", "Senior"]
    sns.barplot(data=df, x="year_in_school", y="total_spending", order=order,
                color="#3b6ea5", ax=ax)
    ax.set_title("Average total spending by year in school")
    paths.append(_save(fig, "04_spending_by_year.png"))

    fig, ax = plt.subplots(figsize=(8, 4))
    sns.barplot(data=df, x="major", y="total_spending", color="#3b6ea5", ax=ax)
    ax.set_title("Average total spending by major")
    paths.append(_save(fig, "05_spending_by_major.png"))

    fig, ax = plt.subplots(figsize=(7, 5))
    sns.scatterplot(data=df, x="total_income", y="total_spending", hue="overspends",
                    palette={0: "#2a9d8f", 1: "#e76f51"}, s=18, ax=ax)
    lim = [0, max(df["total_income"].max(), df["total_spending"].max())]
    ax.plot(lim, lim, "k--", linewidth=1)
    ax.set_title("Income (with aid) vs spending - dashed line: spending = income")
    paths.append(_save(fig, "06_income_vs_spending.png"))

    fig, ax = plt.subplots(figsize=(6, 4))
    counts = df["preferred_payment_method"].value_counts()
    ax.bar(counts.index, counts.values, color="#3b6ea5")
    ax.set_title("Preferred payment method")
    ax.set_ylabel("Students")
    paths.append(_save(fig, "07_payment_methods.png"))
    return paths


# ------------------------------------------------------------------ modelling
def cluster_students(df):
    """KMeans on the standardised spending columns. Returns (results text, labelled df)."""
    scaled = StandardScaler().fit_transform(df[SPEND_COLUMNS])
    scores = {}
    for k in range(2, 7):
        labels = KMeans(n_clusters=k, n_init=10, random_state=RANDOM_STATE).fit_predict(scaled)
        scores[k] = silhouette_score(scaled, labels)
    best_k = max(scores, key=scores.get)
    model = KMeans(n_clusters=best_k, n_init=10, random_state=RANDOM_STATE).fit(scaled)
    out = df.copy()
    out["cluster"] = model.labels_
    lines = ["KMeans clustering of spending habits",
             "Silhouette score per k: " + ", ".join(f"k={k}: {v:.3f}" for k, v in scores.items()),
             f"Chosen k = {best_k}", "", "Average monthly spending per cluster:"]
    lines.append(out.groupby("cluster")[SPEND_COLUMNS + ["total_spending"]].mean().round(0).to_string())
    lines.append("")
    lines.append("Students per cluster: " + out["cluster"].value_counts().sort_index().to_string().replace("\n", ", "))
    if scores[best_k] < 0.25:
        lines.append("Note: the silhouette score is low, so the groups overlap strongly. "
                     "Spending habits in this dataset form a continuum, not clear groups.")
    # picture of the clusters (2 principal components computed with NumPy)
    centred = scaled - scaled.mean(axis=0)
    _, _, vt = np.linalg.svd(centred, full_matrices=False)
    points = centred @ vt[:2].T
    fig, ax = plt.subplots(figsize=(6, 5))
    sns.scatterplot(x=points[:, 0], y=points[:, 1], hue=out["cluster"], palette="tab10", s=16, ax=ax)
    ax.set_title(f"Spending clusters (k={best_k}) on two principal components")
    ax.set_xlabel("PC1")
    ax.set_ylabel("PC2")
    _save(fig, "08_clusters.png")
    return "\n".join(lines), out


def _preprocessor(numeric, categorical):
    return ColumnTransformer([("num", StandardScaler(), numeric),
                              ("cat", OneHotEncoder(handle_unknown="ignore"), categorical)])


def model_overspending(df):
    """Predict whether a student spends more than income + aid. Returns a results text."""
    categorical = ["gender", "year_in_school", "major", "preferred_payment_method"]
    y = df["overspends"]
    baseline = max(y.mean(), 1 - y.mean())
    lines = ["Classification: does the student spend more than income + aid?",
             f"Overspending students: {y.mean() * 100:.1f}%  "
             f"(always guessing the majority class gives {baseline * 100:.1f}% accuracy)", ""]

    def run(name, numeric, estimator):
        pipe = Pipeline([("prep", _preprocessor(numeric, categorical)), ("model", estimator)])
        scores = cross_val_score(pipe, df[numeric + categorical], y, cv=5, scoring="accuracy")
        lines.append(f"{name:<44} accuracy {scores.mean() * 100:5.1f}% (+/- {scores.std() * 100:.1f})")

    lines.append("A) With income and aid as features (the budget rule is partly built in):")
    with_money = ["age", "monthly_income", "financial_aid", "tuition"]
    run("   Logistic regression", with_money,
        LogisticRegression(max_iter=1000))
    run("   Random forest", with_money,
        RandomForestClassifier(n_estimators=200, random_state=RANDOM_STATE))
    lines.append("B) Without income and aid (profile only):")
    run("   Logistic regression", ["age", "tuition"], LogisticRegression(max_iter=1000))
    run("   Random forest", ["age", "tuition"],
        RandomForestClassifier(n_estimators=200, random_state=RANDOM_STATE))
    return "\n".join(lines)


def model_total_spending(df):
    """Linear regression for total spending. Returns a results text (R-squared by 5-fold CV)."""
    categorical = ["gender", "year_in_school", "major", "preferred_payment_method"]
    numeric = ["age", "monthly_income", "financial_aid", "tuition"]
    pipe = Pipeline([("prep", _preprocessor(numeric, categorical)), ("model", LinearRegression())])
    scores = cross_val_score(pipe, df[numeric + categorical], df["total_spending"],
                             cv=5, scoring="r2")
    text = ["Regression: can we predict total monthly spending from the profile?",
            f"Linear regression, 5-fold cross-validated R-squared = {scores.mean():.3f}"]
    if scores.mean() < 0.05:
        text.append("R-squared is close to zero: age, income, aid, tuition, gender, year, major and "
                    "payment method explain almost none of the variation in spending.")
    return "\n".join(text)
