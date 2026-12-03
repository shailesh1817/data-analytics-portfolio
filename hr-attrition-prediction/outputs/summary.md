# Auto-generated results (from the data you ran)

- Employees: 1,470 | attrition rate: 16.1% | features after encoding: 44 -> selected 20
- Dropped columns (constant/identifier): EmployeeCount, Over18, StandardHours, EmployeeNumber
- Best RF params: {'max_depth': 5, 'min_samples_leaf': 3, 'n_estimators': 400}

| Model               |   Accuracy |   Precision |   Recall |    F1 |   ROC_AUC |   CV_ROC_AUC |
|:--------------------|-----------:|------------:|---------:|------:|----------:|-------------:|
| Logistic Regression |      0.728 |       0.343 |    0.766 | 0.474 |     0.788 |        0.799 |
| Random Forest       |      0.803 |       0.415 |    0.574 | 0.482 |     0.779 |        0.774 |

- Random Forest confusion matrix (test set): TN=209, FP=38, FN=20, TP=27
- Top drivers (RF): MonthlyIncome, OverTime, TotalWorkingYears, Age, YearsAtCompany
- Largest risk-raising coefficients (LR): OverTime, YearsSinceLastPromotion, NumCompaniesWorked
- Largest risk-lowering coefficients (LR): TotalWorkingYears, YearsWithCurrManager, MonthlyIncome
- Baseline: always predicting 'Stayed' scores 84.0% accuracy, so look at recall/F1/AUC, not accuracy alone.