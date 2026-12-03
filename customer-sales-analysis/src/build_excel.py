"""Build outputs/sales_summary.xlsx: clean data + summary tabs driven by live formulas."""
from pathlib import Path
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

OUT = Path(__file__).resolve().parents[1] / "outputs"
df = pd.read_csv(OUT / "clean_sales.csv", parse_dates=["Order Date"])
cols = ["Order ID", "Order Date", "Customer ID", "Segment", "Region", "Category", "Sub-Category",
        "Sales", "Quantity", "Discount", "Profit", "Year"]
df = df[cols]
n = len(df) + 1
F = "Arial"
hdr_font, hdr_fill = Font(name=F, bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1F4E78")

wb = Workbook()
kpi = wb.active; kpi.title = "KPIs"
data = wb.create_sheet("Clean_Data")
data.append(cols)
for r in df.itertuples(index=False):
    data.append([r[0], r[1].to_pydatetime(), *r[2:]])
for c in range(1, len(cols) + 1):
    data.cell(1, c).font, data.cell(1, c).fill = hdr_font, hdr_fill
    data.column_dimensions[get_column_letter(c)].width = 16
for row in data.iter_rows(min_row=2, min_col=2, max_col=2):
    row[0].number_format = "yyyy-mm-dd"
data.freeze_panes = "A2"

col = {c: get_column_letter(i + 1) for i, c in enumerate(cols)}
rng = lambda c: f"Clean_Data!${col[c]}$2:${col[c]}${n}"

def header(ws, row, labels):
    for i, l in enumerate(labels, 1):
        c = ws.cell(row, i, l); c.font, c.fill = hdr_font, hdr_fill; c.alignment = Alignment(horizontal="center")

# ---- KPI sheet
kpi["A1"] = "Customer Sales Analysis: KPI Summary"; kpi["A1"].font = Font(name=F, bold=True, size=14)
kpi["A2"] = "All figures are live formulas over the Clean_Data tab. Each row is one order line item."; kpi["A2"].font = Font(name=F, italic=True, color="666666")
header(kpi, 4, ["Metric", "Value"])
items = [
    ("Total Sales", f"=SUM({rng('Sales')})", "#,##0"),
    ("Total Profit", f"=SUM({rng('Profit')})", "#,##0"),
    ("Profit Margin", "=B6/B5", "0.0%"),
    ("Line Items (rows)", f"=COUNTA({rng('Order ID')})", "#,##0"),
    ("Avg Sales per Line Item", "=B5/B8", "#,##0.00"),
    ("Avg Discount", f"=AVERAGE({rng('Discount')})", "0.0%"),
]
for i, (m, f, nf) in enumerate(items, 5):
    kpi.cell(i, 1, m).font = Font(name=F)
    c = kpi.cell(i, 2, f); c.font = Font(name=F); c.number_format = nf

def breakdown(ws, start, title, field, values):
    ws.cell(start, 1, title).font = Font(name=F, bold=True, size=12)
    header(ws, start + 1, [field, "Sales", "Profit", "Margin %", "Share of Sales"])
    first = start + 2
    for i, v in enumerate(values):
        r = first + i
        ws.cell(r, 1, v).font = Font(name=F)
        ws.cell(r, 2, f'=SUMIFS({rng("Sales")},{rng(field)},$A{r})').number_format = "#,##0"
        ws.cell(r, 3, f'=SUMIFS({rng("Profit")},{rng(field)},$A{r})').number_format = "#,##0;(#,##0)"
        ws.cell(r, 4, f"=IF(B{r}=0,0,C{r}/B{r})").number_format = "0.0%"
        ws.cell(r, 5, f"=B{r}/$B$5").number_format = "0.0%"
        for k in range(2, 6): ws.cell(r, k).font = Font(name=F)
    return first + len(values) + 1

r = 13
for title, field in [("By Region", "Region"), ("By Segment", "Segment"), ("By Category", "Category"), ("By Year", "Year")]:
    vals = sorted(df[field].unique())
    r = breakdown(kpi, r, title, field, vals) + 1

kpi.column_dimensions["A"].width = 22
for c in "BCDE": kpi.column_dimensions[c].width = 16
wb.save(OUT / "sales_summary.xlsx")
print("saved", OUT / "sales_summary.xlsx")
