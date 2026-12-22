"""Thin Streamlit UI shell for FinPilot."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from database import add_budget, delete_budget, get_budgets, initialize_database, save_scenario, bulk_insert_budgets
from modules.budgeting import category_aggregations, portfolio_summary, variance
from modules.config import ALLOWED_UPLOAD_TYPES, CURRENCY_SYMBOL, DEFAULT_WORKSHOP
from modules.costing import cvp_series, gross_profit_per_unit, marginal_costing, product_cost
from modules.io_reports import generate_excel, generate_pdf, import_budgets


st.set_page_config(page_title="FinPilot", page_icon="₹", layout="wide")


@st.cache_resource
def setup_database():
    initialize_database()
    return True


setup_database()

st.markdown("""
<style>
.block-container {padding-top: 1.2rem;}
[data-testid="stMetric"] {border: 1px solid #e2e8f0; border-radius: 12px; padding: 12px;}
.section-caption {color:#64748b;font-size:.9rem;}
</style>
""", unsafe_allow_html=True)


def budgets_frame(period=None, category=None):
    return pd.DataFrame(get_budgets(period=period, category=category))


def variance_frame(df):
    if df.empty:
        return pd.DataFrame(columns=["category", "period", "budgeted", "actual", "CV", "CV_pct", "BU_pct", "classification"])
    output = df.copy()
    calculations = output.apply(
        lambda r: variance(r["actual"], r["budgeted"]), axis=1, result_type="expand"
    )
    calculations.columns = ["CV", "CV_pct", "BU_pct", "classification"]
    return pd.concat([output, calculations], axis=1)


st.sidebar.title("FinPilot")
page = st.sidebar.radio("Navigate", [
    "Overview / Executive Dashboard",
    "Product Costing & Break-Even",
    "Budgeting & Variance",
    "Data Import & Exports",
])

if page == "Overview / Executive Dashboard":
    st.title("Executive Dashboard")
    budgets = budgets_frame()
    if budgets.empty:
        budgeted = actual = net_variance = utilization = 0.0
        dashboard_df = pd.DataFrame()
    else:
        summary = portfolio_summary(budgets.to_dict("records"))
        budgeted = summary["budgeted"]
        actual = summary["actual"]
        net_variance = summary["net_variance"]
        utilization = summary["utilization"]
        dashboard_df = variance_frame(budgets)

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Budgeted", f"{CURRENCY_SYMBOL}{budgeted:,.0f}")
    c2.metric("Actual", f"{CURRENCY_SYMBOL}{actual:,.0f}")
    c3.metric("Variance (A-B)", f"{CURRENCY_SYMBOL}{net_variance:,.0f}")
    c4.metric("Utilization", f"{utilization:.1f}%")
    c5.metric("Break-Even", "See simulator")

    left, right = st.columns(2)
    if not dashboard_df.empty:
        with left:
            fig = go.Figure()
            fig.add_bar(name="Budgeted", x=dashboard_df["category"], y=dashboard_df["budgeted"])
            fig.add_bar(name="Actual", x=dashboard_df["category"], y=dashboard_df["actual"])
            fig.update_layout(barmode="group", title="Budget vs Actual", height=350)
            st.plotly_chart(fig, width="stretch")
        with right:
            aggregate = pd.DataFrame(category_aggregations(budgets.to_dict("records")))
            fig = go.Figure(go.Pie(labels=aggregate["category"], values=aggregate["budgeted"], name="Budget"))
            fig.update_layout(title="Budgeted Cost Mix", height=350)
            st.plotly_chart(fig, width="stretch")
    else:
        st.info("Add budget records to populate the dashboard.")
    st.subheader("Recent persisted records")
    st.dataframe(budgets.head(20), width="stretch", hide_index=True)

elif page == "Product Costing & Break-Even":
    st.title("Product Costing & Break-Even Simulator")
    d = DEFAULT_WORKSHOP
    c1, c2, c3, c4 = st.columns(4)
    dm = c1.number_input("Direct Material per unit (DM)", 0.0, None, d["dm"])
    dl = c2.number_input("Direct Labor per unit (DL)", 0.0, None, d["dl"])
    mo = c3.number_input("Manufacturing Overhead (MO)", 0.0, None, d["mo"])
    quantity = c4.number_input("Quantity (Q)", 0.01, None, d["quantity"])
    c1, c2, c3 = st.columns(3)
    selling_price = c1.number_input("Selling Price (SP)", 0.0, None, d["selling_price"])
    variable_cost = c2.number_input("Variable Cost (VC)", 0.0, None, d["variable_cost"])
    fixed_cost = c3.number_input("Fixed Cost (FC)", 0.0, None, d["fixed_cost"])
    try:
        costing = product_cost(dm, dl, mo, quantity)
        gpu = gross_profit_per_unit(selling_price, costing["CPU"])
        marginal = marginal_costing(selling_price, variable_cost, fixed_cost, quantity)
    except ValueError as exc:
        st.error(str(exc))
    else:
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Total Product Cost", f"{CURRENCY_SYMBOL}{costing['TPC']:,.2f}")
        k2.metric("Cost per Unit", f"{CURRENCY_SYMBOL}{costing['CPU']:,.2f}")
        k3.metric("Gross Profit / Unit", f"{CURRENCY_SYMBOL}{gpu:,.2f}")
        k4.metric("Break-Even Units", "N/A" if marginal["BEP_units"] is None else f"{marginal['BEP_units']:,.0f}")
        if marginal["Contribution"] <= 0:
            st.warning("Contribution is zero or negative. Break-even cannot be calculated.")

        bep = marginal["BEP_units"]
        max_units = max(int(quantity * 1.5), (int(bep) * 2 if bep else int(quantity)))
        series = cvp_series(selling_price, variable_cost, fixed_cost, max_units)
        fig = go.Figure()
        fig.add_scatter(x=series["units"], y=series["revenue"], name="Revenue", mode="lines")
        fig.add_scatter(x=series["units"], y=series["total_cost"], name="Total Cost", mode="lines")
        fig.update_layout(title="CVP Chart", xaxis_title="Units", yaxis_title=CURRENCY_SYMBOL)
        st.plotly_chart(fig, width="stretch")

        if st.button("Save scenario"):
            save_scenario(st.text_input("Scenario name", "Workshop Scenario"), {
                "dm": dm, "dl": dl, "mo": mo, "quantity": quantity,
                "selling_price": selling_price, "variable_cost": variable_cost,
                "fixed_cost": fixed_cost,
            })
            st.success("Scenario saved.")

elif page == "Budgeting & Variance":
    st.title("Budgeting & Variance Tracker")
    with st.expander("Add budget record", expanded=True):
        f1, f2, f3, f4 = st.columns(4)
        category = f1.text_input("Category")
        period = f2.text_input("Period", "2026-12")
        budgeted = f3.number_input("Budgeted", 0.0, None, 0.0)
        actual = f4.number_input("Actual", 0.0, None, 0.0)
        notes = st.text_input("Notes")
        if st.button("Save record"):
            if not category.strip():
                st.error("Category is required.")
            else:
                add_budget(category, period, budgeted, actual, notes)
                st.success("Record saved.")
                st.rerun()

    all_rows = budgets_frame()
    periods = [""] + sorted(all_rows["period"].unique().tolist()) if not all_rows.empty else [""]
    categories = [""] + sorted(all_rows["category"].unique().tolist()) if not all_rows.empty else [""]
    f1, f2 = st.columns(2)
    period_filter = f1.selectbox("Filter period", periods)
    category_filter = f2.selectbox("Filter category", categories)
    filtered = budgets_frame(period_filter or None, category_filter or None)
    if filtered.empty:
        st.info("No records match the filters.")
    else:
        report = variance_frame(filtered)
        def badge(value):
            return f"✅ {value}" if value == "Favorable" else (f"⚠️ {value}" if value == "Unfavorable" else value)
        report["status"] = report["classification"].map(badge)
        st.dataframe(report, width="stretch", hide_index=True)
        for row in report.to_dict("records"):
            c1, c2 = st.columns([5, 1])
            c1.write(f"{row['category']} • {row['period']} • {row['status']}")
            if c2.button("Delete", key=f"delete-{row['id']}"):
                delete_budget(row["id"])
                st.rerun()

else:
    st.title("Data Import & Exports")
    st.subheader("Import Budgets")
    uploaded = st.file_uploader("CSV or XLSX", type=ALLOWED_UPLOAD_TYPES)
    if uploaded:
        preview = pd.read_csv(uploaded) if uploaded.name.lower().endswith(".csv") else pd.read_excel(uploaded, engine="openpyxl")
        uploaded.seek(0)
        preview.columns = [str(c).strip() for c in preview.columns]
        st.caption("Preview (normalized headers are applied during import)")
        st.dataframe(preview.head(20), width="stretch", hide_index=True)
        if st.button("Import file"):
            inserted, skipped, warnings = import_budgets(uploaded, bulk_insert_budgets)
            st.success(f"Inserted: {inserted}")
            st.info(f"Skipped: {skipped}")
            for warning in warnings:
                st.warning(warning)

    st.subheader("Exports")
    budgets = budgets_frame()
    report = variance_frame(budgets)
    excel = generate_excel([
        ("Budgets", budgets),
        ("Variance", report),
    ])
    pdf = generate_pdf("FinPilot CMA Report", [
        ("Budgets", budgets),
        ("Variance", report),
    ])
    c1, c2 = st.columns(2)
    c1.download_button("Download Excel", excel, "finpilot.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch")
    c2.download_button("Download PDF", pdf, "finpilot.pdf", "application/pdf", width="stretch")
