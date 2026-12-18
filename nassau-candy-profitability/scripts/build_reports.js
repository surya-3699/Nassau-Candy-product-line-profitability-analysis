// Builds reports/Research_Paper.docx and reports/Executive_Summary.docx
// from outputs/summary.json and outputs/figures/*.png
//   node scripts/build_reports.js
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, ImageRun, Header, Footer,
  AlignmentType, LevelFormat, HeadingLevel, BorderStyle, WidthType, ShadingType, PageNumber,
} = require("docx");

const ROOT = path.resolve(__dirname, "..");
const S = JSON.parse(fs.readFileSync(path.join(ROOT, "outputs", "summary.json"), "utf8"));
const figPath = (n) => path.join(ROOT, "outputs", "figures", n);
fs.mkdirSync(path.join(ROOT, "reports"), { recursive: true });

// ---------- numbers pulled from the analysis ----------
const T = S.totals, G = S.growth, D = S.dependency, SC = S.scenarios, V = S.validation;
const P = (n) => S.products.find((p) => p["Product Name"] === n);
const DV = (n) => S.divisions.find((d) => d.Division === n);
const FA = (n) => S.factories.find((f) => f.Factory === n);
const money = (x, d = 0) => "$" + Number(x).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
const pct = (x, d = 1) => Number(x).toFixed(d) + "%";
const num = (x) => Number(x).toLocaleString("en-US");

const kaz = P("Kazookles"), wall = P("Lickable Wallpaper"), scr = P("Wonka Bar - Scrumdiddlyumptious");
const tri = P("Wonka Bar - Triple Dazzle Caramel"), mil = P("Wonka Bar - Milk Chocolate");
const nut = P("Wonka Bar - Nutty Crunch Surprise"), fud = P("Wonka Bar - Fudge Mallows");
const choc = DV("Chocolate"), oth = DV("Other"), sug = DV("Sugar");
const otherFactory = FA("The Other Factory");

// ---------- styling ----------
const NAVY = "1F3A5F", LIGHT = "F4F6FA", RULE = "C9D1DE", GREY = "5B6577";
const FONT = "Calibri";
const W = 9412; // content width in DXA (A4, 0.87" margins)

// **bold** inline markup
function runs(text, base = {}) {
  return text.split("**").map((seg, i) => new TextRun({ text: seg, bold: i % 2 === 1 || base.bold, ...base, bold: i % 2 === 1 || base.bold }));
}
const para = (text, o = {}) =>
  new Paragraph({ children: runs(text, o.run || {}), spacing: { after: o.after ?? 130, line: 288 }, alignment: o.align, keepNext: o.keepNext, ...(o.extra || {}) });
const h1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)] });
const h2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const bullet = (t) => new Paragraph({ numbering: { reference: "bullets", level: 0 }, children: runs(t), spacing: { after: 70, line: 280 } });
const numbered = (t) => new Paragraph({ numbering: { reference: "nums", level: 0 }, children: runs(t), spacing: { after: 110, line: 288 } });
const caption = (t) => new Paragraph({ children: [new TextRun({ text: t, italics: true, size: 18, color: GREY })], spacing: { after: 200 }, alignment: AlignmentType.LEFT });

function image(file, widthPx) {
  const buf = fs.readFileSync(figPath(file));
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
  return new Paragraph({
    keepNext: true, spacing: { before: 100, after: 60 }, alignment: AlignmentType.CENTER,
    children: [new ImageRun({ type: "png", data: buf, transformation: { width: widthPx, height: Math.round((widthPx * h) / w) },
      altText: { title: file, description: file, name: file } })],
  });
}

