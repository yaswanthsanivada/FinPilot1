"""Controlled SQLite-to-SQLAlchemy database migration utility."""
import sqlite3
from pathlib import Path

from sqlalchemy import text

from modules.models import Base


MIGRATION_TABLES = [
    "businesses",
    "users",
    "memberships",
    "budgets",
    "scenarios",
    "revenue_records",
    "expense_records",
    "products",
    "inventory_transactions",
    "cash_transactions",
    "financial_alerts",
    "audit_logs",
]


def _normalize_migration_row(table_name, row):
    normalized = dict(row)
    if table_name == "budgets":
        if not normalized.get("period"):
            normalized["period"] = normalized.get("month_year", "")
        if "budgeted" not in normalized or normalized["budgeted"] is None:
            normalized["budgeted"] = normalized.get("planned_amount", 0)
        elif "planned_amount" in normalized and normalized["budgeted"] == 0:
            normalized["budgeted"] = normalized["planned_amount"]
        if "actual" not in normalized or normalized["actual"] is None:
            normalized["actual"] = normalized.get("actual_amount", 0)
        elif "actual_amount" in normalized and normalized["actual"] == 0:
            normalized["actual"] = normalized["actual_amount"]
        normalized.setdefault("category_type", "expense")
        normalized.setdefault("business_id", 1)
        normalized.setdefault("notes", "")
    elif table_name == "scenarios":
        normalized.setdefault("business_id", 1)
    elif table_name == "products":
        normalized.setdefault("unit_cost", 0)
        normalized.setdefault("selling_price",
                              normalized.get("target_selling_price", 0))
        normalized.setdefault("reorder_level", 0)
        normalized.setdefault("business_id", 1)
    for legacy_column in (
        "month_year",
        "planned_amount",
        "actual_amount",
        "target_selling_price",
    ):
        normalized.pop(legacy_column, None)
    return normalized


def _validate_amounts(rows, table_name):
    amount_columns = {
        "revenue_records": ("amount",),
        "expense_records": ("amount",),
        "budgets": ("budgeted", "actual"),
        "cash_transactions": ("amount",),
        "inventory_transactions": ("quantity", "unit_cost"),
    }.get(table_name, ())
    for row in rows:
        for column in amount_columns:
            if column in row and row[column] is not None:
                value = float(row[column])
                if value < 0:
                    raise ValueError(
                        f"Negative financial amount found in {table_name}.{column}"
                    )


def migrate_sqlite_to_destination(source_path, destination_engine, dry_run=True):
    source_path = Path(source_path)
    if not source_path.exists():
        raise FileNotFoundError(f"SQLite source not found: {source_path}")

    Base.metadata.create_all(destination_engine)
    report = {
        "source": str(source_path),
        "dry_run": dry_run,
        "tables": {},
        "warnings": [],
    }

    source = sqlite3.connect(source_path)
    source.row_factory = sqlite3.Row
    try:
        for table_name in MIGRATION_TABLES:
            exists = source.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
                (table_name,),
            ).fetchone()
            if not exists:
                report["tables"][table_name] = {
                    "source_rows": 0,
                    "destination_rows": 0,
                    "migrated_rows": 0,
                    "status": "source_table_missing",
                }
                continue

            rows = [
                _normalize_migration_row(table_name, dict(row))
                for row in source.execute(
                    f'Select * FROM "{table_name}"'
                ).fetchall()
            ]
            _validate_amounts(rows, table_name)

            migrated = 0
            if not dry_run and rows:
                with destination_engine.begin() as destination:
                    for row in rows:
                        columns = list(row)
                        if not columns:
                            continue
                        if "id" in row:
                            existing = destination.execute(
                                text(
                                    f'Select 1 FROM "{table_name}" '
                                    'WHERE "id" = :row_id'
                                ),
                                {"row_id": row["id"]},
                            ).first()
                            if existing:
                                continue
                        column_sql = ", ".join(
                            f'"{column}"' for column in columns
                        )
                        parameter_sql = ", ".join(
                            f":{column}" for column in columns
                        )
                        statement = (
                            f'INSERT INTO "{table_name}" ({column_sql}) '
                            f"VALUES ({parameter_sql})"
                        )
                        destination.execute(text(statement), row)
                        migrated += 1

            with destination_engine.connect() as destination:
                final_count = destination.execute(
                    text(f'Select COUNT(*) FROM "{table_name}"')
                ).scalar_one()

            report["tables"][table_name] = {
                "source_rows": len(rows),
                "destination_rows": final_count,
                "migrated_rows": migrated,
                "status": "would_migrate" if dry_run else "validated",
            }
            if not dry_run and final_count < len(rows):
                report["warnings"].append(
                    f"{table_name}: destination row count is below source row count"
                )

        if destination_engine.dialect.name == "sqlite":
            with destination_engine.connect() as destination:
                violations = destination.exec_driver_sql(
                    "PRAGMA foreign_key_check"
                ).fetchall()
            report["foreign_key_violations"] = [list(row) for row in violations]
    finally:
        source.close()
    return report
