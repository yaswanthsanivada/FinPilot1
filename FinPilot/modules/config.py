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