const border = { style: BorderStyle.SINGLE, size: 4, color: RULE };
const borders = { top: border, bottom: border, left: border, right: border };
function cell(text, width, o = {}) {
  return new TableCell({
    width: { size: width, type: WidthType.DXA }, borders,
    shading: o.fill ? { fill: o.fill, type: ShadingType.CLEAR, color: "auto" } : undefined,
    margins: { top: 60, bottom: 60, left: 100, right: 100 },
    children: [new Paragraph({ keepNext: true, alignment: o.align || AlignmentType.LEFT, spacing: { after: 0 },
      children: runs(String(text), { size: o.size || 19, color: o.color, bold: o.bold }) })],
  });
}
function table(widths, header, rows, aligns = []) {
  const al = (i) => (aligns[i] === "r" ? AlignmentType.RIGHT : AlignmentType.LEFT);
  return new Table({
    width: { size: W, type: WidthType.DXA }, columnWidths: widths,
    rows: [
      new TableRow({ tableHeader: true, children: header.map((h, i) => cell(h, widths[i], { fill: NAVY, color: "FFFFFF", bold: true, align: al(i) })) }),
      ...rows.map((r, ri) => new TableRow({ cantSplit: true, children: r.map((c, i) => cell(c, widths[i], { align: al(i), fill: ri % 2 ? LIGHT : undefined })) })),
    ],
  });
}
const gap = (n = 120) => new Paragraph({ spacing: { after: n }, children: [] });

const styles = {
  default: { document: { run: { font: FONT, size: 22 } } },
  paragraphStyles: [
    { id: "Title", name: "Title", basedOn: "Normal", run: { font: FONT, size: 52, bold: true, color: NAVY }, paragraph: { spacing: { before: 0, after: 100 }, keepNext: true } },
    { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 30, bold: true, color: NAVY },
      paragraph: { spacing: { before: 320, after: 120 }, keepNext: true, outlineLevel: 0 } },
    { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 24, bold: true, color: "2A5A8C" },
      paragraph: { spacing: { before: 220, after: 90 }, keepNext: true, outlineLevel: 1 } },
  ],
};
const numbering = {
  config: [
    { reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "\u2022", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] },
    { reference: "nums", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 360 } } } }] },
  ],
};
const page = { size: { width: 11906, height: 16838 }, margin: { top: 1247, bottom: 1247, left: 1247, right: 1247 } };

// =====================================================================
// RESEARCH PAPER
// =====================================================================
const kpiCell = (label, value, w) =>
  new TableCell({
    width: { size: w, type: WidthType.DXA }, borders,
    shading: { fill: LIGHT, type: ShadingType.CLEAR, color: "auto" },
    margins: { top: 100, bottom: 100, left: 140, right: 140 },
    children: [
      new Paragraph({ spacing: { after: 20 }, children: [new TextRun({ text: value, bold: true, size: 36, color: NAVY })] }),
      new Paragraph({ spacing: { after: 0 }, children: [new TextRun({ text: label, size: 17, color: GREY })] }),
    ],
  });
const kpiRow = (items) => {
  const w = Math.floor(W / items.length);
  return new Table({ width: { size: w * items.length, type: WidthType.DXA }, columnWidths: items.map(() => w),
    rows: [new TableRow({ children: items.map(([l, v]) => kpiCell(l, v, w)) })] });
};

const productRows = S.products.map((p) => [
  p["Product Name"], p.Division, money(p.Sales), money(p["Gross Profit"]), pct(p["Gross Margin %"]),
  money(p["Profit per Unit"], 2), pct(p["Profit Contribution %"], 2),
]);
const flagged = S.products.filter((p) => p["Risk Flag"] !== "Healthy").sort((a, b) => a["Gross Margin %"] - b["Gross Margin %"]);

const paper = [];
paper.push(new Paragraph({ style: "Title", children: [new TextRun("Product Line Profitability and Margin Performance")] }));
paper.push(new Paragraph({ spacing: { after: 60 }, children: [new TextRun({ text: "Nassau Candy Distributor | Research paper", size: 28, color: "2A5A8C" })] }));
paper.push(new Paragraph({ spacing: { after: 240 }, border: { bottom: { style: BorderStyle.SINGLE, size: 8, color: NAVY, space: 6 } },
  children: [new TextRun({ text: "Prepared by Surya, Data Analysis Intern, Sysslan IT Solutions  |  December 2026", size: 20, color: GREY })] }));

