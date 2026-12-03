# Customer Sales Analysis | Python, Power BI & Excel

End-to-end analysis of the **Sample - Superstore** retail dataset (9,994 order line items, 5,009 orders,
793 customers, 2014-2017): data cleaning, exploratory analysis, customer lifetime value / RFM segmentation,
an Excel summary workbook and a Power BI dashboard.

## Business questions
1. Which regions, segments and product lines drive revenue, and which drive *profit*?
2. How do sales trend over time, and is there seasonality?
3. How much does discounting hurt margin?
4. Who are the most valuable customers, and who is at risk of churning?

## Tech stack
Python (Pandas, NumPy, Matplotlib, Seaborn) · Excel (openpyxl, formulas) · Power BI (DAX)

## Project structure
```
data/raw/Sample-Superstore.csv   source data (Kaggle: Sample - Superstore)
src/analysis.py                  clean -> EDA -> CLV/RFM -> exports
src/build_excel.py               Excel workbook with live formulas
outputs/                         clean data, charts, summary.md, sales_summary.xlsx
powerbi/POWERBI_GUIDE.md         data model, DAX measures, page layout
```

## How to run
```bash
pip install -r requirements.txt
python src/analysis.py
python src/build_excel.py
```

## Data cleaning
The raw file was already in good shape (no missing values or duplicates were found), so cleaning focused on
making it analysis-ready and robust:
- Validated for duplicates and nulls (the script handles them if present)
- Trimmed whitespace, standardised text casing, converted `Sales` to numeric
- Parsed `Order Date` / `Ship Date` with an explicit `%m/%d/%Y` format
- Engineered `Year`, `Month`, `Profit Margin`, `Ship Days`

## Methods
- **Customer lifetime value (CLV):** historical value = total revenue per customer to date (plus an annualised value). It is a descriptive metric, not a predictive model.
- **RFM segmentation:** recency, frequency and monetary scored 1-5 by quintile, grouped into Champions / Loyal / Potential / At Risk (high value) / Lapsed.

## Key findings
- **Overall:** sales of $2.30M and profit of $286K, a 12.5% margin. Sales grew +29.5% in 2016 and +20.4% in 2017 after a 2.8% dip in 2015.
- **Region:** West leads on both sales (32%) and margin (14.9%). Central has the weakest margin at 7.9%, and 27.7% of its line items carry discounts above 20% (West: 3.7%).
- **Product:** Technology (17.4% margin) and Office Supplies (17.0%) are healthy, while Furniture earns only 2.5%. Tables (-$17.7K) and Bookcases (-$3.5K) lose money overall.
- **Discounting:** the average margin is 34% on undiscounted lines, but -11.5% at 21-30% discount and -91.5% above 30%. Lines discounted more than 20% are 14% of the total yet lose $135K, nearly half of the $286K profit.
- **Seasonality:** September, November and December together produce about 43% of annual sales.
- **Customers:** the top 20% of customers generate 48% of revenue. 81 "At Risk (high value)" customers (average CLV $4,352, 15% of total CLV) have high spend but have not ordered recently.

## Recommendations
1. **Cap discounts at around 20%** and review pricing on Tables, Bookcases and Central-region deals. Heavy discounting explains most of the loss-making lines.
2. **Run a win-back campaign** for the 81 high-value at-risk customers, since each one is worth more than the average customer.
3. **Plan inventory and marketing for Q4**, plus a September ramp-up, to capture the seasonal peak.
4. **Protect Champions and Loyal customers** (53% of CLV) with retention offers instead of discounts.

## Charts
![Monthly sales](outputs/charts/01_monthly_sales.png)
![Region](outputs/charts/02_region_performance.png)
![Sub-category profit](outputs/charts/03_subcategory_profit.png)
![Discount vs margin](outputs/charts/05_discount_vs_margin.png)
![CLV groups](outputs/charts/07_clv_by_group.png)

## Dashboard
Built in Power BI following `powerbi/POWERBI_GUIDE.md`. Add screenshots here (`powerbi/screenshots/`).

## Limitations
Observed associations only: discounts and margin move together, but this analysis cannot prove that discounting
*caused* the losses. The dataset is a fictional sample from 2014-2017.

## Data source
Sample - Superstore dataset (public, Kaggle).
