"""
Nassau Candy Distributor - Product Line Profitability & Margin Performance
Run with:  streamlit run app.py
"""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src import analysis as a

st.set_page_config(page_title="Nassau Candy | Profitability", page_icon="🍬", layout="wide")

NAVY, TEAL, ORANGE, RED, GREY = "#1F3A5F", "#2A9D8F", "#E9A23B", "#C8553D", "#8D99AE"
DIV_COLORS = {"Chocolate": NAVY, "Other": ORANGE, "Sugar": TEAL}
FLAG_COLORS = {"Healthy": TEAL, "Watch": ORANGE, "Critical": RED}

st.markdown(
    """
    <style>
      .block-container {padding-top: 1.6rem;}
      div[data-testid="stMetric"] {background:#F4F6FA; border-radius:10px; padding:12px 14px;}
      div[data-testid="stMetricLabel"] p {font-size:0.8rem; color:#5b6577;}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner="Loading data...")
def get_data() -> pd.DataFrame:
    return a.load_clean()


df_all = get_data()

# ------------------------------------------------------------------ sidebar
st.sidebar.title("Filters")
dmin, dmax = df_all["Order Date"].min().date(), df_all["Order Date"].max().date()
date_range = st.sidebar.date_input("Order date range", value=(dmin, dmax), min_value=dmin, max_value=dmax)
divisions = sorted(df_all["Division"].unique())
sel_div = st.sidebar.multiselect("Division", divisions, default=divisions)
threshold = st.sidebar.slider(
    "Margin threshold (%)", 0, 100, int(a.DEFAULT_THRESHOLD), 1,
    help="Products below this gross margin are treated as 'low margin' and flagged as Watch.",
)
search = st.sidebar.text_input("Product search", placeholder="e.g. Wonka, Kazookles")
st.sidebar.caption(
    "Date range and division filters apply to every tab. "
    "Search applies to the product tables and charts on the Overview and Cost tabs."
)

if isinstance(date_range, tuple) and len(date_range) == 2:
    start, end = date_range
else:
    start = end = date_range[0] if isinstance(date_range, tuple) else date_range

mask = (
    (df_all["Order Date"].dt.date >= start)
    & (df_all["Order Date"].dt.date <= end)
    & (df_all["Division"].isin(sel_div))
)
df = df_all[mask]

st.title("Product Line Profitability & Margin Performance")
st.caption("Nassau Candy Distributor  |  Orders from "
           f"{start:%d %b %Y} to {end:%d %b %Y}")

if df.empty:
    st.warning("No orders match the current filters. Widen the date range or select a division.")
    st.stop()

p = a.product_metrics(df, threshold)
d = a.division_metrics(df)
mtrend = a.monthly_trend(df)
dep = a.dependency_summary(p, d)

p_view = p[p["Product Name"].str.contains(search.strip(), case=False, regex=False)] if search.strip() else p

# ------------------------------------------------------------------ KPI strip
tot_s, tot_g = df["Sales"].sum(), df["Gross Profit"].sum()
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Sales", f"${tot_s:,.0f}")
k2.metric("Gross profit", f"${tot_g:,.0f}")
k3.metric("Gross margin", f"{tot_g / tot_s * 100:.1f}%")
k4.metric("Profit per unit", f"${tot_g / df['Units'].sum():.2f}")
k5.metric("Products below threshold", f"{int((p['Gross Margin %'] < threshold).sum())} of {len(p)}")

tab1, tab2, tab3, tab4 = st.tabs(
    ["Product profitability", "Division performance", "Cost vs margin diagnostics", "Profit concentration"]
)

# ------------------------------------------------------------------ tab 1
with tab1:
    st.subheader("Product margin leaderboard")
    if p_view.empty:
        st.info("No product matches that search.")
    else:
        rank_by = st.radio("Rank by", ["Gross Profit", "Gross Margin %", "Profit per Unit"], horizontal=True)
        board = p_view.sort_values(rank_by, ascending=False).reset_index(drop=True)
        board.index = board.index + 1
        cols = ["Product Name", "Division", "Sales", "Units", "Gross Profit", "Gross Margin %",
                "Profit per Unit", "Revenue Contribution %", "Profit Contribution %",
                "Margin Volatility (pp)", "Segment"]
        st.dataframe(
            board[cols],
            width="stretch",
            column_config={
                "Sales": st.column_config.NumberColumn(format="$%.0f"),
                "Gross Profit": st.column_config.NumberColumn(format="$%.0f"),
                "Gross Margin %": st.column_config.ProgressColumn(format="%.1f%%", min_value=0, max_value=100),
                "Profit per Unit": st.column_config.NumberColumn(format="$%.2f"),
                "Revenue Contribution %": st.column_config.NumberColumn(format="%.2f%%"),
                "Profit Contribution %": st.column_config.NumberColumn(format="%.2f%%"),
                "Margin Volatility (pp)": st.column_config.NumberColumn(format="%.2f"),
            },
        )
        st.caption("Margin volatility is the standard deviation of a product's monthly margin, in "
                   "percentage points (shown only for products sold in 3+ months). It is near zero because "
                   "every product sells at one fixed price and cost.")

        c1, c2 = st.columns(2)
        with c1:
            fig = px.bar(board.sort_values("Gross Profit"), x="Gross Profit", y="Product Name", orientation="h",
                         color="Division", color_discrete_map=DIV_COLORS, log_x=True,
                         title="Profit contribution by product (log scale)")
            fig.update_layout(height=430, yaxis_title=None, margin=dict(l=0, r=0, t=50, b=0))
            st.plotly_chart(fig, width="stretch")
        with c2:
            fig = px.scatter(board, x="Revenue Contribution %", y="Gross Margin %", size="Gross Profit",
                             color="Segment", hover_name="Product Name", log_x=True, size_max=45,
                             title="Revenue share vs margin (segments)")
            fig.add_hline(y=threshold, line_dash="dash", line_color=GREY,
                          annotation_text=f"{threshold}% threshold")
            fig.add_vline(x=a.HIGH_SALES_SHARE, line_dash="dot", line_color=GREY,
                          annotation_text=f"{a.HIGH_SALES_SHARE:.0f}% of revenue")
            fig.update_layout(height=430, margin=dict(l=0, r=0, t=50, b=0))
            st.plotly_chart(fig, width="stretch")

# ------------------------------------------------------------------ tab 2
with tab2:
    st.subheader("Division performance")
    c1, c2 = st.columns(2)
    with c1:
        long = d.melt(id_vars="Division", value_vars=["Sales", "Gross Profit"], var_name="Metric", value_name="USD")
        fig = px.bar(long, x="Division", y="USD", color="Metric", barmode="group",
                     color_discrete_map={"Sales": NAVY, "Gross Profit": TEAL}, title="Revenue vs profit")
        fig.update_layout(height=380, margin=dict(l=0, r=0, t=50, b=0))
        st.plotly_chart(fig, width="stretch")
    with c2:
        fig = px.box(df, x="Division", y="Margin %", color="Division", color_discrete_map=DIV_COLORS,
                     title="Margin distribution (order lines)")
        fig.update_layout(height=380, showlegend=False, margin=dict(l=0, r=0, t=50, b=0))
        st.plotly_chart(fig, width="stretch")

    show = d[["Division", "Products", "Sales", "Gross Profit", "Gross Margin %", "Avg Product Margin %",
              "Revenue Share %", "Profit Share %", "Profit - Revenue Share (pp)"]]
    st.dataframe(
        show, width="stretch", hide_index=True,
        column_config={
            "Sales": st.column_config.NumberColumn(format="$%.0f"),
            "Gross Profit": st.column_config.NumberColumn(format="$%.0f"),
            "Gross Margin %": st.column_config.NumberColumn(format="%.1f%%"),
            "Avg Product Margin %": st.column_config.NumberColumn(format="%.1f%%"),
            "Revenue Share %": st.column_config.NumberColumn(format="%.1f%%"),
            "Profit Share %": st.column_config.NumberColumn(format="%.1f%%"),
            "Profit - Revenue Share (pp)": st.column_config.NumberColumn(format="%+.2f"),
        },
    )
    weakest = d.sort_values("Gross Margin %").iloc[0]
    strongest = d.sort_values("Gross Margin %").iloc[-1]
    st.info(
        f"**{strongest['Division']}** has the highest margin ({strongest['Gross Margin %']:.1f}%). "
        f"**{weakest['Division']}** has the lowest ({weakest['Gross Margin %']:.1f}%), "
        f"and its profit share is {weakest['Profit - Revenue Share (pp)']:+.1f} points versus its revenue share."
    )

    c3, c4 = st.columns(2)
    with c3:
        st.markdown("**Factory view**")
        fm = a.factory_metrics(df)
        fig = px.bar(fm.sort_values("Gross Margin %"), x="Gross Margin %", y="Factory", orientation="h",
                     text=fm.sort_values("Gross Margin %")["Gross Margin %"].round(1).astype(str) + "%",
                     color_discrete_sequence=[NAVY])
        fig.update_layout(height=300, yaxis_title=None, margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig, width="stretch")
    with c4:
        st.markdown("**Monthly portfolio margin**")
        fig = px.line(mtrend, x="Month", y="Gross Margin %", markers=True, color_discrete_sequence=[ORANGE])
        fig.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0), yaxis_range=[60, 70])
        st.plotly_chart(fig, width="stretch")

# ------------------------------------------------------------------ tab 3
with tab3:
    st.subheader("Cost vs margin diagnostics")
    pv = p_view
    c1, c2 = st.columns([3, 2])
    with c1:
        fig = px.scatter(pv, x="Cost", y="Sales", size="Units", color="Risk Flag", hover_name="Product Name",
                         color_discrete_map=FLAG_COLORS, log_x=True, log_y=True, size_max=45,
                         hover_data={"Gross Margin %": ":.1f", "Cost": ":,.0f", "Sales": ":,.0f"},
                         title="Total cost vs total sales (log scale)")
        lo, hi = float(min(p["Cost"].min(), p["Sales"].min())), float(max(p["Cost"].max(), p["Sales"].max()))
        fig.add_trace(go.Scatter(x=[lo, hi], y=[lo, hi], mode="lines", name="Break-even",
                                 line=dict(color=GREY, dash="dash")))
        fig.update_layout(height=450, margin=dict(l=0, r=0, t=50, b=0))
        st.plotly_chart(fig, width="stretch")
    with c2:
        fig = px.bar(pv.sort_values("Cost per Unit"), x="Cost per Unit", y="Product Name", orientation="h",
                     title="Unit cost vs unit price", color_discrete_sequence=[RED])
        fig.add_trace(go.Bar(x=pv.sort_values("Cost per Unit")["Price per Unit"],
                             y=pv.sort_values("Cost per Unit")["Product Name"], orientation="h",
                             name="Price per unit", marker_color=NAVY, opacity=0.35))
        fig.update_layout(height=450, barmode="overlay", yaxis_title=None, showlegend=False,
                          margin=dict(l=0, r=0, t=50, b=0))
        st.plotly_chart(fig, width="stretch")

    st.markdown(f"**Margin risk flags** (threshold {threshold}%, critical below {a.CRITICAL_MARGIN:.0f}%)")
    flags = pv[pv["Risk Flag"] != "Healthy"].sort_values("Gross Margin %")
    if flags.empty:
        st.success("No products fall below the margin threshold in the current selection.")
    else:
        st.dataframe(
            flags[["Product Name", "Division", "Risk Flag", "Suggested Action", "Gross Margin %",
                   "Price per Unit", "Cost per Unit", "Sales", "Gross Profit"]],
            width="stretch", hide_index=True,
            column_config={
                "Gross Margin %": st.column_config.NumberColumn(format="%.1f%%"),
                "Price per Unit": st.column_config.NumberColumn(format="$%.2f"),
                "Cost per Unit": st.column_config.NumberColumn(format="$%.2f"),
                "Sales": st.column_config.NumberColumn(format="$%.0f"),
                "Gross Profit": st.column_config.NumberColumn(format="$%.0f"),
            },
        )
        st.download_button("Download flagged products (CSV)", flags.round(2).to_csv(index=False),
                           "margin_risk_flags.csv", "text/csv")

# ------------------------------------------------------------------ tab 4
with tab4:
    st.subheader("Profit concentration (Pareto)")
    rev = a.pareto_table(p, "Sales")
    prof = a.pareto_table(p, "Gross Profit")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Products for 80% of revenue", f"{dep['n80_revenue']} of {dep['n_products']}",
              f"{dep['n80_revenue_pct']:.0f}% of range", delta_color="off")
    c2.metric("Products for 80% of profit", f"{dep['n80_profit']} of {dep['n_products']}",
              f"{dep['n80_profit_pct']:.0f}% of range", delta_color="off")
    c3.metric(f"{dep['top_division']} share of profit", f"{dep['top_division_profit_share']:.1f}%")
    c4.metric("Dependency level", dep["dependency_level"], f"HHI {dep['hhi_profit']:.2f}", delta_color="off")

    c1, c2 = st.columns(2)
    for col, t, label in [(c1, rev, "Revenue"), (c2, prof, "Gross profit")]:
        fig = go.Figure()
        fig.add_bar(x=t["Product Name"].str.replace("Wonka Bar - ", "WB: "), y=t["Share %"],
                    name="Share", marker_color=NAVY)
        fig.add_scatter(x=t["Product Name"].str.replace("Wonka Bar - ", "WB: "), y=t["Cumulative %"],
                        name="Cumulative", yaxis="y2", mode="lines+markers", line=dict(color=ORANGE))
        fig.add_hline(y=80, line_dash="dash", line_color=GREY, yref="y2")
        fig.update_layout(title=f"Pareto: {label.lower()}", height=420, showlegend=False,
                          yaxis=dict(title="Share (%)"),
                          yaxis2=dict(title="Cumulative (%)", overlaying="y", side="right", range=[0, 105]),
                          xaxis=dict(tickangle=-45), margin=dict(l=0, r=0, t=50, b=0))
        col.plotly_chart(fig, width="stretch")

    if dep["dependency_level"] == "High":
        st.warning(
            f"**Over-dependency:** {dep['n80_profit']} products ({dep['n80_profit_pct']:.0f}% of the range) generate "
            f"over 80% of profit, and the {dep['top_division']} division alone supplies "
            f"{dep['top_division_profit_share']:.1f}% of it. A price or cost shock on those lines would hit "
            "the whole business."
        )
    else:
        st.success("Profit is reasonably spread across the current selection.")
    st.caption("HHI = sum of squared profit shares (0 to 1). With 15 products, a perfectly even spread gives 0.07; "
               "values above 0.25 are usually treated as highly concentrated.")

st.divider()
st.caption("Data: Nassau_Candy_Distributor.csv  |  Gross margin = Gross Profit / Sales  |  "
           "Built with Streamlit and Plotly")