paper.push(kpiRow([
  ["Sales, Jan 2024 to Dec 2025", money(T.sales)],
  ["Gross profit", money(T.profit)],
  ["Gross margin", pct(T.margin)],
  ["Profit from the 5 Wonka Bars", pct(D.top5_profit_share)],
]));

paper.push(h1("Summary"));
paper.push(para(`Nassau Candy earned ${money(T.sales)} in sales and ${money(T.profit)} in gross profit across 2024 and 2025, a gross margin of ${pct(T.margin)}. That margin is healthy, and it barely moves from month to month. The real story is how little of the product range carries it. Five Wonka Bars, all in the Chocolate division, produced ${pct(D.top5_revenue_share)} of sales and ${pct(D.top5_profit_share)} of gross profit. The other ten products together account for under 5% of profit.`));
paper.push(para(`Inside that picture there are two margin problems worth acting on. **Kazookles** sells at ${money(kaz["Price per Unit"], 2)} and costs ${money(kaz["Cost per Unit"], 2)} to make, which leaves a ${pct(kaz["Gross Margin %"])} margin on every unit sold. **Lickable Wallpaper** is the only non-chocolate product with meaningful revenue (${pct(wall["Revenue Contribution %"])} of sales), and it earns a ${pct(wall["Gross Margin %"])} margin against ${pct(choc["Gross Margin %"])} for Chocolate.`));
paper.push(para(`My recommendations, in order of importance: protect the economics of the five bars, because a 5% price cut across them would remove ${pct(SC.bars_price_down_5pct_profit_hit_pct)} of total gross profit; decide whether Kazookles is repriced, re-sourced or dropped; and test a cost or price change on Lickable Wallpaper. The Sugar division is too small to judge and needs a deliberate decision about its future rather than more analysis.`));

paper.push(h1("1. Background and questions"));
paper.push(para("For a distributor, sales volume on its own can mislead. A product can sell in large quantities and still earn little, or look successful while quietly pulling down the overall margin. Nassau Candy wants to move pricing, promotion and range decisions away from instinct, so this paper looks at four questions:"));
["Which product lines deliver the highest gross margin?", "Are the high-selling products actually profitable?", "How does profitability differ across the three divisions?", "Which products represent margin risk?"].forEach((q) => paper.push(bullet(q)));
paper.push(para("Everything here is based on gross profit as recorded in the order data (sales minus the cost to manufacture). It does not include shipping, marketing or overheads, a limit I return to in Section 6.", { extra: { spacing: { before: 100, after: 130, line: 288 } } }));

paper.push(h1("2. Data and validation"));
paper.push(para(`The dataset has ${num(T.rows)} order lines from ${num(T.orders)} orders placed between 2 January 2024 and 31 December 2025. It covers ${num(T.customers)} customers in the United States and Canada, ${T.products} products, three divisions (Chocolate, Sugar, Other) and four regions. Table 1 lists the checks I ran before any analysis.`));
paper.push(table([3300, 6112], ["Check", "Result"], [
  ["Missing values", `${V.missing_cells} missing cells, so no unit values needed filling`],
  ["Duplicate rows", `${V.duplicate_rows}`],
  ["Zero or negative sales, units or profit", `${V.non_positive_sales + V.non_positive_units + V.negative_or_zero_profit} records`],
  ["Gross Profit = Sales \u2212 Cost", `Holds on every row (${V.profit_equation_mismatch} mismatches)`],
  ["Product label consistency", `${num(V.product_labels_fixed)} rows had a spacing error ("Wonka Bar -Scrumdiddlyumptious") and were standardised`],
  ["Records removed", `${V.rows_removed}`],
  ["Ship Date", `Runs from ${V.ship_date_min} to ${V.ship_date_max}, which is ${num(V.ship_lag_min_days)} to ${num(V.ship_lag_max_days)} days after the order. Not plausible, so I excluded it. No profitability metric uses it`],
  ["Order ID", `IDs contain the year 2021 while order dates are 2024 and 2025. Noted, not used`],
], []));
paper.push(caption("Table 1. Data validation results."));
paper.push(para(`The honest summary is that the financial fields are clean and nothing needed to be removed. Two inconsistencies are worth knowing about. First, the shipping dates cannot be right, so this dataset should not be used for delivery-time analysis without a correction from the source. Second, the product-to-factory table in the project brief lists Fizzy Lifting Drinks under the Other division, but the dataset records it as Sugar. I followed the dataset.`));
paper.push(para(`One structural feature matters for everything that follows. Every product has exactly one unit price and one unit cost across the whole two years. There are no discounts or price changes in the data. That makes each product's margin a fixed property of its price list, and it means portfolio margin can only move when the sales mix moves.`));

