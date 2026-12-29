"""Deterministic financial intelligence page."""
import streamlit as st

from database import get_budgets, get_financial_alerts, save_financial_alerts
from modules.intelligence import detect_variance_alerts


def intelligence_page():
    st.title("Financial Intelligence")
    business_id = int(st.session_state.get("business_id", 1))
    threshold = st.slider("Budget variance alert threshold (%)", 5.0, 50.0, 15.0, 1.0)

    budgets = get_budgets(business_id=business_id)
    alerts = detect_variance_alerts(budgets, threshold)
    if st.button("Refresh deterministic alerts", width="content"):
        save_financial_alerts(alerts, business_id)
        st.success("Alerts refreshed.")

    saved = get_financial_alerts(business_id)
    if not saved and not alerts:
        st.info("No budget anomalies meet the current threshold.")
        return

    for alert in saved or alerts:
        severity = str(alert["severity"]).upper()
        st.markdown(
            f"**{severity} — {alert['category']} ({alert['period']})**  \n"
            f"{alert['issue']}  \n"
            f"Baseline: {alert['baseline']:,.2f} | Actual: {alert['actual']:,.2f} | "
            f"Deviation: {alert['deviation']:,.2f}%  \n"
            f"Suggested investigation: {alert['suggested_action']}"
        )
