"""
Core analysis functions for the Nassau Candy profitability project.

Everything the dashboard (app.py) and the report script (scripts/run_analysis.py)
needs lives here, so both always agree on the numbers.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "Nassau_Candy_Distributor.csv"

# Product -> factory mapping, copied from the project brief.
FACTORY_MAP = {
    "Wonka Bar - Nutty Crunch Surprise": "Lot's O' Nuts",
    "Wonka Bar - Fudge Mallows": "Lot's O' Nuts",
    "Wonka Bar - Scrumdiddlyumptious": "Lot's O' Nuts",
    "Wonka Bar - Milk Chocolate": "Wicked Choccy's",
    "Wonka Bar - Triple Dazzle Caramel": "Wicked Choccy's",
    "Laffy Taffy": "Sugar Shack",
    "SweeTARTS": "Sugar Shack",
    "Nerds": "Sugar Shack",
    "Fun Dip": "Sugar Shack",
    "Fizzy Lifting Drinks": "Sugar Shack",
    "Everlasting Gobstopper": "Secret Factory",
    "Hair Toffee": "The Other Factory",
    "Lickable Wallpaper": "Secret Factory",
    "Wonka Gum": "Secret Factory",
    "Kazookles": "The Other Factory",
}

CRITICAL_MARGIN = 20.0       # below this, a product is a critical margin risk
DEFAULT_THRESHOLD = 60.0     # default "low margin" line (%), adjustable in the app
HIGH_SALES_SHARE = 5.0       # a product with >= 5% of revenue counts as "high sales"


# --------------------------------------------------------------------------
# 1. Loading, cleaning and validation
# --------------------------------------------------------------------------
def load_raw(path: Path | str = RAW_PATH) -> pd.DataFrame:
    return pd.read_csv(path)


def clean_data(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Validate and standardise the raw data. Returns (clean_df, validation_log)."""
    df = raw.copy()
    log: dict = {"rows_raw": len(df)}

    # standardise labels
    for col in ["Division", "Product Name", "Region", "Ship Mode", "City",
                "State/Province", "Country/Region"]:
        df[col] = df[col].astype(str).str.strip()
    df["Division"] = df["Division"].str.title()
    df["Product Name"] = (df["Product Name"]
                          .str.replace(r"\s*-\s*", " - ", regex=True)
                          .str.replace(r"\s+", " ", regex=True))
    log["product_labels_fixed"] = int((raw["Product Name"].str.strip() != df["Product Name"]).sum())

    # dates (file uses day-month-year)
    df["Order Date"] = pd.to_datetime(df["Order Date"], format="%d-%m-%Y", errors="coerce")
    df["Ship Date"] = pd.to_datetime(df["Ship Date"], format="%d-%m-%Y", errors="coerce")
    log["unparseable_order_dates"] = int(df["Order Date"].isna().sum())

    # missing values
    log["missing_cells"] = int(raw.isna().sum().sum())
    median_units = df["Units"].median()
    log["missing_units_filled"] = int(df["Units"].isna().sum())
    df["Units"] = df["Units"].fillna(median_units)

    # financial validation
    log["duplicate_rows"] = int(df.duplicated().sum())
    log["non_positive_sales"] = int((df["Sales"] <= 0).sum())
    log["non_positive_units"] = int((df["Units"] <= 0).sum())
    log["negative_or_zero_profit"] = int((df["Gross Profit"] <= 0).sum())
    log["negative_cost"] = int((df["Cost"] < 0).sum())
    mismatch = (df["Sales"] - df["Cost"] - df["Gross Profit"]).abs() > 0.02
    log["profit_equation_mismatch"] = int(mismatch.sum())

    # date sanity (informational only, ship date is not used in any metric)
    lag = (df["Ship Date"] - df["Order Date"]).dt.days
    log["ship_lag_min_days"] = int(lag.min())
    log["ship_lag_max_days"] = int(lag.max())
    log["ship_date_min"] = str(df["Ship Date"].min().date())
    log["ship_date_max"] = str(df["Ship Date"].max().date())
    log["order_date_min"] = str(df["Order Date"].min().date())
    log["order_date_max"] = str(df["Order Date"].max().date())

    # drop invalid records (none expected for this file, but the rule is applied)
    bad = ((df["Sales"] <= 0) | (df["Units"] <= 0) | (df["Gross Profit"] <= 0)
           | (df["Cost"] < 0) | mismatch | df["Order Date"].isna() | df.duplicated())
    log["rows_removed"] = int(bad.sum())
    df = df[~bad].copy()
    log["rows_clean"] = len(df)

    # derived columns
    df["Month"] = df["Order Date"].dt.to_period("M").dt.to_timestamp()
    df["Margin %"] = df["Gross Profit"] / df["Sales"] * 100
    df["Factory"] = df["Product Name"].map(FACTORY_MAP)
    return df.reset_index(drop=True), log