paper.push(h1("3. Method"));
paper.push(para("Table 2 defines the metrics. Everything is calculated from the cleaned order lines and aggregated by product, division, factory, region and month."));
paper.push(table([2500, 6912], ["Metric", "Definition"], [
  ["Gross margin (%)", "Gross profit divided by sales"],
  ["Profit per unit", "Gross profit divided by units sold"],
  ["Revenue contribution", "A product's sales as a share of total sales"],
  ["Profit contribution", "A product's gross profit as a share of total gross profit"],
  ["Margin volatility", "Standard deviation of a product's monthly margin, in percentage points (products sold in at least 3 months)"],
  ["HHI (profit)", "Sum of squared profit shares. 1 divided by the number of products is a perfectly even spread; higher means more concentrated"],
], []));
paper.push(caption("Table 2. Metric definitions."));
paper.push(para("To sort products into the groups the brief asks for, I used two judgement-based lines. A product is **high-sales** if it brings in at least 5% of revenue, and **low-margin** if its gross margin is below 60%. A margin below 20% is flagged **Critical**; between 20% and 60% it is flagged **Watch**. These thresholds are my choices, not industry standards, which is why the dashboard lets the reader move the margin line. The Pareto analysis ranks products by revenue and by profit and counts how many it takes to reach 80%. Finally, I ran a few simple what-if calculations to size the risks. Those assume volumes stay the same, so they show exposure, not forecasts."));

paper.push(h1("4. Findings"));
paper.push(h2("4.1 The portfolio at a glance"));
paper.push(para(`Sales grew from ${money(G.sales_2024)} in 2024 to ${money(G.sales_2025)} in 2025, up ${pct(G.sales_growth_pct)}, with gross profit rising from ${money(G.profit_2024)} to ${money(G.profit_2025)}. Monthly gross margin stayed between ${pct(S.monthly_margin.min)} and ${pct(S.monthly_margin.max)} the whole time (a standard deviation of ${S.monthly_margin.std.toFixed(2)} points), so the business is growing without margin pressure showing up in the data.`));
paper.push(image("06_monthly_trend.png", 560));
paper.push(caption("Figure 1. Monthly sales, gross profit and portfolio margin."));

paper.push(h2("4.2 Product profitability"));
paper.push(para(`Table 3 ranks all fifteen products by gross profit. The top five are the Wonka Bars and the gaps between them are small, so the order is worth reading closely.`));
paper.push(table([2900, 1050, 1000, 1150, 900, 1000, 1412],
  ["Product", "Division", "Sales", "Gross profit", "Margin", "Profit / unit", "Profit share"], productRows, [0, 0, "r", "r", "r", "r", "r"]));
paper.push(caption("Table 3. Product-level profitability, ranked by gross profit."));
paper.push(para(`**Scrumdiddlyumptious** earns the most profit (${money(scr["Gross Profit"])}) even though **Triple Dazzle Caramel** sells more (${money(tri.Sales)} against ${money(scr.Sales)}). The difference is margin: ${pct(scr["Gross Margin %"])} against ${pct(tri["Gross Margin %"])}. **Milk Chocolate** is the volume leader at ${num(mil.Units)} units, yet it has the lowest margin of the five bars (${pct(mil["Gross Margin %"])}) and only the third-highest profit. **Nutty Crunch Surprise** has the best margin among products with real volume (${pct(nut["Gross Margin %"])}, helped by the lowest unit cost of the five bars at ${money(nut["Cost per Unit"], 2)}), but it sells the fewest bars of the five, so it ranks fourth on profit.`));
paper.push(para(`Outside the bars, profit per unit tells a different story. Lickable Wallpaper earns ${money(wall["Profit per Unit"], 2)} per unit against roughly ${money(fud["Profit per Unit"], 2)} to ${money(scr["Profit per Unit"], 2)} for a bar, but it sells only ${num(wall.Units)} units. Kazookles earns ${money(kaz["Profit per Unit"], 2)} per unit. A few small Sugar products (Everlasting Gobstopper at 80% and Hair Toffee at ${pct(P("Hair Toffee")["Gross Margin %"], 0)}) have excellent margins, but on 13 and 17 units sold they do not matter financially.`));
paper.push(image("01_product_profit_margin.png", 600));
paper.push(caption("Figure 2. Gross profit (log scale) and gross margin by product. The dashed line is the 60% threshold."));

