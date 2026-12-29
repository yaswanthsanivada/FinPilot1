"""Profitability analysis page."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from database import add_expense, add_revenue, get_expenses, get_revenues
from modules.config import CURRENCY_SYMBOL
from modules.profitability import profitability


def profitability_page():
    st.title("Profitability Analysis")
    business_id = int(st.session_state.get("business_id", 1))
    period = st.session_state.get("period_filter", "All periods")
    selected_period = None if period in ("", "All periods") else period

    with st.expander("Record revenue", expanded=False):
        with st.form("add_revenue"):
            c1, c2, c3 = st.columns(3)
            revenue_period = c1.text_input("Period", "2026-12")
            category = c2.text_input("Revenue category", "Sales")
            amount = c3.number_input("Amount", min_value=0.0, value=0.0)
            c1, c2 = st.columns(2)
            quantity = c1.number_input("Quantity", min_value=0.0, value=0.0)
            notes = c2.text_input("Notes")
            submitted = st.form_submit_button("Add revenue")
        if submitted:
            try:
                add_revenue(revenue_period, category, amount, quantity, notes, business_id)
                st.success("Revenue recorded.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))

    with st.expander("Record operating expense", expanded=False):
        with st.form("add_expense"):
            c1, c2, c3 = st.columns(3)
            expense_period = c1.text_input("Period", "2026-12")
            expense_category = c2.text_input("Expense category", "Operating")
            expense_amount = c3.number_input("Amount", min_value=0.0, value=0.0)
            expense_notes = st.text_input("Notes")
            submitted_expense = st.form_submit_button("Add expense")
        if submitted_expense:
            try:
                add_expense(expense_period, expense_category, expense_amount,
                            expense_notes, business_id)
                st.success("Expense recorded.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))

    revenues = pd.DataFrame(get_revenues(business_id, selected_period))
    expenses = pd.DataFrame(get_expenses(business_id, selected_period))
    revenue_total = revenues["amount"].sum() if not revenues.empty else 0.0
    expense_total = expenses["amount"].sum() if not expenses.empty else 0.0

    c1, c2, c3, c4 = st.columns(4)
    cogs = c1.number_input("Cost of goods sold", min_value=0.0, value=0.0)
    operating_expenses = c2.number_input("Operating expenses override",
                                          min_value=0.0,
                                          value=float(expense_total))
    other_income = c3.number_input("Other income", min_value=0.0, value=0.0)
    finance_cost = c4.number_input("Finance cost", min_value=0.0, value=0.0)
    tax = st.number_input("Tax", min_value=0.0, value=0.0)

    try:
        result = profitability(revenue_total, cogs, operating_expenses,
                               other_income, finance_cost, tax)
    except ValueError as exc:
        st.error(str(exc))
        return

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Revenue", f"{CURRENCY_SYMBOL}{result['Revenue']:,.2f}")
    k2.metric("Gross Profit", f"{CURRENCY_SYMBOL}{result['Gross_Profit']:,.2f}")
    k3.metric("Operating Profit", f"{CURRENCY_SYMBOL}{result['Operating_Profit']:,.2f}")
    k4.metric("Net Profit", f"{CURRENCY_SYMBOL}{result['Net_Profit']:,.2f}")

    fig = go.Figure()
    fig.add_bar(
        x=["Revenue", "COGS", "Operating Expenses", "Net Profit"],
        y=[result["Revenue"], result["COGS"], result["Operating_Expenses"],
           result["Net_Profit"]],
        marker_color=["#2563eb", "#f59e0b", "#ef4444", "#14b8a6"],
    )
    fig.update_layout(title="Profitability reconciliation", height=390,
                      yaxis_title=CURRENCY_SYMBOL)
    st.plotly_chart(fig, width="stretch")
