"""Modern Streamlit router and shared shell for FinPilot."""
import streamlit as st

from database import initialize_database
from modules.config import CURRENCY_SYMBOL
from pages.overview import overview
from pages.costing_3d import costing_3d
from pages.budgeting import budgeting
from pages.io_reports import io_reports


st.set_page_config(
    page_title="FinPilot",
    page_icon="₹",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource(show_spinner=False)
def setup_database():
    initialize_database()
    return True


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

period_filter = st.sidebar.text_input(
    "Global period",
    key="period_filter",
)
st.session_state["currency_symbol"] = CURRENCY_SYMBOL

# Pages are registered here; no pages/ auto-discovery is used.
overview_page = st.Page(overview, title="Overview", default=True)
costing_page = st.Page(costing_3d, title="Costing & 3D Simulator")
budgeting_page = st.Page(budgeting, title="Budget & Variance")
io_page = st.Page(io_reports, title="Data & Reports")

navigation = st.navigation(
    [overview_page, costing_page, budgeting_page, io_page],
    position="sidebar",
)
navigation.run()
