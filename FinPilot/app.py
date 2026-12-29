"""Modern Streamlit router and shared shell for FinPilot."""
import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

import streamlit as st

import sqlite3
from modules.config import CURRENCY_SYMBOL, configure_database_url

try:
    configure_database_url(st.secrets)
except Exception:
    configure_database_url()

from database import DatabaseInitializationError, get_businesses, initialize_database
from pages.overview import overview
from pages.costing_3d import costing_3d
from pages.budgeting import budgeting
from pages.io_reports import io_reports
from pages.profitability import profitability_page
from pages.inventory import inventory_page
from pages.cash_flow import cash_flow_page
from pages.intelligence import intelligence_page
from pages.settings import settings_page


st.set_page_config(
    page_title="FinPilot",
    page_icon="₹",
    layout="wide",
    initial_sidebar_state="expanded",
)


def setup_database():
    try:
        initialize_database(force=True)
        return True
    except (DatabaseInitializationError, sqlite3.Error):
        st.error("Database initialization failed. Please retry or contact the administrator.")
        st.stop()


setup_database()

st.markdown(
    """
<style>
:root {
  --finpilot-accent: #2563eb;
  --finpilot-border: rgba(148,163,184,.28);
  --finpilot-shadow: 0 10px 30px rgba(15,23,42,.08);
}
.block-container {padding-top: 1.15rem; padding-bottom: 2rem;}
[data-testid="stMetric"], .bento-card {
  border: 1px solid var(--finpilot-border);
  border-radius: 16px;
  padding: 14px 16px;
  background: var(--background-color);
  box-shadow: var(--finpilot-shadow);
}
[data-testid="stSidebar"] {border-right: 1px solid var(--finpilot-border);}
.section-caption {color: #64748b; font-size: .9rem;}
.how-strip {display:flex; gap:.75rem; flex-wrap:wrap;}
.how-step {border:1px solid var(--finpilot-border); border-radius:14px; padding:.75rem 1rem; box-shadow: var(--finpilot-shadow); flex:1; min-width:160px;}
</style>
""",
    unsafe_allow_html=True,
)

st.sidebar.markdown("## FinPilot")
st.sidebar.caption("CMA decision workspace")
st.session_state.setdefault("period_filter", "All periods")
st.session_state.setdefault("currency_symbol", CURRENCY_SYMBOL)
st.session_state.setdefault("business_id", 1)

businesses = get_businesses()
business_options = {row["name"]: int(row["id"]) for row in businesses}
selected_business = st.sidebar.selectbox(
    "Business",
    list(business_options),
    index=0,
)
st.session_state["business_id"] = business_options[selected_business]

period_filter = st.sidebar.text_input(
    "Global period",
    key="period_filter",
)
st.session_state["currency_symbol"] = CURRENCY_SYMBOL

# Pages are registered here; no pages/ auto-discovery is used.
overview_page = st.Page(overview, title="Overview", default=True)
costing_page = st.Page(costing_3d, title="Cost Management")
budgeting_page = st.Page(budgeting, title="Budget & Variance")
profitability_page = st.Page(profitability_page, title="Profitability")
inventory_page = st.Page(inventory_page, title="Inventory")
cash_page = st.Page(cash_flow_page, title="Cash Flow")
intelligence_page = st.Page(intelligence_page, title="Financial Intelligence")
io_page = st.Page(io_reports, title="Data & Reports")
settings_page = st.Page(settings_page, title="Settings & Administration")

navigation = st.navigation(
    [
        overview_page,
        costing_page,
        budgeting_page,
        profitability_page,
        inventory_page,
        cash_page,
        intelligence_page,
        io_page,
        settings_page,
    ],
    position="sidebar",
)
navigation.run()