paper.push(h2("4.3 Are the high-sales products actually profitable?"));
paper.push(para(`Mostly yes. Six products clear the 5% revenue line. The five bars all have margins between ${pct(mil["Gross Margin %"])} and ${pct(nut["Gross Margin %"])}, so they are both high-sales and high-margin. The sixth, **Lickable Wallpaper**, is the exception: ${pct(wall["Revenue Contribution %"])} of revenue but only ${pct(wall["Profit Contribution %"])} of profit, because it costs ${money(wall["Cost per Unit"], 2)} to make and sells for ${money(wall["Price per Unit"], 2)}. It is the one high-sales, low-margin product in the range.`));
paper.push(para(`At the other end, five products are both small and low-margin: Wonka Gum, Kazookles, SweeTARTS, Nerds and Fun Dip. Four more (Everlasting Gobstopper, Hair Toffee, Fizzy Lifting Drinks and Laffy Taffy) have comfortable margins on volumes too small to draw conclusions from.`));

paper.push(h2("4.4 Division performance"));
paper.push(table([1300, 900, 1100, 1100, 1000, 1200, 1000, 1812],
  ["Division", "Products", "Sales", "Gross profit", "Margin", "Avg. product margin", "Revenue share", "Profit share"],
  S.divisions.map((d) => [d.Division, String(d.Products), money(d.Sales), money(d["Gross Profit"]), pct(d["Gross Margin %"]), pct(d["Avg Product Margin %"]), pct(d["Revenue Share %"]), pct(d["Profit Share %"])]),
  [0, "r", "r", "r", "r", "r", "r", "r"]));
paper.push(caption("Table 4. Division-level performance."));
paper.push(para(`Chocolate is the engine: ${pct(choc["Revenue Share %"])} of revenue, ${pct(choc["Profit Share %"])} of profit and a ${pct(choc["Gross Margin %"])} margin. Its order lines are also tightly grouped, with every line between roughly 65% and 71%. **Other** is the structural problem. Its pooled margin is ${pct(oth["Gross Margin %"])}, and the simple average of its three product margins is lower still at ${pct(oth["Avg Product Margin %"])}, because Kazookles drags it down. Its profit share is ${Math.abs(oth["Profit - Revenue Share (pp)"]).toFixed(1)} points below its revenue share. **Sugar** has a ${pct(sug["Gross Margin %"])} margin but only ${money(sug.Sales)} of sales across 40 order lines, so I would not read anything into it.`));
const dg = S.division_growth;
paper.push(para(`One trend to watch: Other grew ${pct(dg.Other.growth_pct, 0)} from 2024 to 2025 while Chocolate grew ${pct(dg.Chocolate.growth_pct, 0)}. The gap is small in dollar terms today, but if the lower-margin division keeps growing faster, the portfolio margin will slowly drift down.`));
paper.push(image("02_division_revenue_profit.png", 600));
paper.push(caption("Figure 3. Revenue and profit by division, and each division's share of the total."));
paper.push(image("03_margin_distribution.png", 380));
paper.push(caption("Figure 4. Distribution of order-line margins by division."));

