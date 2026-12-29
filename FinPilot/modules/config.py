"""Central customization point for FinPilot."""
import os
from pathlib import Path

CURRENCY_SYMBOL = "₹"
DEFAULT_WORKSHOP = {
    "dm": 120.0, "dl": 80.0, "mo": 50000.0, "quantity": 1000.0,
    "selling_price": 350.0, "variable_cost": 200.0, "fixed_cost": 60000.0,
}
ALLOWED_UPLOAD_TYPES = ["csv", "xlsx"]
MAX_UPLOAD_MB = 10
_configured_db_path = os.getenv("FINPILOT_DB_PATH")
DB_PATH = (
    Path(_configured_db_path).expanduser().resolve()
    if _configured_db_path
    else Path(__file__).resolve().parent.parent / "data" / "finpilot.db"
)
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    os.getenv("FINPILOT_DATABASE_URL", ""),
).strip()


def configure_database_url(streamlit_secrets=None):
    global DATABASE_URL
    if DATABASE_URL:
        return DATABASE_URL
    if streamlit_secrets:
        database_url = streamlit_secrets.get("DATABASE_URL")
        if database_url:
            DATABASE_URL = str(database_url).strip()
            os.environ["DATABASE_URL"] = DATABASE_URL
    return DATABASE_URL
SCHEMA_COLUMN_MAPS = {
    "budgets": {
        "category": ["category", "cost category"],
        "period": ["period", "month", "month_year"],
        "budgeted": ["budgeted", "budget", "planned_amount", "budgeted_amount"],
        "actual": ["actual", "actual_amount"],
        "notes": ["notes", "description"],
        "category_type": ["category_type", "type", "budget_type"],
    }
}
