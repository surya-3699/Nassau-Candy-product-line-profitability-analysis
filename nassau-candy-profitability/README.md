# Product Line Profitability & Margin Performance: Nassau Candy Distributor

Analysis of which Nassau Candy products and divisions actually make money, where margin is at risk, and how
dependent the business is on a few products. Built for the Unified Mentor project brief.

**Headline findings** (Jan 2024 to Dec 2025, 10,194 order lines)

- $141,784 in sales, $93,443 gross profit, 65.9% gross margin, very stable month to month.
- Five Wonka Bars (all Chocolate) generate 92.9% of sales and 95.1% of gross profit.
- Kazookles earns a 7.7% margin (price $3.25, cost $3.00): the one Critical margin risk.
- Lickable Wallpaper is the only high-sales, low-margin product (50% margin).
- The Sugar division is too small (40 order lines, $427) to judge.

## What is in this repository

| Path | What it is |
|---|---|
| `app.py` | Streamlit dashboard (4 modules, 4 filters) |
| `src/analysis.py` | Cleaning, metrics, flags and Pareto logic shared by everything |
| `scripts/run_analysis.py` | Regenerates cleaned data, tables, figures and `outputs/summary.json` |
| `scripts/build_reports.js` | Rebuilds the two Word reports from `summary.json` (optional, needs Node) |
| `data/Nassau_Candy_Distributor.csv` | Raw data (as supplied) |
| `data/clean_data.csv` | Validated, standardised data |
| `outputs/figures`, `outputs/tables` | Charts and result tables |
| `reports/Research_Paper.docx` | Research paper (EDA, insights, recommendations) |
| `reports/Executive_Summary.docx` | One-page plain-language summary |

## Run it locally

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

streamlit run app.py               # opens the dashboard at http://localhost:8501
python scripts/run_analysis.py     # optional: regenerate tables and figures
```

The dashboard cleans the raw CSV itself, so it works without running the analysis script first.

## Dashboard

Sidebar controls: **date range**, **division filter**, **margin threshold slider**, **product search**.

1. **Product profitability** - ranked leaderboard (by profit, margin or profit per unit), profit contribution chart, segment view.
2. **Division performance** - revenue vs profit, margin distribution, division table, factory and monthly margin views.
3. **Cost vs margin diagnostics** - cost vs sales scatter, unit price vs unit cost, margin risk flags with suggested actions (downloadable).
4. **Profit concentration** - Pareto charts, products needed for 80%, dependency indicators (division share, HHI).

## Method in brief

- **Validation:** missing values, duplicates, non-positive sales/units/profit, Gross Profit = Sales - Cost check, label standardisation.
- **Metrics:** gross margin %, profit per unit, revenue and profit contribution, monthly margin volatility.
- **Segments:** "high-sales" = at least 5% of revenue; "low-margin" = below the slider threshold (default 60%).
- **Flags:** Critical below 20% margin; Watch between 20% and the threshold; otherwise Healthy.

## Data notes

- Ship Date values (2026 to 2030) are 904 to 1,642 days after the order date, which is not plausible. They are not used.
- Order IDs contain "2021" while order dates are 2024 and 2025. Not used.
- The brief lists Fizzy Lifting Drinks under Other; the dataset has it under Sugar. The dataset is followed.
- Each product has a single price and cost throughout, so product-level margin volatility is effectively zero.

## Deploying the dashboard (Streamlit Community Cloud)

Push this repository to GitHub, sign in at share.streamlit.io, choose the repo, and set the main file to `app.py`.