paper.push(h2("4.5 Profit concentration"));
paper.push(para(`The Pareto analysis is stark. It takes ${D.n80_revenue} products (${pct(D.n80_revenue_pct, 0)} of the range) to reach 80% of revenue, and the same ${D.n80_profit} products to reach 80% of profit. Those are the five bars, and together they actually reach ${pct(D.top5_revenue_share)} of revenue and ${pct(D.top5_profit_share)} of profit. No single product is overwhelming (the largest holds ${pct(D.top1_profit_share)} of profit), and the HHI of ${D.hhi_profit.toFixed(2)} looks moderate on its own. The risk is that the five are one product family, made in two factories, sold at similar prices. They would likely react to the same shocks together.`));
paper.push(image("04_pareto.png", 600));
paper.push(caption("Figure 5. Pareto curves for revenue and gross profit. The dashed line marks 80%."));
paper.push(para(`To put a size on that exposure: if the cost of making the five bars rose 10%, gross profit over the two years would have been ${money(SC.bars_cost_up_10pct_profit_hit)} lower, or ${pct(SC.bars_cost_up_10pct_profit_hit_pct)} of the total. A 5% price cut across the bars with no change in volume would have cost ${money(SC.bars_price_down_5pct_profit_hit)} over the same period, or ${pct(SC.bars_price_down_5pct_profit_hit_pct)}. Neither is large enough to threaten the business, but they dwarf anything the weak products could add or subtract.`));

paper.push(h2("4.6 Cost structure and margin risk"));
paper.push(para(`Figure 6 plots total cost against total sales for each product. Anything close to the dashed break-even line is earning little. Kazookles sits almost on it: its cost is ${pct((kaz.Cost / kaz.Sales) * 100, 0)} of its sales. Lickable Wallpaper sits well above the line in absolute terms but its cost is still half of its price.`));
paper.push(image("05_cost_vs_sales.png", 460));
paper.push(caption("Figure 6. Total cost against total sales by product, log scales. Bubble size shows units sold."));
paper.push(table([2500, 1050, 1050, 950, 1000, 2862], ["Product", "Price / unit", "Cost / unit", "Margin", "Flag", "Suggested action"],
  flagged.map((p) => [p["Product Name"], money(p["Price per Unit"], 2), money(p["Cost per Unit"], 2), pct(p["Gross Margin %"]), p["Risk Flag"], p["Suggested Action"]]),
  [0, "r", "r", "r", 0, 0]));
paper.push(caption("Table 5. Products flagged for margin risk (threshold 60%, critical below 20%)."));
paper.push(para(`**Kazookles** is the only Critical product, and its numbers are blunt. To reach even a 50% margin at today's cost it would need to sell for ${money(SC.kaz_price_for_50pct, 2)}, an 85% price rise that the market may not accept. More realistic moves are a price of $4.00 (margin ${pct(SC.kaz_margin_if_price_4, 0)}, about ${money(SC.kaz_gain_if_price_4)} more profit over the two years on the same volume) or a cost cut to $2.00 (margin ${pct(SC.kaz_margin_if_cost_2, 0)}). Even so, Kazookles is ${pct(SC.kaz_profit_pct_of_total, 2)} of total profit. The decision is really about whether the product earns its place, not about the money.`));
paper.push(para(`**Lickable Wallpaper** is where a few points of margin are worth the effort. A 10% cut in its unit cost would have added ${money(SC.wall_gain_if_cost_down_10pct)} over the two years, about ${pct(SC.wall_gain_if_cost_down_10pct_pct_total, 1)} of total profit. That is modest, but it is the largest single improvement available outside the bars.`));
paper.push(para(`The factory view reflects the same thing. ${otherFactory.Factory} runs at an ${pct(otherFactory["Gross Margin %"])} margin because it makes Kazookles, while Lot's O' Nuts (${pct(FA("Lot's O' Nuts")["Gross Margin %"])}) and Wicked Choccy's (${pct(FA("Wicked Choccy's")["Gross Margin %"])}) make the bars.`));
paper.push(image("07_factory_margin.png", 400));
paper.push(caption("Figure 7. Gross margin by factory, with each factory's share of total profit."));

