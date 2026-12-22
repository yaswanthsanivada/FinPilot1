"""Central customization point for FinPilot."""

CURRENCY_SYMBOL = "₹"
DEFAULT_WORKSHOP = {
    "dm": 120.0, "dl": 80.0, "mo": 50000.0, "quantity": 1000.0,
    "selling_price": 350.0, "variable_cost": 200.0, "fixed_cost": 60000.0,
}
ALLOWED_UPLOAD_TYPES = ["csv", "xlsx"]
SCHEMA_COLUMN_MAPS = {
    "budgets": {
        "category": ["category", "cost category"],
        "period": ["period", "month", "month_year"],
        "budgeted": ["budgeted", "budget", "planned_amount", "budgeted_amount"],
        "actual": ["actual", "actual_amount"],
        "notes": ["notes", "description"],
    }
}
