# Building the Power BI Dashboard

A `.pbix` file can't be generated from code, so build it in ~45 minutes with this guide, then
save it to this folder and add screenshots to `powerbi/screenshots/`.

## 1. Load data
`Home → Get data → Text/CSV` and load from `outputs/`:
- `clean_sales.csv` (fact table)
- `customer_value.csv` (one row per customer, with RFM + CLV)
- `monthly_sales.csv` (optional)

In Power Query set types: `Order Date`, `Ship Date` = Date; `Sales`, `Profit`, `CLV` = Fixed decimal; `Discount`, `Profit Margin` = Percentage.

## 2. Model
- Create a **Date table** (Modeling → New table):
```DAX
Date = ADDCOLUMNS(
    CALENDAR(MIN(clean_sales[Order Date]), MAX(clean_sales[Order Date])),
    "Year", YEAR([Date]),
    "Month No", MONTH([Date]),
    "Month", FORMAT([Date], "MMM"),
    "Year-Month", FORMAT([Date], "YYYY-MM"))
```
- Relationships: `Date[Date] 1→* clean_sales[Order Date]` and `customer_value[Customer ID] 1→* clean_sales[Customer ID]`.
- Mark `Date` as the date table.

## 3. Measures (create a `_Measures` table)
```DAX
Total Sales    = SUM(clean_sales[Sales])
Total Profit   = SUM(clean_sales[Profit])
Profit Margin  = DIVIDE([Total Profit], [Total Sales])
Orders         = DISTINCTCOUNT(clean_sales[Order ID])
Customers      = DISTINCTCOUNT(clean_sales[Customer ID])
Avg Order Value = DIVIDE([Total Sales], [Orders])

Sales LY       = CALCULATE([Total Sales], SAMEPERIODLASTYEAR('Date'[Date]))
Sales YoY %    = DIVIDE([Total Sales] - [Sales LY], [Sales LY])
Sales MoM %    = VAR prev = CALCULATE([Total Sales], DATEADD('Date'[Date], -1, MONTH))
                 RETURN DIVIDE([Total Sales] - prev, prev)

Avg CLV        = AVERAGE(customer_value[CLV])
Total CLV      = SUM(customer_value[CLV])
Repeat Customer % =
    VAR repeat = COUNTROWS(FILTER(customer_value, customer_value[Frequency] > 1))
    RETURN DIVIDE(repeat, COUNTROWS(customer_value))
Champions %    = DIVIDE(
    CALCULATE(COUNTROWS(customer_value), customer_value[Customer Group] = "Champions"),
    COUNTROWS(customer_value))
```

## 4. Page layout
**Page 1: Executive Overview**
| Visual | Fields |
|---|---|
| 5 KPI cards | Total Sales, Total Profit, Profit Margin, Orders, Avg Order Value (with YoY % as the subtitle) |
| Line chart | X: `Date[Year-Month]`, Y: Total Sales |
| Clustered bar | Region × Total Sales, with Profit Margin as tooltip |
| Donut | Segment × Total Sales |
| Bar | Sub-Category × Total Profit (conditional colour: red if < 0) |
| Slicers | Year, Region, Category |

**Page 2: Customer Value**
| Visual | Fields |
|---|---|
| Cards | Customers, Avg CLV, Repeat Customer %, Champions % |
| Bar | Customer Group × Total CLV |
| Scatter | X: Frequency, Y: Monetary, Details: Customer ID, Colour: Customer Group |
| Table | Top 10 customers by CLV (Top N filter) |
| Slicer | Segment |

## 5. Polish checklist
- One theme (View → Themes), consistent number formats (`$#,##0`, `0.0%`)
- Titles state the takeaway, e.g. "Tables lose money in every region" (only if your data shows this)
- Turn on drill-through from Region → Sub-Category
- Export screenshots to `powerbi/screenshots/` and reference them in the README