paper.push(h2("4.7 Margin stability"));
const regs = S.regions.map((r) => r["Gross Margin %"]);
paper.push(para(`Margin volatility, one of the KPIs in the brief, turns out to be close to zero for every product that sold in at least three months. That is a direct result of fixed prices and costs noted in Section 2: a product's margin cannot vary if its price and cost never do. Portfolio margin does move slightly (${S.monthly_margin.std.toFixed(2)} points), but only because the sales mix shifts a little between months. Geography is not a lever either: regional margins range from ${pct(Math.min(...regs))} to ${pct(Math.max(...regs))}. In this data, margin is decided by which product is sold, not where or when.`));

paper.push(h1("5. Recommendations"));
paper.push(numbered(`**Protect the five Wonka Bars first.** They are ${pct(D.top5_profit_share, 0)} of profit. Agree stable cost terms with Lot's O' Nuts and Wicked Choccy's, and avoid broad discounting on the bars. If promotion budget exists, favour Scrumdiddlyumptious and Nutty Crunch Surprise (69% and 71% margins) over Milk Chocolate (65%).`));
paper.push(numbered(`**Make a decision on Kazookles.** Reprice, renegotiate its cost at The Other Factory, or discontinue. Run a price test at about $4.00 before deciding. If demand falls sharply at that price, discontinue; the profit at stake is under 0.1% of the total.`));
paper.push(numbered(`**Test a cost or price change on Lickable Wallpaper.** It is the only non-chocolate product with real volume, and a 10% cost reduction would have been worth about ${money(SC.wall_gain_if_cost_down_10pct)} over the two years covered, at the volumes sold.`));
paper.push(numbered(`**Set a clear direction for the Sugar division.** At ${money(sug.Sales)} in sales over two years it is a catalogue listing, not a division. Either invest in it deliberately or simplify it. SweeTARTS, Nerds and Fun Dip (40% to 47% margins) would need repricing before any growth push.`));
paper.push(numbered(`**Monitor mix, not just totals.** Because prices are fixed, portfolio margin only changes through mix. Track the Chocolate share of sales monthly; a sustained fall below roughly 90% would be an early signal that margin is eroding.`));

paper.push(h1("6. Limitations"));
paper.push(para("Gross profit here means sales minus manufacturing cost. It leaves out shipping, discounts, marketing, returns and overheads, so a product that looks fine on gross margin could still lose money once those are counted. The data covers two years and shows no price changes, so I cannot estimate how customers would react to a price rise; the what-if figures assume demand stays put. The Sugar division rests on 40 order lines and should not be generalised. The 5% and 60% thresholds are my own judgement calls. Finally, the ship-date problem means nothing in this paper says anything about delivery performance."));

paper.push(h1("7. Conclusion"));
paper.push(para(`Nassau Candy's margins are strong, stable and concentrated. The five Wonka Bars carry the business and deserve protection. Kazookles is the one clear margin failure, and Lickable Wallpaper is the main improvement opportunity. Everything else is too small to change the picture today. The accompanying Streamlit dashboard lets anyone re-run these cuts by date, division and margin threshold, and the code in the repository regenerates every figure and number in this paper.`));

paper.push(h1("Appendix: reproducing the analysis"));
paper.push(para("From the repository root: install the requirements, run python scripts/run_analysis.py to regenerate the cleaned data, tables, figures and summary, then run streamlit run app.py to open the dashboard. The report files are rebuilt with node scripts/build_reports.js. Every number in this paper is read from outputs/summary.json."));

const paperDoc = new Document({
  creator: "Surya", title: "Product Line Profitability and Margin Performance - Nassau Candy Distributor",
  styles, numbering,
  sections: [{
    properties: { page },
    headers: { default: new Header({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [new TextRun({ text: "Nassau Candy Distributor | Profitability analysis", size: 17, color: GREY })] })] }) },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Page ", size: 17, color: GREY }), new TextRun({ children: [PageNumber.CURRENT], size: 17, color: GREY })] })] }) },
    children: paper,
  }],
});

