"""Cash flow management page."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from database import add_cash_transaction, get_cash_transactions
from modules.cashflow import cash_flow_summary
from modules.config import CURRENCY_SYMBOL


def cash_flow_page():
    st.title("Cash Flow Management")
    business_id = int(st.session_state.get("business_id", 1))

    with st.expander("Record cash movement", expanded=False):
        with st.form("cash_movement"):
            c1, c2, c3 = st.columns(3)
            period = c1.text_input("Period", "2026-12")
            category = c2.text_input("Category", "Customer receipts")
            amount = c3.number_input("Amount", min_value=0.0, value=0.0)
            c1, c2, c3 = st.columns(3)
            cash_flow_type = c1.selectbox("Statement section",
                                          ["operating", "investing", "financing"])
            direction = c2.selectbox("Direction", ["inflow", "outflow"])
            counterparty = c3.text_input("Counterparty")
            c1, c2 = st.columns(2)
            due_date = c1.date_input("Due date")
            status = c2.selectbox("Status", ["recorded", "expected", "overdue"])
            notes = st.text_input("Notes")
            submitted = st.form_submit_button("Record cash movement")
        if submitted:
            try:
                add_cash_transaction(
                    business_id, period, category, cash_flow_type, direction,
                    amount, counterparty, due_date.isoformat(), status, notes,
                )
                st.success("Cash movement recorded.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))

    transactions = get_cash_transactions(business_id)
    if not transactions:
        st.info("No cash movements recorded.")
        return

    summary = cash_flow_summary(transactions)
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Operating", f"{CURRENCY_SYMBOL}{summary['operating']:,.2f}")
    k2.metric("Investing", f"{CURRENCY_SYMBOL}{summary['investing']:,.2f}")
    k3.metric("Financing", f"{CURRENCY_SYMBOL}{summary['financing']:,.2f}")
    k4.metric("Net Cash Flow", f"{CURRENCY_SYMBOL}{summary['Net_Cash_Flow']:,.2f}")

    frame = pd.DataFrame(transactions)
    monthly = frame.groupby(["period", "cash_flow_type"], as_index=False)["amount"].sum()
    fig = go.Figure()
    for direction in ("operating", "investing", "financing"):
        subset = monthly[monthly["cash_flow_type"] == direction]
        fig.add_bar(x=subset["period"], y=subset["amount"], name=direction.title())
    fig.update_layout(title="Cash movements by period", height=390,
                      yaxis_title=CURRENCY_SYMBOL)
    st.plotly_chart(fig, width="stretch")
    st.dataframe(frame, width="stretch", hide_index=True)