def load_clean(path: Path | str = RAW_PATH) -> pd.DataFrame:
    return clean_data(load_raw(path))[0]


# --------------------------------------------------------------------------
# 2. Product-level metrics
# --------------------------------------------------------------------------
def monthly_margin_volatility(df: pd.DataFrame, min_months: int = 3) -> pd.Series:
    """Std-dev (percentage points) of the monthly gross margin per product."""
    m = (df.groupby(["Product Name", "Month"])
           .agg(S=("Sales", "sum"), G=("Gross Profit", "sum")).reset_index())
    m["gm"] = m["G"] / m["S"] * 100
    counts = m.groupby("Product Name")["gm"].count()
    vol = m.groupby("Product Name")["gm"].std()
    return vol.where(counts >= min_months)


def product_metrics(df: pd.DataFrame, threshold: float = DEFAULT_THRESHOLD) -> pd.DataFrame:
    p = (df.groupby(["Product Name", "Division"])
           .agg(Sales=("Sales", "sum"), Units=("Units", "sum"),
                Cost=("Cost", "sum"), Gross_Profit=("Gross Profit", "sum"),
                Orders=("Order ID", "nunique"))
           .reset_index())
    p = p.rename(columns={"Gross_Profit": "Gross Profit"})
    p["Gross Margin %"] = p["Gross Profit"] / p["Sales"] * 100
    p["Profit per Unit"] = p["Gross Profit"] / p["Units"]
    p["Price per Unit"] = p["Sales"] / p["Units"]
    p["Cost per Unit"] = p["Cost"] / p["Units"]
    p["Revenue Contribution %"] = p["Sales"] / p["Sales"].sum() * 100
    p["Profit Contribution %"] = p["Gross Profit"] / p["Gross Profit"].sum() * 100
    p["Margin Volatility (pp)"] = p["Product Name"].map(monthly_margin_volatility(df))
    p["Factory"] = p["Product Name"].map(FACTORY_MAP)
    p["Segment"] = p.apply(lambda r: segment(r, threshold), axis=1)
    p["Risk Flag"], p["Suggested Action"] = zip(*p.apply(lambda r: risk_flag(r, threshold), axis=1))
    return p.sort_values("Gross Profit", ascending=False).reset_index(drop=True)


def segment(row, threshold: float = DEFAULT_THRESHOLD) -> str:
    """Quadrant classification used in the brief."""
    high_sales = row["Revenue Contribution %"] >= HIGH_SALES_SHARE
    high_margin = row["Gross Margin %"] >= threshold
    if high_sales and high_margin:
        return "High-profit / high-margin"
    if high_sales and not high_margin:
        return "High-sales / low-margin"
    if not high_sales and high_margin:
        return "Low-sales / healthy margin"
    return "Low-sales / low-profit"


def risk_flag(row, threshold: float = DEFAULT_THRESHOLD) -> tuple[str, str]:
    m = row["Gross Margin %"]
    if m < CRITICAL_MARGIN:
        if row["Revenue Contribution %"] < 1:
            return "Critical", "Discontinuation review (or reprice)"
        return "Critical", "Reprice urgently"
    if m < threshold:
        return "Watch", "Reprice or renegotiate cost"
    return "Healthy", "Maintain"