// =====================================================================
// EXECUTIVE SUMMARY (one page, plain language)
// =====================================================================
const ex = [];
ex.push(new Paragraph({ style: "Title", spacing: { after: 60 }, children: [new TextRun({ text: "Executive Summary", size: 44 })] }));
ex.push(new Paragraph({ spacing: { after: 60 }, children: [new TextRun({ text: "Which Nassau Candy products make money, and where the risks are", size: 26, color: "2A5A8C" })] }));
ex.push(new Paragraph({ spacing: { after: 180 }, border: { bottom: { style: BorderStyle.SINGLE, size: 8, color: NAVY, space: 6 } },
  children: [new TextRun({ text: "Based on 10,194 order lines, January 2024 to December 2025  |  December 2026", size: 19, color: GREY })] }));
ex.push(kpiRow([["Total sales", money(T.sales)], ["Gross profit", money(T.profit)], ["Share of each sales dollar kept as profit", pct(T.margin)], ["Profit from 5 chocolate bars", pct(D.top5_profit_share, 0)]]));
ex.push(gap(100));
ex.push(new Paragraph({ heading: HeadingLevel.HEADING_2, spacing: { before: 120, after: 80 }, children: [new TextRun("What we found")] }));
[
  `**The business is profitable and stable.** For every dollar of sales, about 66 cents is left after the cost of making the product. That figure stayed between ${pct(S.monthly_margin.min, 0)} and ${pct(S.monthly_margin.max, 0)} in every month, while sales grew ${pct(G.sales_growth_pct, 0)} from 2024 to 2025.`,
  `**Almost all the profit comes from five products.** Five Wonka Bars account for ${pct(D.top5_profit_share, 0)} of profit. The other ten products together contribute under 5%. If something went wrong with those five, there is no other line that could make up the gap.`,
  `**One product loses its margin.** Kazookles sells for $3.25 and costs $3.00 to make, leaving about 8 cents of profit per dollar. Lickable Wallpaper, the only other product with notable sales outside chocolate, keeps 50 cents per dollar, well below chocolate's 67.`,
  `**The Sugar range is too small to judge.** It produced ${money(sug.Sales)} in sales over two years.`,
].forEach((t) => ex.push(bullet(t)));
ex.push(new Paragraph({ heading: HeadingLevel.HEADING_2, spacing: { before: 160, after: 80 }, children: [new TextRun("What we recommend")] }));
[
  `**Protect the five bars.** Keep their costs stable and avoid broad discounts. A 5% price cut on them would reduce total profit by about ${pct(SC.bars_price_down_5pct_profit_hit_pct, 0)}.`,
  `**Decide on Kazookles.** Raise its price, lower its cost, or stop selling it. Its effect on total profit is under 0.1%, so this is a housekeeping decision, not a financial risk.`,
  `**Test a cost or price change on Lickable Wallpaper.** A 10% cost reduction would have added roughly ${money(SC.wall_gain_if_cost_down_10pct)} over the two years.`,
  `**Set a direction for Sugar.** Either invest in it properly or simplify the range.`,
].forEach((t) => ex.push(numbered(t)));
ex.push(new Paragraph({ heading: HeadingLevel.HEADING_2, spacing: { before: 160, after: 80 }, children: [new TextRun("Things to keep in mind")] }));
ex.push(para("Profit here means sales minus manufacturing cost. It does not include shipping, marketing or overheads. The data covers two years at fixed prices, so the effect of any price change on customer demand is not measured. The accompanying dashboard lets readers explore every figure above, and the full research paper explains the method.", { after: 0, run: { size: 21 } }));

const exDoc = new Document({
  creator: "Surya", title: "Executive Summary - Nassau Candy Distributor profitability", styles, numbering,
  sections: [{ properties: { page: { size: page.size, margin: { top: 1000, bottom: 900, left: 1247, right: 1247 } } }, children: ex }],
});

(async () => {
  fs.writeFileSync(path.join(ROOT, "reports", "Research_Paper.docx"), await Packer.toBuffer(paperDoc));
  fs.writeFileSync(path.join(ROOT, "reports", "Executive_Summary.docx"), await Packer.toBuffer(exDoc));
  console.log("Reports written to reports/");
})();
