"""HR Attrition Prediction: preprocess -> select features -> Logistic Regression & Random Forest -> evaluate.

Usage:
    python src/attrition_model.py
    python src/attrition_model.py
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (ConfusionMatrixDisplay, accuracy_score, classification_report,
                             confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_score, train_test_split
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
CHARTS = OUT / "charts"
SEED = 42
sns.set_theme(style="whitegrid")


def save(name):
    plt.tight_layout(); plt.savefig(CHARTS / name, dpi=150); plt.close()


# ---------------------------------------------------------------- 1. EDA
def eda(df):
    rate = (df["Attrition"] == "Yes").mean()
    plt.figure(figsize=(4, 4))
    df["Attrition"].value_counts().plot.bar(rot=0, color=["#2e86c1", "#c0392b"], title=f"Attrition (rate {rate:.1%})")
    save("01_class_balance.png")

    cats = [c for c in ["OverTime", "MaritalStatus", "BusinessTravel", "Department", "JobRole"] if c in df]
    fig, axes = plt.subplots(1, len(cats), figsize=(4 * len(cats), 4))
    for ax, c in zip(axes, cats):
        (df.groupby(c)["Attrition"].apply(lambda s: (s == "Yes").mean() * 100).sort_values()
         .plot.barh(ax=ax, color="#c0392b", title=f"Attrition % by {c}"))
        ax.set_ylabel("")
    save("02_attrition_by_category.png")

    nums = ["Age", "MonthlyIncome", "YearsAtCompany", "DistanceFromHome"]
    fig, axes = plt.subplots(1, 4, figsize=(16, 3.8))
    for ax, c in zip(axes, nums):
        sns.boxplot(data=df, x="Attrition", y=c, ax=ax, palette=["#2e86c1", "#c0392b"], hue="Attrition", legend=False)
    save("03_numeric_vs_attrition.png")

    corr = df.select_dtypes("number").assign(Attrition=(df["Attrition"] == "Yes").astype(int)).corr()["Attrition"].drop("Attrition")
    corr.reindex(corr.abs().sort_values().index).tail(12).plot.barh(figsize=(7, 5), title="Top numeric correlations with Attrition")
    save("04_correlation_with_attrition.png")
    return rate


# ---------------------------------------------------------- 2. PREPROCESS
def preprocess(df):
    df = df.copy()
    y = (df.pop("Attrition") == "Yes").astype(int)
    dropped = [c for c in df if df[c].nunique() <= 1]                    # constants (EmployeeCount, StandardHours, Over18)
    dropped += [c for c in ["EmployeeNumber"] if c in df]                # identifier
    df = df.drop(columns=dropped)
    df["OverTime"] = (df["OverTime"] == "Yes").astype(int)
    if "Gender" in df: df["Gender"] = (df["Gender"] == "Male").astype(int)
    X = pd.get_dummies(df, drop_first=True, dtype=int)
    return X, y, dropped


def select_features(X, y, k=20):
    """Keep the top-k features by random-forest importance (fit on training data only)."""
    rf = RandomForestClassifier(n_estimators=300, random_state=SEED, class_weight="balanced", n_jobs=-1).fit(X, y)
    imp = pd.Series(rf.feature_importances_, index=X.columns).sort_values(ascending=False)
    return list(imp.head(k).index)


# ------------------------------------------------------------ 3. MODELS
def evaluate(name, model, Xte, yte, proba=None):
    pred = model.predict(Xte)
    proba = model.predict_proba(Xte)[:, 1] if proba is None else proba
    m = dict(Model=name, Accuracy=accuracy_score(yte, pred), Precision=precision_score(yte, pred, zero_division=0),
             Recall=recall_score(yte, pred), F1=f1_score(yte, pred), ROC_AUC=roc_auc_score(yte, proba))
    print(f"\n=== {name} ===\n{classification_report(yte, pred, target_names=['Stayed', 'Left'], zero_division=0)}")
    return m, confusion_matrix(yte, pred)


def main(path):
    CHARTS.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(path, encoding="utf-8-sig")  # file starts with a BOM
    rate = eda(df)
    X, y, dropped = preprocess(df)

    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, stratify=y, random_state=SEED)
    feats = select_features(Xtr, ytr)          # selection on TRAIN only -> no leakage
    Xtr, Xte = Xtr[feats], Xte[feats]

    scaler = StandardScaler().fit(Xtr)
    Xtr_s, Xte_s = scaler.transform(Xtr), scaler.transform(Xte)
    cv = StratifiedKFold(5, shuffle=True, random_state=SEED)

    # Logistic regression (scaled, class-balanced)
    lr = LogisticRegression(max_iter=2000, class_weight="balanced", C=0.5, random_state=SEED).fit(Xtr_s, ytr)
    lr_m, lr_cm = evaluate("Logistic Regression", lr, Xte_s, yte)
    lr_m["CV_ROC_AUC"] = cross_val_score(lr, Xtr_s, ytr, cv=cv, scoring="roc_auc").mean()

    # Random forest, tuned with a small grid search on recall-friendly F1
    grid = GridSearchCV(
        RandomForestClassifier(class_weight="balanced", random_state=SEED, n_jobs=-1),
        {"n_estimators": [200, 400], "max_depth": [5, 8, None], "min_samples_leaf": [3, 8]},
        scoring="f1", cv=cv, n_jobs=-1).fit(Xtr, ytr)
    rf = grid.best_estimator_
    rf_m, rf_cm = evaluate("Random Forest", rf, Xte, yte)
    rf_m["CV_ROC_AUC"] = cross_val_score(rf, Xtr, ytr, cv=cv, scoring="roc_auc").mean()

    # ---- charts
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, cm, t in [(axes[0], lr_cm, "Logistic Regression"), (axes[1], rf_cm, "Random Forest")]:
        ConfusionMatrixDisplay(cm, display_labels=["Stayed", "Left"]).plot(ax=ax, cmap="Blues", colorbar=False)
        ax.set_title(t)
    save("05_confusion_matrices.png")

    imp = pd.Series(rf.feature_importances_, index=feats).sort_values()
    imp.tail(12).plot.barh(figsize=(7, 5), color="#2e86c1", title="Random Forest: top feature importances")
    save("06_feature_importance.png")

    coef = pd.Series(lr.coef_[0], index=feats).sort_values()
    top = pd.concat([coef.head(6), coef.tail(6)])
    top.plot.barh(figsize=(7, 5), color=["#2e86c1" if v < 0 else "#c0392b" for v in top],
                  title="Logistic Regression coefficients (red = raises attrition risk)")
    save("07_logreg_coefficients.png")

    # ---- results
    results = pd.DataFrame([lr_m, rf_m]).set_index("Model").round(3)
    results.to_csv(OUT / "model_comparison.csv")
    tn, fp, fn, tp = rf_cm.ravel()
    lines = [
        "# Auto-generated results (from the data you ran)\n",
        f"- Employees: {len(df):,} | attrition rate: {rate:.1%} | features after encoding: {X.shape[1]} -> selected {len(feats)}",
        f"- Dropped columns (constant/identifier): {', '.join(dropped)}",
        f"- Best RF params: {grid.best_params_}\n",
        results.to_markdown(), "",
        f"- Random Forest confusion matrix (test set): TN={tn}, FP={fp}, FN={fn}, TP={tp}",
        f"- Top drivers (RF): {', '.join(imp.sort_values(ascending=False).head(5).index)}",
        f"- Largest risk-raising coefficients (LR): {', '.join(coef.sort_values(ascending=False).head(3).index)}",
        f"- Largest risk-lowering coefficients (LR): {', '.join(coef.head(3).index)}",
        f"- Baseline: always predicting 'Stayed' scores {1 - y_te_rate(yte):.1%} accuracy, so look at recall/F1/AUC, not accuracy alone.",
    ]
    (OUT / "summary.md").write_text("\n".join(lines))
    print("\n".join(lines))


def y_te_rate(y):
    return float(np.mean(y))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default=str(ROOT / "data" / "WA_Fn-UseC_-HR-Employee-Attrition.csv"))
    main(ap.parse_args().input)
