"""Customer Sales Analysis: clean -> explore -> segment -> export for Power BI / Excel.

Usage:
    python src/analysis.py                                   # uses data/raw/Sample-Superstore.csv
    python src/analysis.py --input data/raw/Sample-Superstore.csv
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
CHARTS = OUT / "charts"
sns.set_theme(style="whitegrid", palette="deep")


# ------------------------------------------------------------------ 1. LOAD
def load(path: Path) -> pd.DataFrame:
    try:
        return pd.read_csv(path)
    except UnicodeDecodeError:  # the real Kaggle Superstore file is latin-1
        return pd.read_csv(path, encoding="latin-1")


# ----------------------------------------------------------------- 2. CLEAN
def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    log = {"rows_raw": len(df)}
    df = df.copy()
    df.columns = df.columns.str.strip()

    log["duplicates_removed"] = int(df.duplicated().sum())
    df = df.drop_duplicates()

    for col in df.select_dtypes(include=["object", "string"]):
        df[col] = df[col].str.strip()
    for col in ["Region", "Segment", "Category", "Sub-Category"]:
        df[col] = df[col].str.title()

    # numeric columns that may contain "$" or commas
    df["Sales"] = pd.to_numeric(df["Sales"].astype(str).str.replace(r"[$,]", "", regex=True), errors="coerce")

    for col in ["Order Date", "Ship Date"]:
        df[col] = pd.to_datetime(df[col], errors="coerce", format="%m/%d/%Y")

    log["missing_sales"] = int(df["Sales"].isna().sum())
    df = df.dropna(subset=["Sales", "Order Date"])          # a sale with no amount/date is unusable
    if "State" in df:
        df["State"] = df["State"].fillna("Unknown")

    df["Year"] = df["Order Date"].dt.year
    df["Month"] = df["Order Date"].dt.to_period("M").dt.to_timestamp()
    df["Profit Margin"] = np.where(df["Sales"] > 0, df["Profit"] / df["Sales"], np.nan)
    df["Ship Days"] = (df["Ship Date"] - df["Order Date"]).dt.days

    log["rows_clean"] = len(df)
    return df.reset_index(drop=True), log


# ------------------------------------------------------------------ 3. EDA
def savefig(name):
    plt.tight_layout()
    plt.savefig(CHARTS / name, dpi=150)
    plt.close()


def eda(df: pd.DataFrame) -> dict:
    res = {}

    monthly = df.groupby("Month")[["Sales", "Profit"]].sum()
    res["monthly"] = monthly
    ax = monthly["Sales"].plot(figsize=(10, 4), marker="o", lw=1.5)
    ax.set(title="Monthly Sales Trend", xlabel="", ylabel="Sales")
    savefig("01_monthly_sales.png")

    region = df.groupby("Region").agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"), Orders=("Order ID", "nunique"))
    region["Margin %"] = region["Profit"] / region["Sales"] * 100
    res["region"] = region.sort_values("Sales", ascending=False)
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    res["region"]["Sales"].plot.bar(ax=ax[0], rot=0, title="Sales by Region")
    res["region"]["Margin %"].plot.bar(ax=ax[1], rot=0, color="seagreen", title="Profit Margin % by Region")
    savefig("02_region_performance.png")

    sub = df.groupby(["Category", "Sub-Category"]).agg(Sales=("Sales", "sum"), Profit=("Profit", "sum")).reset_index()
    res["subcat"] = sub.sort_values("Profit")
    plt.figure(figsize=(9, 6))
    colors = ["#c0392b" if p < 0 else "#2e86c1" for p in res["subcat"]["Profit"]]
    plt.barh(res["subcat"]["Sub-Category"], res["subcat"]["Profit"], color=colors)
    plt.title("Profit by Sub-Category (red = loss-making)")
    savefig("03_subcategory_profit.png")

    seg = df.groupby("Segment").agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"),
                                    Customers=("Customer ID", "nunique"), Orders=("Order ID", "nunique"))
    seg["Sales per Customer"] = seg["Sales"] / seg["Customers"]
    res["segment"] = seg
    seg["Sales"].plot.pie(autopct="%1.0f%%", figsize=(5, 5), ylabel="", title="Sales Share by Segment")
    savefig("04_segment_share.png")

    disc = df.assign(Band=pd.cut(df["Discount"], [-0.01, 0, 0.1, 0.2, 0.3, 1], labels=["0%", "<=10%", "<=20%", "<=30%", ">30%"]))
    d = disc.groupby("Band", observed=True)["Profit Margin"].mean() * 100
    res["discount"] = d
    d.plot.bar(rot=0, figsize=(7, 4), color="darkorange", title="Avg Profit Margin % by Discount Band")
    savefig("05_discount_vs_margin.png")

    pivot = df.pivot_table(index=df["Order Date"].dt.year, columns=df["Order Date"].dt.month, values="Sales", aggfunc="sum")
    plt.figure(figsize=(10, 3.5))
    sns.heatmap(pivot, cmap="Blues")
    plt.title("Seasonality: Sales by Year x Month"); plt.xlabel("Month"); plt.ylabel("")
    savefig("06_seasonality_heatmap.png")
    return res


# ------------------------------------------------- 4. CUSTOMER VALUE (CLV/RFM)
def customer_value(df: pd.DataFrame) -> pd.DataFrame:
    snapshot = df["Order Date"].max() + pd.Timedelta(days=1)
    c = df.groupby(["Customer ID", "Customer Name", "Segment"]).agg(
        Recency=("Order Date", lambda s: (snapshot - s.max()).days),
        Frequency=("Order ID", "nunique"),
        Monetary=("Sales", "sum"),
        Profit=("Profit", "sum"),
        FirstOrder=("Order Date", "min"),
        LastOrder=("Order Date", "max"),
    ).reset_index()

    # Historical CLV = total revenue to date (simple, transparent definition)
    c["CLV"] = c["Monetary"]
    tenure_yrs = ((c["LastOrder"] - c["FirstOrder"]).dt.days / 365).clip(lower=1)
    c["Annual Value"] = c["Monetary"] / tenure_yrs

    # RFM scores 1-5 (5 = best); rank() avoids qcut duplicate-edge errors
    c["R"] = pd.qcut(c["Recency"].rank(method="first"), 5, labels=[5, 4, 3, 2, 1]).astype(int)
    c["F"] = pd.qcut(c["Frequency"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    c["M"] = pd.qcut(c["Monetary"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    c["RFM Score"] = c["R"] + c["F"] + c["M"]

    def label(r):
        if r.R >= 4 and r.F >= 4: return "Champions"
        if r.R >= 3 and r.F >= 3: return "Loyal"
        if r.R <= 2 and r.F >= 4: return "At Risk (high value)"
        if r.R <= 2: return "Lapsed"
        return "Potential"
    c["Customer Group"] = c.apply(label, axis=1)

    g = c.groupby("Customer Group")["CLV"].sum().sort_values()
    g.plot.barh(figsize=(8, 4), title="Lifetime Value by Customer Group", color="#2e86c1")
    savefig("07_clv_by_group.png")

    top = c.sort_values("CLV", ascending=False)
    c.attrs["top20_share"] = top.head(int(len(top) * 0.2))["CLV"].sum() / top["CLV"].sum()
    return c


# --------------------------------------------------------------- 5. EXPORTS
def export(df, cust, res):
    df.to_csv(OUT / "clean_sales.csv", index=False)
    cust.drop(columns=["FirstOrder", "LastOrder"]).to_csv(OUT / "customer_value.csv", index=False)
    res["monthly"].reset_index().to_csv(OUT / "monthly_sales.csv", index=False)


def write_summary(df, cust, res, log):
    reg, seg = res["region"], res["segment"]
    worst = res["subcat"].iloc[0]
    yoy = df.groupby("Year")["Sales"].sum().pct_change().dropna() * 100
    peak = res["monthly"]["Sales"].groupby(res["monthly"].index.month).mean().idxmax()
    lines = [
        "# Auto-generated results (from the data you ran)\n",
        f"- Rows: {log['rows_raw']:,} raw -> {log['rows_clean']:,} clean "
        f"({log['duplicates_removed']} duplicates removed, {log['missing_sales']} rows without a sales value dropped)",
        f"- Total sales: {df['Sales'].sum():,.0f} | Total profit: {df['Profit'].sum():,.0f} "
        f"| Overall margin: {df['Profit'].sum() / df['Sales'].sum():.1%}",
        f"- Top region by sales: **{reg.index[0]}** ({reg['Sales'].iloc[0] / reg['Sales'].sum():.0%} of sales); "
        f"highest margin: **{reg['Margin %'].idxmax()}** ({reg['Margin %'].max():.1f}%)",
        f"- Largest segment by sales: **{seg['Sales'].idxmax()}**; highest sales per customer: **{seg['Sales per Customer'].idxmax()}**",
        f"- Least profitable sub-category: **{worst['Sub-Category']}** (profit {worst['Profit']:,.0f})",
        "- Year-over-year sales growth: " + ", ".join(f"{y}: {v:+.1f}%" for y, v in yoy.items()),
        f"- Seasonal peak month (avg): month {peak}",
        f"- Top 20% of customers generate **{cust.attrs['top20_share']:.0%}** of revenue",
        "- Customer groups: " + ", ".join(f"{k} {v}" for k, v in cust["Customer Group"].value_counts().items()),
        "- Avg margin by discount band: " + ", ".join(f"{k} {v:.1f}%" for k, v in res["discount"].items()),
    ]
    (OUT / "summary.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default=str(ROOT / "data" / "raw" / "Sample-Superstore.csv"))
    args = ap.parse_args()
    CHARTS.mkdir(parents=True, exist_ok=True)

    raw = load(Path(args.input))
    df, log = clean(raw)
    res = eda(df)
    cust = customer_value(df)
    export(df, cust, res)
    write_summary(df, cust, res, log)
