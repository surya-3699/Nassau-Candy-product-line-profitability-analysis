# Nassau Candy Distributor: Product Line Profitability & Margin Performance

**Which products actually make Nassau Candy money, which ones only look busy, and how exposed is the business if its best sellers stumble?**

This project answers those questions with 10,194 order lines (January 2024 to December 2025). It includes a cleaned dataset, an interactive Streamlit dashboard, a research paper and a one-page executive summary. I built it as part of my Data Analysis internship project brief from Unified Mentor.

**Live dashboard:** [open the app](https://YOUR-APP-NAME.streamlit.app)  
*(link goes here after deployment)*

---

## The short version

| | |
|---|---|
| Sales | **$141,784** |
| Gross profit | **$93,443** |
| Gross margin | **65.9%**, between 64.5% and 66.7% in every single month |
| Share of profit from five Wonka Bars | **95.1%** |
| Weakest product | **Kazookles**: costs $3.00, sells for $3.25, so a **7.7%** margin |
| Only high-sales, low-margin product | **Lickable Wallpaper**: 5.5% of revenue, 50% margin |

The margin is healthy and steady. The risk is that almost all of it rests on one product family. Five chocolate bars, made in two factories and sold at similar prices, carry the business. If a cost increase or a price cut hit those five, nothing else in the range could make up for it.

---

## Proof it runs

This is the dashboard running on my own machine at `localhost:8501`:

![Dashboard running locally](docs/screenshots/00_running_locally.png)

---

## The dashboard

Four tabs match the modules in the project brief. The sidebar has the four controls the brief asks for: **date range**, **division filter**, **margin threshold slider** and **product search**.

### 1. Product profitability
A ranked leaderboard (by gross profit, gross margin or profit per unit), profit contribution by product, and a revenue-share vs margin view that sorts products into the quadrants from the brief.

![Product profitability tab](docs/screenshots/01_product_profitability.png)

### 2. Division performance
Revenue vs profit by division, how margins are distributed inside each one, plus a factory view and the monthly margin trend.

![Division performance tab](docs/screenshots/02_division_performance.png)

### 3. Cost vs margin diagnostics
Total cost against total sales for each product, unit price against unit cost, and a table of products flagged for repricing, cost renegotiation or a discontinuation review. The flagged list can be downloaded as a CSV.

![Cost vs margin diagnostics tab](docs/screenshots/03_cost_vs_margin.png)

### 4. Profit concentration
Pareto charts for revenue and profit, how many products it takes to reach 80%, and dependency indicators.

![Profit concentration tab](docs/screenshots/04_profit_concentration.png)

### The filters at work
Searching for "kazookles" narrows every product chart and table on the Overview and Cost tabs to that one product. Here it shows up as the only critical risk.

![Filters and product search](docs/screenshots/05_filters_product_search.png)

---

## What the analysis found

**1. Profit is concentrated in five products.** It takes 5 of 15 products to reach 80% of revenue, and the same 5 to reach 80% of profit. Together they generate 92.9% of revenue and 95.1% of profit, all in the Chocolate division.

![Pareto analysis](outputs/figures/04_pareto.png)

**2. Sales rank and profit rank are not the same thing.** Triple Dazzle Caramel sells the most dollars, but Scrumdiddlyumptious earns more profit (69.4% margin against 65.3%). Milk Chocolate sells the most units and has the lowest margin of the five bars.

![Gross profit and margin by product](outputs/figures/01_product_profit_margin.png)

**3. Two products are worth acting on.** Kazookles earns about 8 cents on every dollar of sales. Lickable Wallpaper has real revenue but only a 50% margin. Most other small products are too small to matter either way.

![Cost vs sales by product](outputs/figures/05_cost_vs_sales.png)

**4. Margin is stable because prices and costs are fixed.** Every product has one price and one cost across the whole two years, so a product's margin can't move. The portfolio margin shifts only slightly with the sales mix. Regional margins are all between 65.5% and 66.4%.

### What I would do about it

1. **Protect the five bars.** Keep costs stable and avoid broad discounts. A 5% price cut on them would have cost 7.0% of total profit.
2. **Decide on Kazookles.** Reprice, renegotiate its cost, or drop it. It is under 0.1% of profit, so this is about whether it earns its place, not about the money.
3. **Test a cost or price change on Lickable Wallpaper.** A 10% cost cut would have added about $393 over the two years.
4. **Set a direction for the Sugar division.** It made $427 in two years. Either invest in it properly or simplify it.

The full reasoning, tables and caveats are in the [research paper](reports/Research_Paper.docx). The [executive summary](reports/Executive_Summary.docx) is one page in plain language.

---

## Repository layout

```
nassau-candy-profitability/
├── app.py                     Streamlit dashboard
├── requirements.txt
├── src/analysis.py            cleaning, metrics, risk flags, Pareto logic (shared by everything)
├── scripts/
│   ├── run_analysis.py        regenerates clean data, tables, figures and summary.json
│   └── build_reports.js       rebuilds the Word reports (optional, needs Node.js)
├── data/
│   ├── Nassau_Candy_Distributor.csv    raw data, as supplied
│   └── clean_data.csv                  validated and standardised
├── outputs/
│   ├── figures/               charts used in the paper
│   ├── tables/                result tables as CSV
│   └── summary.json           every number quoted in the reports
├── reports/
│   ├── Research_Paper.docx
│   └── Executive_Summary.docx
└── docs/screenshots/          images used in this README
```

---

## Run it yourself

You need Python 3.10 or newer.

```bash
git clone https://github.com/surya-3699/Nassau-Candy-product-line-profitability-analysis.git
cd Nassau-Candy-product-line-profitability-analysis

python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

streamlit run app.py            # opens http://localhost:8501
```

The dashboard cleans the raw CSV itself, so nothing else has to run first. To regenerate the tables and figures:

```bash
python scripts/run_analysis.py
```

---

## How I approached it

**Cleaning and validation.** I checked for missing values, duplicates, zero or negative sales, units and profit, and whether Gross Profit equals Sales minus Cost on every row. The financial fields turned out to be clean, so no rows were removed. The one fix was a label inconsistency: `Wonka Bar -Scrumdiddlyumptious` was missing a space on 2,064 rows.

**Metrics.** Gross margin, profit per unit, revenue contribution and profit contribution for each product, plus monthly margin volatility.

**Judgement calls.** I treat a product as *high-sales* if it brings in at least 5% of revenue, and *low-margin* if it falls below 60%. Below 20% it is flagged *Critical*. These lines are my own choices rather than industry standards, so the slider in the dashboard lets you move the margin line yourself.

## Things in the data you should know about

- **Ship dates are not usable.** They run from 2026 to 2030, which is 904 to 1,642 days after the order. No profitability metric uses them, but this dataset shouldn't be used for delivery analysis without a fix from the source.
- **Order IDs contain "2021"** while order dates are in 2024 and 2025. Noted, not used.
- **Fizzy Lifting Drinks** is listed under *Other* in the brief but under *Sugar* in the dataset. I followed the dataset.
- **Margin volatility is near zero** for every product, because each has one fixed price and cost. The KPI is in the report for completeness.

## Limitations

- Gross profit here means sales minus manufacturing cost. It excludes shipping, marketing, returns and overheads, so a product that looks fine here could still lose money once those are counted.
- Two years of data with no price changes means I can't estimate how customers would react to a price rise. The what-if figures assume demand stays the same.
- The Sugar division rests on 40 order lines, so I wouldn't generalise from it.

## Tech stack

Python, pandas, NumPy, Plotly, Matplotlib, Streamlit. The reports are built with docx (Node.js).

---

**Author:** Surya, Data Analysis Intern, Sysslan IT Solutions  
Project brief: *Product Line Profitability & Margin Performance Analysis for Nassau Candy Distributor* (Unified Mentor)