# --------------------------------------------------------------------------
# 3. Division, factory and time views
# --------------------------------------------------------------------------
def division_metrics(df: pd.DataFrame) -> pd.DataFrame:
    d = (df.groupby("Division")
           .agg(Sales=("Sales", "sum"), Cost=("Cost", "sum"),
                Gross_Profit=("Gross Profit", "sum"), Units=("Units", "sum"),
                Products=("Product Name", "nunique"))
           .reset_index().rename(columns={"Gross_Profit": "Gross Profit"}))
    d["Gross Margin %"] = d["Gross Profit"] / d["Sales"] * 100
    d["Revenue Share %"] = d["Sales"] / d["Sales"].sum() * 100
    d["Profit Share %"] = d["Gross Profit"] / d["Gross Profit"].sum() * 100
    d["Profit - Revenue Share (pp)"] = d["Profit Share %"] - d["Revenue Share %"]
    # average of product margins (simple mean) as the brief asks for "average margin"
    avg = df.groupby(["Division", "Product Name"]).apply(
        lambda x: x["Gross Profit"].sum() / x["Sales"].sum() * 100, include_groups=False)
    d["Avg Product Margin %"] = d["Division"].map(avg.groupby("Division").mean())
    return d.sort_values("Sales", ascending=False).reset_index(drop=True)


def factory_metrics(df: pd.DataFrame) -> pd.DataFrame:
    f = (df.groupby("Factory")
           .agg(Sales=("Sales", "sum"), Gross_Profit=("Gross Profit", "sum"),
                Products=("Product Name", "nunique"))
           .reset_index().rename(columns={"Gross_Profit": "Gross Profit"}))
    f["Gross Margin %"] = f["Gross Profit"] / f["Sales"] * 100
    f["Profit Share %"] = f["Gross Profit"] / f["Gross Profit"].sum() * 100
    return f.sort_values("Gross Profit", ascending=False).reset_index(drop=True)


def region_metrics(df: pd.DataFrame) -> pd.DataFrame:
    r = (df.groupby("Region")
           .agg(Sales=("Sales", "sum"), Gross_Profit=("Gross Profit", "sum"))
           .reset_index().rename(columns={"Gross_Profit": "Gross Profit"}))
    r["Gross Margin %"] = r["Gross Profit"] / r["Sales"] * 100
    return r.sort_values("Sales", ascending=False).reset_index(drop=True)


def monthly_trend(df: pd.DataFrame) -> pd.DataFrame:
    m = (df.groupby("Month").agg(Sales=("Sales", "sum"), Gross_Profit=("Gross Profit", "sum"))
            .reset_index().rename(columns={"Gross_Profit": "Gross Profit"}))
    m["Gross Margin %"] = m["Gross Profit"] / m["Sales"] * 100
    return m


# --------------------------------------------------------------------------
# 4. Pareto and dependency
# --------------------------------------------------------------------------
def pareto_table(p: pd.DataFrame, value: str) -> pd.DataFrame:
    t = p[["Product Name", value]].sort_values(value, ascending=False).reset_index(drop=True)
    t["Share %"] = t[value] / t[value].sum() * 100
    t["Cumulative %"] = t["Share %"].cumsum()
    t["Rank"] = np.arange(1, len(t) + 1)
    t["Product %"] = t["Rank"] / len(t) * 100
    return t


def products_for_share(t: pd.DataFrame, target: float = 80.0) -> int:
    """Smallest number of products whose cumulative share reaches the target."""
    if t.empty:
        return 0
    return int((t["Cumulative %"] < target - 1e-9).sum() + 1)


def dependency_summary(p: pd.DataFrame, d: pd.DataFrame) -> dict:
    rev = pareto_table(p, "Sales")
    prof = pareto_table(p, "Gross Profit")
    shares = p["Gross Profit"] / p["Gross Profit"].sum()
    top_div = d.sort_values("Profit Share %", ascending=False).iloc[0]
    out = {
        "n_products": len(p),
        "n80_revenue": products_for_share(rev),
        "n80_profit": products_for_share(prof),
        "top1_profit_share": float(prof["Share %"].iloc[0]),
        "top5_profit_share": float(prof["Share %"].head(5).sum()),
        "top5_revenue_share": float(rev["Share %"].head(5).sum()),
        "hhi_profit": float((shares ** 2).sum()),
        "top_division": top_div["Division"],
        "top_division_profit_share": float(top_div["Profit Share %"]),
        "top_division_revenue_share": float(top_div["Revenue Share %"]),
    }
    out["n80_revenue_pct"] = out["n80_revenue"] / out["n_products"] * 100
    out["n80_profit_pct"] = out["n80_profit"] / out["n_products"] * 100
    s = out["top_division_profit_share"]
    out["dependency_level"] = "High" if s >= 80 else "Moderate" if s >= 60 else "Low"
    return out
