# HR Employee Attrition Prediction | Python & Machine Learning

A classification workflow that explores what drives employee attrition and predicts who is at risk of leaving,
using Logistic Regression and Random Forest (Scikit-learn) on the IBM HR Analytics dataset
(1,470 employees, 16.1% attrition).

## Business question
Which factors are associated with employees leaving, and can we flag at-risk employees early enough
for HR to act (retention conversations, pay review, workload changes)?

## Tech stack
Python · Pandas · NumPy · Scikit-learn · Matplotlib · Seaborn

## Project structure
```
data/WA_Fn-UseC_-HR-Employee-Attrition.csv   source data (Kaggle: IBM HR Analytics)
src/attrition_model.py                        EDA -> preprocessing -> feature selection -> models -> evaluation
outputs/                                      charts, model_comparison.csv, summary.md
```

## How to run
```bash
pip install -r requirements.txt
python src/attrition_model.py
```

## Workflow
1. **EDA:** class balance, attrition rate by category, numeric distributions, correlations
2. **Preprocessing:** dropped constant columns (EmployeeCount, StandardHours, Over18) and the ID column; binary-encoded OverTime/Gender; one-hot encoded the remaining categoricals (44 features)
3. **Feature selection:** top 20 features by Random Forest importance, fit on the **training split only** to avoid leakage
4. **Models:** Logistic Regression (scaled, class-weight balanced) and Random Forest (grid-searched, 5-fold stratified CV)
5. **Evaluation:** accuracy, precision, recall, F1, ROC-AUC and confusion matrix on a stratified 80/20 hold-out set (294 employees, 47 leavers)

## Why not just accuracy?
Only 16.1% of employees left, so predicting "stays" for everyone already scores 84.0% accuracy while catching nobody.
The project therefore reports **recall** (how many leavers are caught), F1 and **ROC-AUC** alongside accuracy.

## Results (hold-out test set)
| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | CV ROC-AUC |
|---|---|---|---|---|---|---|
| Logistic Regression | 0.728 | 0.343 | 0.766 | 0.474 | 0.788 | 0.799 |
| Random Forest | 0.803 | 0.415 | 0.574 | 0.482 | 0.779 | 0.774 |

- Logistic Regression catches more leavers (recall 77%: 36 of 47) at the cost of more false alarms (precision 34%).
- Random Forest is more conservative: 27 of 47 leavers caught with fewer false positives (38 vs 69 for Logistic Regression).
- Both models rank employees similarly well (ROC-AUC about 0.78). Neither beats the 84% accuracy baseline, which is why accuracy alone is misleading here.
- With only 47 leavers in the test set, these metrics are noisy, so treat differences between the models as modest.

## Key drivers
- **Overtime:** 30.5% attrition vs 10.4% for employees without overtime. It is also the strongest risk-raising coefficient in Logistic Regression.
- **Pay and tenure:** monthly income, total working years, age and years at company are the top Random Forest drivers. Leavers had a median income of $3,202 vs $5,204 for stayers, and a median tenure of 3 vs 6 years.
- **Marital status and travel:** single employees leave at 25.5% (married 12.5%), and frequent travellers at 24.9% (non-travellers 8.0%).
- **Role:** Sales Representatives show 39.8% attrition, against 2.5% for Research Directors.
- **Promotion:** more years since last promotion raises risk in the Logistic Regression model.

## Recommendations
- Review workload and overtime policies, especially for high-overtime roles
- Check pay and promotion cycles for low-income, early-tenure employees and for Sales Representatives
- Use the model's risk score to *prioritise* retention conversations, not to make decisions about individuals
- Re-train periodically and monitor for drift

## Charts
![Attrition by category](outputs/charts/02_attrition_by_category.png)
![Confusion matrices](outputs/charts/05_confusion_matrices.png)
![Feature importance](outputs/charts/06_feature_importance.png)
![LogReg coefficients](outputs/charts/07_logreg_coefficients.png)

## Limitations
- Associations, not causes; the dataset is small, static and fictional (published by IBM for analytics practice)
- Age, gender and marital status are used as features. In a real HR setting, check fairness and legal constraints before using protected attributes
- Single train/test split on a small number of leavers: metrics vary with the random seed

## Data source
IBM HR Analytics Employee Attrition & Performance (public, Kaggle).
