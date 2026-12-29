"""Executive overview page."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from database import get_budgets, get_scenarios
from modules.budgeting import portfolio_summary, variance
from modules.config import CURRENCY_SYMBOL


def _variance_frame(df):
    if df.empty:
        return pd.DataFrame(columns=["category", "period", "budgeted", "actual",
                                     "CV", "CV_pct", "BU_pct", "classification"])
    output = df.copy()
    rows = [variance(row.actual, row.budgeted) for row in output.itertuples(index=False)]
    calc = pd.DataFrame(rows)
    return pd.concat([output.reset_index(drop=True), calc], axis=1)


def overview():
    st.title("Overview")
    st.caption("Your CMA command centre")

    st.markdown(
        '<div class="how-strip">'
        '<div class="how-step"><b>1. Enter Costs</b><br><span class="section-caption">Product inputs</span></div>'
        '<div class="how-step"><b>2. Track Budget</b><br><span class="section-caption">Plan vs actual</span></div>'
        '<div class="how-step"><b>3. Simulate Profit</b><br><span class="section-caption">Price and volume</span></div>'
        '<div class="how-step"><b>4. Export</b><br><span class="section-caption">Excel or PDF</span></div>'
        '</div>',
        unsafe_allow_html=True,
    )

    period = st.session_state.get("period_filter", "All periods")
    selected_period = None if period.strip().lower() == "all periods" or not period.strip() else period.strip()
    budgets = pd.DataFrame(get_budgets(
        period=selected_period,
        business_id=int(st.session_state.get("business_id", 1)),
    ))
    summary = portfolio_summary(budgets.to_dict("records")) if not budgets.empty else {
        "budgeted": 0.0, "actual": 0.0, "net_variance": 0.0, "utilization": 0.0
    }

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Budgeted", f"{CURRENCY_SYMBOL}{summary['budgeted']:,.0f}")
    k2.metric("Actual", f"{CURRENCY_SYMBOL}{summary['actual']:,.0f}")
    k3.metric("A - B Variance", f"{CURRENCY_SYMBOL}{summary['net_variance']:,.0f}")
    k4.metric("Utilization", f"{summary['utilization']:,.1f}%")

    chart_left, chart_right = st.columns(2)
    if budgets.empty:
        st.info("Add budget records or import a CSV/XLSX file to populate the dashboard.")
    else:
        report = _variance_frame(budgets)
        with chart_left:
            fig = go.Figure()
            fig.add_bar(name="Budgeted", x=report["category"], y=report["budgeted"],
                        marker_color="#93c5fd")
            fig.add_bar(name="Actual", x=report["category"], y=report["actual"],
                        marker_color="#2563eb")
            fig.update_layout(
                title="Budget vs Actual by Category",
                barmode="group", height=390,
                xaxis_title="Category", yaxis_title=CURRENCY_SYMBOL,
                hovermode="x unified",
            )
            st.plotly_chart(fig, width="stretch")
        with chart_right:
            agg = report.groupby("category", as_index=False)[["budgeted", "actual"]].sum()
            fig = go.Figure()
            fig.add_bar(name="Variance", x=agg["category"],
                        y=agg["actual"] - agg["budgeted"],
                        marker_color="#14b8a6")
            fig.add_hline(y=0, line_dash="dash", line_color="#64748b")
            fig.update_layout(
                title="Variance Utilization by Category",
                height=390, xaxis_title="Category",
                yaxis_title=f"{CURRENCY_SYMBOL} (Actual - Budget)",
                hovermode="x unified",
            )
            st.plotly_chart(fig, width="stretch")

    st.subheader("Recent persisted records")
    left, right = st.columns([3, 2])
    with left:
        st.dataframe(budgets.head(20), width="stretch", hide_index=True)
    with right:
        scenarios = pd.DataFrame(get_scenarios(
            int(st.session_state.get("business_id", 1))
        ))
        st.markdown("**Recent saved scenarios**")
        if scenarios.empty:
            st.caption("No scenarios saved yet.")
        else:
            st.dataframe(scenarios.head(8), width="stretch", hide_index=True)
