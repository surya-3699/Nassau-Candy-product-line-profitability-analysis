"""
Run the full analysis and write everything to outputs/.

    python scripts/run_analysis.py

Produces:
    data/clean_data.csv
    outputs/tables/*.csv
    outputs/figures/*.png
    outputs/summary.json   (every number quoted in the reports comes from here)
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import analysis as a  # noqa: E402

FIG = ROOT / "outputs" / "figures"
TAB = ROOT / "outputs" / "tables"
FIG.mkdir(parents=True, exist_ok=True)
TAB.mkdir(parents=True, exist_ok=True)

NAVY, TEAL, ORANGE, RED, GREY = "#1F3A5F", "#2A9D8F", "#E9A23B", "#C8553D", "#8D99AE"
DIV_COLORS = {"Chocolate": NAVY, "Other": ORANGE, "Sugar": TEAL}
FLAG_COLORS = {"Healthy": TEAL, "Watch": ORANGE, "Critical": RED}

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
    "axes.spines.right": False, "axes.titleweight": "bold", "axes.titlesize": 12,
    "figure.dpi": 150, "savefig.bbox": "tight",
})


def short(name: str) -> str:
    return name.replace("Wonka Bar - ", "WB: ")


def main():
    raw = a.load_raw()
    df, log = a.clean_data(raw)
    df.to_csv(ROOT / "data" / "clean_data.csv", index=False)

    p = a.product_metrics(df)
    d = a.division_metrics(df)
    f = a.factory_metrics(df)
    r = a.region_metrics(df)
    m = a.monthly_trend(df)
    dep = a.dependency_summary(p, d)
    rev_par = a.pareto_table(p, "Sales")
    prof_par = a.pareto_table(p, "Gross Profit")

    for name, t in {"product_metrics": p, "division_metrics": d, "factory_metrics": f,
                    "region_metrics": r, "monthly_trend": m, "pareto_revenue": rev_par,
                    "pareto_profit": prof_par,
                    "risk_flags": p[p["Risk Flag"] != "Healthy"]}.items():
        t.to_csv(TAB / f"{name}.csv", index=False, float_format="%.2f")

    # ------------------------------------------------------------------ figures
    # 1. Gross profit and margin by product
    ps = p.sort_values("Gross Profit")
    fig, ax = plt.subplots(1, 2, figsize=(11, 5.2), sharey=True)
    cols = [DIV_COLORS[x] for x in ps["Division"]]
    ax[0].barh(ps["Product Name"].map(short), ps["Gross Profit"], color=cols)
    ax[0].set_xscale("log")
    ax[0].set_title("Gross profit by product ($, log scale)")
    ax[0].xaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax[1].barh(ps["Product Name"].map(short), ps["Gross Margin %"], color=cols)
    ax[1].axvline(a.DEFAULT_THRESHOLD, color=GREY, ls="--", lw=1)
    ax[1].text(a.DEFAULT_THRESHOLD + 1, 0.2, "60% line", color=GREY, fontsize=8)
    ax[1].set_title("Gross margin by product (%)")
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in DIV_COLORS.values()]
    ax[1].legend(handles, DIV_COLORS.keys(), title="Division", loc="lower right", frameon=False)
    fig.tight_layout(); fig.savefig(FIG / "01_product_profit_margin.png"); plt.close(fig)

    # 2. Division revenue vs profit
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    x = np.arange(len(d)); w = 0.38
    ax[0].bar(x - w / 2, d["Sales"], w, label="Sales", color=NAVY)
    ax[0].bar(x + w / 2, d["Gross Profit"], w, label="Gross profit", color=TEAL)
    ax[0].set_xticks(x); ax[0].set_xticklabels(d["Division"])
    ax[0].yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax[0].set_title("Revenue vs profit by division"); ax[0].legend(frameon=False)
    for i, v in enumerate(d["Gross Margin %"]):
        ax[0].text(i - w / 2, d["Sales"].iloc[i] + d["Sales"].max() * 0.025, f"{v:.1f}% margin",
                   ha="center", fontsize=9, color="#1B2430")
    ax[0].set_ylim(0, d["Sales"].max() * 1.15)
    ax[1].bar(d["Division"], d["Revenue Share %"], width=0.38, align="edge", color=NAVY, label="Revenue share")
    ax[1].bar(d["Division"], d["Profit Share %"], width=-0.38, align="edge", color=TEAL, label="Profit share")
    ax[1].set_title("Share of total revenue vs profit (%)"); ax[1].legend(frameon=False)
    fig.tight_layout(); fig.savefig(FIG / "02_division_revenue_profit.png"); plt.close(fig)

    # 3. Margin distribution by division (order lines)
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    order = ["Chocolate", "Sugar", "Other"]
    data = [df.loc[df["Division"] == k, "Margin %"] for k in order]
    bp = ax.boxplot(data, tick_labels=order, patch_artist=True, widths=0.5,
                    medianprops=dict(color="white", lw=2), flierprops=dict(markersize=3))
    for patch, k in zip(bp["boxes"], order):
        patch.set_facecolor(DIV_COLORS[k])
    ax.set_ylabel("Gross margin per order line (%)")
    ax.set_title("Margin distribution by division")
    fig.savefig(FIG / "03_margin_distribution.png"); plt.close(fig)

    # 4. Pareto curves
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.4))
    for axi, t, label in zip(ax, [rev_par, prof_par], ["Revenue", "Gross profit"]):
        axi.bar(t["Rank"], t["Share %"], color=NAVY)
        axi.set_ylabel(f"{label} share (%)")
        ax2 = axi.twinx()
        ax2.plot(t["Rank"], t["Cumulative %"], color=ORANGE, marker="o", ms=4)
        ax2.axhline(80, color=GREY, ls="--", lw=1)
        ax2.set_ylim(0, 105); ax2.set_ylabel("Cumulative (%)")
        ax2.spines["right"].set_visible(True)
        axi.set_xticks(t["Rank"]); axi.set_xlabel("Products ranked by contribution")
        axi.set_title(f"Pareto: {label.lower()}")
    fig.tight_layout(); fig.savefig(FIG / "04_pareto.png"); plt.close(fig)

    # 5. Cost vs sales scatter (product level, log-log)
    fig, ax = plt.subplots(figsize=(8, 5.6))
    for flag, g in p.groupby("Risk Flag"):
        ax.scatter(g["Cost"], g["Sales"], s=np.clip(g["Units"] / 25, 25, 400),
                   color=FLAG_COLORS[flag], alpha=0.85, label=flag, edgecolor="white")
    lim = [10, 40000]
    ax.plot(lim, lim, color=GREY, ls="--", lw=1)
    ax.text(14, 13, "break-even (sales = cost)", color=GREY, fontsize=8, rotation=33)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("Total cost ($)"); ax.set_ylabel("Total sales ($)")
    ax.set_title("Cost vs sales by product (bubble size = units sold)")
    for _, row in p.iterrows():
        if row["Risk Flag"] != "Healthy" and row["Sales"] > 500 or row["Gross Profit"] > 16000 and row["Product Name"].endswith("Caramel"):
            ax.annotate(short(row["Product Name"]), (row["Cost"], row["Sales"]),
                        textcoords="offset points", xytext=(6, -10), fontsize=8)
    from matplotlib.lines import Line2D
    legend_items = [Line2D([0], [0], marker="o", color="w", markerfacecolor=c, markersize=9, label=k)
                    for k, c in FLAG_COLORS.items()]
    ax.legend(handles=legend_items, title="Risk flag", frameon=False, loc="upper left")
    fig.savefig(FIG / "05_cost_vs_sales.png"); plt.close(fig)

    # 6. Monthly trend
    fig, ax = plt.subplots(2, 1, figsize=(9, 5.8), sharex=True, gridspec_kw={"height_ratios": [2, 1.2]})
    ax[0].plot(m["Month"], m["Sales"], color=NAVY, label="Sales")
    ax[0].plot(m["Month"], m["Gross Profit"], color=TEAL, label="Gross profit")
    ax[0].yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax[0].legend(frameon=False); ax[0].set_title("Monthly sales and gross profit")
    ax[1].plot(m["Month"], m["Gross Margin %"], color=ORANGE, marker="o", ms=3)
    ax[1].set_ylim(60, 70); ax[1].set_title("Monthly portfolio gross margin (%)")
    fig.tight_layout(); fig.savefig(FIG / "06_monthly_trend.png"); plt.close(fig)

    # 7. Factory margin
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    fs = f.sort_values("Gross Margin %")
    ax.barh(fs["Factory"], fs["Gross Margin %"], color=NAVY)
    for i, (mg, pr) in enumerate(zip(fs["Gross Margin %"], fs["Profit Share %"])):
        ax.text(mg + 1, i, f"{mg:.1f}%  ({pr:.1f}% of profit)", va="center", fontsize=8)
    ax.set_xlim(0, 100); ax.set_title("Gross margin by factory")
    fig.savefig(FIG / "07_factory_margin.png"); plt.close(fig)

    # ------------------------------------------------------------------ what-if numbers
    total_sales, total_profit = df["Sales"].sum(), df["Gross Profit"].sum()
    bars = p[p["Division"] == "Chocolate"]
    kaz = p[p["Product Name"] == "Kazookles"].iloc[0]
    wall = p[p["Product Name"] == "Lickable Wallpaper"].iloc[0]
    scen = {
        "bars_cost_up_10pct_profit_hit": float(bars["Cost"].sum() * 0.10),
        "bars_cost_up_10pct_profit_hit_pct": float(bars["Cost"].sum() * 0.10 / total_profit * 100),
        "bars_price_down_5pct_profit_hit": float(bars["Sales"].sum() * 0.05),
        "bars_price_down_5pct_profit_hit_pct": float(bars["Sales"].sum() * 0.05 / total_profit * 100),
        "kaz_price_now": float(kaz["Price per Unit"]), "kaz_cost_now": float(kaz["Cost per Unit"]),
        "kaz_price_for_50pct": float(kaz["Cost per Unit"] / 0.5),
        "kaz_price_for_60pct": float(kaz["Cost per Unit"] / 0.4),
        "kaz_gain_if_price_4": float((4.00 - kaz["Price per Unit"]) * kaz["Units"]),
        "kaz_margin_if_price_4": float((4.00 - kaz["Cost per Unit"]) / 4.00 * 100),
        "kaz_margin_if_cost_2": float((kaz["Price per Unit"] - 2.0) / kaz["Price per Unit"] * 100),
        "wall_gain_if_cost_down_10pct": float(wall["Cost"] * 0.10),
        "wall_gain_if_cost_down_10pct_pct_total": float(wall["Cost"] * 0.10 / total_profit * 100),
        "kaz_profit_pct_of_total": float(kaz["Gross Profit"] / total_profit * 100),
    }
    yr = df.groupby(df["Order Date"].dt.year).agg(S=("Sales", "sum"), G=("Gross Profit", "sum"))
    summary = {
        "validation": log,
        "totals": {"sales": float(total_sales), "profit": float(total_profit), "cost": float(df["Cost"].sum()),
                   "units": int(df["Units"].sum()), "margin": float(total_profit / total_sales * 100),
                   "orders": int(df["Order ID"].nunique()), "customers": int(df["Customer ID"].nunique()),
                   "rows": len(df), "products": int(df["Product Name"].nunique())},
        "growth": {"sales_2024": float(yr.loc[2024, "S"]), "sales_2025": float(yr.loc[2025, "S"]),
                   "sales_growth_pct": float((yr.loc[2025, "S"] / yr.loc[2024, "S"] - 1) * 100),
                   "profit_2024": float(yr.loc[2024, "G"]), "profit_2025": float(yr.loc[2025, "G"])},
        "division_growth": {
            k: {"sales_2024": float(v[2024]), "sales_2025": float(v[2025]),
                "growth_pct": float((v[2025] / v[2024] - 1) * 100)}
            for k, v in df.groupby([df["Order Date"].dt.year, "Division"])["Sales"].sum().unstack(0).iterrows()
        },
        "monthly_margin": {"min": float(m["Gross Margin %"].min()), "max": float(m["Gross Margin %"].max()),
                           "std": float(m["Gross Margin %"].std())},
        "dependency": dep,
        "scenarios": scen,
        "products": json.loads(p.round(4).to_json(orient="records")),
        "divisions": json.loads(d.round(4).to_json(orient="records")),
        "factories": json.loads(f.round(4).to_json(orient="records")),
        "regions": json.loads(r.round(4).to_json(orient="records")),
    }
    (ROOT / "outputs" / "summary.json").write_text(json.dumps(summary, indent=2, default=str))
    print("Analysis complete.")
    print(f"  rows: {log['rows_raw']} -> {log['rows_clean']}  |  margin {summary['totals']['margin']:.1f}%")
    print(f"  figures: {len(list(FIG.glob('*.png')))}  tables: {len(list(TAB.glob('*.csv')))}")


if __name__ == "__main__":
    main()
