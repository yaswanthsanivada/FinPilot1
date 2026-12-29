"""SQLite connection factory, schema setup, migrations, and CRUD helpers."""
import sqlite3
import logging
from datetime import datetime, timezone
from contextlib import contextmanager
from pathlib import Path
from typing import Generator, Optional
from modules.config import DB_PATH, DATABASE_URL
from modules.auth import hash_password, verify_password
from modules.db_factory import get_engine
from modules.models import Base
from modules.postgres_backend import fetch_all, fetch_one, execute
from sqlalchemy import text

logger = logging.getLogger(__name__)


class DatabaseInitializationError(RuntimeError):
    def __init__(self, message: str, details=None):
        super().__init__(message)
        self.details = details


REQUIRED_TABLES = {
    "schema_migrations",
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
}

REQUIRED_COLUMNS = {
    "businesses": {"id", "name", "base_currency", "created_at"},
    "users": {"id", "email", "display_name", "password_hash", "password_salt",
              "is_active", "created_at"},
    "memberships": {"id", "business_id", "user_id", "role"},
    "budgets": {"id", "category", "period", "budgeted", "actual", "notes"},
    "scenarios": {"id", "name", "dm", "dl", "mo", "quantity",
                  "selling_price", "variable_cost", "fixed_cost", "created_at"},
    "revenue_records": {"id", "business_id", "period", "category", "amount",
                        "quantity", "notes", "created_at"},
    "expense_records": {"id", "business_id", "period", "category", "amount",
                        "notes", "created_at"},
    "products": {"id", "business_id", "name", "sku", "unit_cost",
                 "selling_price", "reorder_level"},
    "inventory_transactions": {"id", "business_id", "product_id",
                               "movement_type", "quantity", "unit_cost",
                               "reference", "period", "created_at"},
    "cash_transactions": {"id", "business_id", "period", "category",
                          "cash_flow_type", "direction", "amount",
                          "counterparty", "due_date", "status", "notes",
                          "created_at"},
    "financial_alerts": {"id", "business_id", "period", "category", "issue",
                         "severity", "baseline", "actual", "deviation",
                         "suggested_action", "resolved", "created_at"},
    "audit_logs": {"id", "business_id", "user_id", "action", "entity_type",
                   "entity_id", "details", "created_at"},
}

MIGRATION_COLUMN_DEFINITIONS = {
    "businesses": {
        "id": "INTEGER PRIMARY KEY",
        "name": "TEXT NOT NULL DEFAULT ''",
        "base_currency": "TEXT NOT NULL DEFAULT 'INR'",
        "created_at": "TEXT NOT NULL DEFAULT ''",
    },
    "users": {
        "id": "INTEGER PRIMARY KEY",
        "email": "TEXT",
        "display_name": "TEXT NOT NULL DEFAULT ''",
        "password_hash": "TEXT NOT NULL DEFAULT ''",
        "password_salt": "TEXT NOT NULL DEFAULT ''",
        "is_active": "INTEGER NOT NULL DEFAULT 1",
        "created_at": "TEXT NOT NULL DEFAULT ''",
    },
    "memberships": {
        "id": "INTEGER PRIMARY KEY",
        "business_id": "INTEGER NOT NULL",
        "user_id": "INTEGER NOT NULL",
        "role": "TEXT NOT NULL DEFAULT 'Analyst'",
    },
    "budgets": {
        "id": "INTEGER PRIMARY KEY",
        "category": "TEXT NOT NULL DEFAULT ''",
        "category_type": "TEXT NOT NULL DEFAULT 'expense'",
        "period": "TEXT NOT NULL DEFAULT ''",
        "budgeted": "REAL NOT NULL DEFAULT 0",
        "actual": "REAL NOT NULL DEFAULT 0",
        "notes": "TEXT NOT NULL DEFAULT ''",
        "business_id": "INTEGER NOT NULL DEFAULT 1",
    },
    "scenarios": {
        "id": "INTEGER PRIMARY KEY",
        "name": "TEXT NOT NULL DEFAULT ''",
        "dm": "REAL NOT NULL DEFAULT 0",
        "dl": "REAL NOT NULL DEFAULT 0",
        "mo": "REAL NOT NULL DEFAULT 0",
        "quantity": "REAL NOT NULL DEFAULT 0",
        "selling_price": "REAL NOT NULL DEFAULT 0",
        "variable_cost": "REAL NOT NULL DEFAULT 0",
        "fixed_cost": "REAL NOT NULL DEFAULT 0",
        "created_at": "TEXT NOT NULL DEFAULT ''",
        "business_id": "INTEGER NOT NULL DEFAULT 1",
    },
    "revenue_records": {
        "id": "INTEGER PRIMARY KEY",
        "business_id": "INTEGER NOT NULL DEFAULT 1",
        "period": "TEXT NOT NULL DEFAULT ''",
        "category": "TEXT NOT NULL DEFAULT ''",
        "amount": "REAL NOT NULL DEFAULT 0",
        "quantity": "REAL NOT NULL DEFAULT 0",
        "notes": "TEXT NOT NULL DEFAULT ''",
        "created_at": "TEXT NOT NULL DEFAULT ''",
    },
    "expense_records": {
        "id": "INTEGER PRIMARY KEY",
        "business_id": "INTEGER NOT NULL DEFAULT 1",
        "period": "TEXT NOT NULL DEFAULT ''",
        "category": "TEXT NOT NULL DEFAULT ''",
        "amount": "REAL NOT NULL DEFAULT 0",
        "notes": "TEXT NOT NULL DEFAULT ''",
        "created_at": "TEXT NOT NULL DEFAULT ''",
    },
    "products": {
        "id": "INTEGER PRIMARY KEY",
        "business_id": "INTEGER NOT NULL DEFAULT 1",
        "name": "TEXT NOT NULL DEFAULT ''",
        "sku": "TEXT",
        "unit_cost": "REAL NOT NULL DEFAULT 0",
        "selling_price": "REAL NOT NULL DEFAULT 0",
        "reorder_level": "REAL NOT NULL DEFAULT 0",
    },
    "inventory_transactions": {
        "id": "INTEGER PRIMARY KEY",
        "business_id": "INTEGER NOT NULL DEFAULT 1",
        "product_id": "INTEGER",
        "movement_type": "TEXT NOT NULL DEFAULT 'adjustment'",
        "quantity": "REAL NOT NULL DEFAULT 0",
        "unit_cost": "REAL NOT NULL DEFAULT 0",
        "reference": "TEXT NOT NULL DEFAULT ''",
        "period": "TEXT NOT NULL DEFAULT ''",
        "created_at": "TEXT NOT NULL DEFAULT ''",
    },
    "cash_transactions": {
        "id": "INTEGER PRIMARY KEY",
        "business_id": "INTEGER NOT NULL DEFAULT 1",
        "period": "TEXT NOT NULL DEFAULT ''",
        "category": "TEXT NOT NULL DEFAULT ''",
        "cash_flow_type": "TEXT NOT NULL DEFAULT 'operating'",
        "direction": "TEXT NOT NULL DEFAULT 'outflow'",
        "amount": "REAL NOT NULL DEFAULT 0",
        "counterparty": "TEXT NOT NULL DEFAULT ''",
        "due_date": "TEXT",
        "status": "TEXT NOT NULL DEFAULT 'recorded'",
        "notes": "TEXT NOT NULL DEFAULT ''",
        "created_at": "TEXT NOT NULL DEFAULT ''",
    },
    "financial_alerts": {
        "id": "INTEGER PRIMARY KEY",
        "business_id": "INTEGER NOT NULL DEFAULT 1",
        "period": "TEXT NOT NULL DEFAULT ''",
        "category": "TEXT NOT NULL DEFAULT ''",
        "issue": "TEXT NOT NULL DEFAULT ''",
        "severity": "TEXT NOT NULL DEFAULT 'low'",
        "baseline": "REAL",
        "actual": "REAL",
        "deviation": "REAL",
        "suggested_action": "TEXT NOT NULL DEFAULT ''",
        "resolved": "INTEGER NOT NULL DEFAULT 0",
        "created_at": "TEXT NOT NULL DEFAULT ''",
    },
    "audit_logs": {
        "id": "INTEGER PRIMARY KEY",
        "business_id": "INTEGER NOT NULL DEFAULT 1",
        "user_id": "INTEGER",
        "action": "TEXT NOT NULL DEFAULT ''",
        "entity_type": "TEXT NOT NULL DEFAULT ''",
        "entity_id": "INTEGER",
        "details": "TEXT NOT NULL DEFAULT ''",
        "created_at": "TEXT NOT NULL DEFAULT ''",
    },
}


def get_connection() -> sqlite3.Connection:
    return sqlite3.connect(
        DB_PATH,
        check_same_thread=False,
        timeout=30,
    )


@contextmanager
def database_connection() -> Generator[sqlite3.Connection, None, None]:
    try:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        conn = get_connection()
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA busy_timeout = 30000")
        yield conn
        conn.commit()
    except sqlite3.Error:
        logger.exception("Unable to open SQLite database.")
        raise
    finally:
        if "conn" in locals():
            conn.close()


def inspect_database_schema(conn: sqlite3.Connection) -> dict:
    table_names = {
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
    }
    report = {
        "tables": sorted(table_names),
        "missing_tables": sorted(REQUIRED_TABLES - table_names),
        "missing_columns": {},
        "column_details": {},
    }
    for table in sorted(REQUIRED_COLUMNS):
        if table not in table_names:
            continue
        pragma_rows = []
        for row in conn.execute(f"PRAGMA table_info({table})").fetchall():
            pragma_rows.append({
                "name": row[1],
                "type": row[2],
                "not_null": bool(row[3]),
                "default": row[4],
                "primary_key": bool(row[5]),
            })
        actual_names = {row["name"] for row in pragma_rows}
        missing = sorted(set(REQUIRED_COLUMNS[table]) - actual_names)
        if missing:
            report["missing_columns"][table] = missing
        report["column_details"][table] = [
            {
                "name": row["name"],
                "type": row["type"],
                "not_null": row["not_null"],
                "default": row["default"],
                "primary_key": row["primary_key"],
            }
            for row in pragma_rows
        ]
    return report


def create_database_backup() -> Optional[Path]:
    if not DB_PATH.exists():
        return None
    backup_dir = DB_PATH.parent / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup_path = backup_dir / f"finpilot-{timestamp}.db"
    source = sqlite3.connect(DB_PATH, timeout=30)
    destination = sqlite3.connect(backup_path, timeout=30)
    try:
        source.backup(destination)
        destination.execute("PRAGMA integrity_check").fetchone()
    finally:
        destination.close()
        source.close()
    logger.info("Created verified SQLite backup before migration.")
    return backup_path


def apply_safe_column_migrations(conn: sqlite3.Connection) -> list:
    migrations_applied = []
    table_names = {
        row["name"]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
    }
    for table in sorted(MIGRATION_COLUMN_DEFINITIONS):
        if table not in table_names:
            continue
        existing = {
            row["name"]
            for row in conn.execute(f"PRAGMA table_info({table})").fetchall()
        }
        for column, definition in MIGRATION_COLUMN_DEFINITIONS[table].items():
            if column in existing:
                continue
            if column == "id":
                raise DatabaseInitializationError(
                    "Cannot safely add a primary key to an existing table.",
                    {table: ["id"]},
                )
            conn.execute(
                f"ALTER TABLE {table} ADD COLUMN {column} {definition}"
            )
            migrations_applied.append(f"{table}.{column}")

    if "budgets" in table_names:
        budget_columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(budgets)").fetchall()
        }
        if "period" in budget_columns:
            if "month_year" in budget_columns:
                conn.execute(
                    "UPDATE budgets SET period = "
                    "COALESCE(NULLIF(period, ''), month_year)"
                )
        if "budgeted" in budget_columns:
            if "planned_amount" in budget_columns:
                conn.execute(
                    "UPDATE budgets SET budgeted = "
                    "COALESCE(budgeted, planned_amount)"
                )
        if "actual" in budget_columns:
            if "actual_amount" in budget_columns:
                conn.execute(
                    "UPDATE budgets SET actual = "
                    "COALESCE(actual, actual_amount)"
                )

    if "products" in table_names:
        product_columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(products)").fetchall()
        }
        if "selling_price" in product_columns and "target_selling_price" in product_columns:
            conn.execute(
                "UPDATE products SET selling_price = "
                "COALESCE(selling_price, target_selling_price)"
            )
    return migrations_applied


def verify_database_schema(conn: sqlite3.Connection) -> None:
    table_names = {
        row["name"]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
    }
    missing_tables = REQUIRED_TABLES - table_names
    if missing_tables:
        logger.error("Missing required tables: %s", sorted(missing_tables))
        raise DatabaseInitializationError(
            "Database schema is missing required tables.",
            missing_tables,
        )

    missing_by_table = {}
    for table, required_columns in REQUIRED_COLUMNS.items():
        actual_columns = {
            row["name"]
            for row in conn.execute(f"PRAGMA table_info({table})").fetchall()
        }
        missing_columns = required_columns - actual_columns
        if missing_columns:
            missing_by_table[table] = sorted(missing_columns)
    if missing_by_table:
        logger.error("Missing required columns: %s", missing_by_table)
        raise DatabaseInitializationError(
            "Database schema is missing required columns.",
            missing_by_table,
        )

    foreign_key_targets = {
        "memberships": {("business_id", "businesses"), ("user_id", "users")},
        "revenue_records": {("business_id", "businesses")},
        "expense_records": {("business_id", "businesses")},
        "products": {("business_id", "businesses")},
        "inventory_transactions": {
            ("business_id", "businesses"),
            ("product_id", "products"),
        },
        "cash_transactions": {("business_id", "businesses")},
        "financial_alerts": {("business_id", "businesses")},
        "audit_logs": {("business_id", "businesses"), ("user_id", "users")},
    }
    for table, expected in foreign_key_targets.items():
        actual = {
            (row["from"], row["table"])
            for row in conn.execute(f"PRAGMA foreign_key_list({table})").fetchall()
        }
        if not expected.issubset(actual):
            missing_foreign_keys = {
                table: sorted(
                    f"{column}->{target}"
                    for column, target in sorted(expected - actual)
                )
            }
            logger.error(
                "Missing required foreign keys: %s",
                missing_foreign_keys,
            )
            raise DatabaseInitializationError(
                "Database schema is missing required foreign keys.",
                missing_foreign_keys,
            )


def init_db(force: bool = False) -> None:
    del force
    if DATABASE_URL:
        try:
            engine = get_engine(DATABASE_URL)
            Base.metadata.create_all(engine)
            with engine.begin() as connection:
                connection.execute(
                    text(
                        "INSERT INTO businesses(id, name, base_currency) "
                        "VALUES (1, 'My Business', 'INR') "
                        "ON CONFLICT (id) DO NOTHING"
                    )
                )
                connection.execute(
                    text(
                        "INSERT INTO schema_migrations(version) "
                        "VALUES (1) ON CONFLICT DO NOTHING"
                    )
                )
            return
        except Exception as exc:
            logger.exception("PostgreSQL initialization failed.")
            raise DatabaseInitializationError(
                "PostgreSQL initialization failed.",
                {"backend": "postgresql"},
            ) from exc
    schema_sql = """
    CREATE TABLE IF NOT EXISTS schema_migrations (
        version INTEGER PRIMARY KEY,
        applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS businesses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        base_currency TEXT NOT NULL DEFAULT 'INR',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT NOT NULL UNIQUE,
        display_name TEXT NOT NULL,
        password_hash TEXT NOT NULL,
        password_salt TEXT NOT NULL,
        is_active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS memberships (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        business_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        role TEXT NOT NULL,
        UNIQUE(business_id, user_id),
        FOREIGN KEY(business_id) REFERENCES businesses(id),
        FOREIGN KEY(user_id) REFERENCES users(id)
    );
    CREATE TABLE IF NOT EXISTS budgets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT NOT NULL,
        category_type TEXT NOT NULL DEFAULT 'expense',
        period TEXT NOT NULL,
        budgeted REAL NOT NULL,
        actual REAL NOT NULL DEFAULT 0,
        notes TEXT DEFAULT '',
        business_id INTEGER NOT NULL DEFAULT 1
    );
    CREATE TABLE IF NOT EXISTS scenarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        dm REAL NOT NULL,
        dl REAL NOT NULL,
        mo REAL NOT NULL,
        quantity REAL NOT NULL,
        selling_price REAL NOT NULL,
        variable_cost REAL NOT NULL,
        fixed_cost REAL NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        business_id INTEGER NOT NULL DEFAULT 1
    );
    CREATE TABLE IF NOT EXISTS revenue_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        business_id INTEGER NOT NULL DEFAULT 1,
        period TEXT NOT NULL,
        category TEXT NOT NULL,
        amount REAL NOT NULL,
        quantity REAL NOT NULL DEFAULT 0,
        notes TEXT DEFAULT '',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(business_id) REFERENCES businesses(id)
    );
    CREATE TABLE IF NOT EXISTS expense_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        business_id INTEGER NOT NULL DEFAULT 1,
        period TEXT NOT NULL,
        category TEXT NOT NULL,
        amount REAL NOT NULL,
        notes TEXT DEFAULT '',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(business_id) REFERENCES businesses(id)
    );
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        business_id INTEGER NOT NULL DEFAULT 1,
        name TEXT NOT NULL,
        sku TEXT,
        unit_cost REAL NOT NULL DEFAULT 0,
        selling_price REAL NOT NULL DEFAULT 0,
        reorder_level REAL NOT NULL DEFAULT 0,
        FOREIGN KEY(business_id) REFERENCES businesses(id)
    );
    CREATE TABLE IF NOT EXISTS inventory_transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        business_id INTEGER NOT NULL DEFAULT 1,
        product_id INTEGER NOT NULL,
        movement_type TEXT NOT NULL,
        quantity REAL NOT NULL,
        unit_cost REAL NOT NULL DEFAULT 0,
        reference TEXT DEFAULT '',
        period TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(business_id) REFERENCES businesses(id),
        FOREIGN KEY(product_id) REFERENCES products(id)
    );
    CREATE TABLE IF NOT EXISTS cash_transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        business_id INTEGER NOT NULL DEFAULT 1,
        period TEXT NOT NULL,
        category TEXT NOT NULL,
        cash_flow_type TEXT NOT NULL,
        direction TEXT NOT NULL,
        amount REAL NOT NULL,
        counterparty TEXT DEFAULT '',
        due_date TEXT,
        status TEXT NOT NULL DEFAULT 'recorded',
        notes TEXT DEFAULT '',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(business_id) REFERENCES businesses(id)
    );
    CREATE TABLE IF NOT EXISTS financial_alerts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        business_id INTEGER NOT NULL DEFAULT 1,
        period TEXT NOT NULL,
        category TEXT NOT NULL,
        issue TEXT NOT NULL,
        severity TEXT NOT NULL,
        baseline REAL,
        actual REAL,
        deviation REAL,
        suggested_action TEXT NOT NULL,
        resolved INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(business_id) REFERENCES businesses(id)
    );
    CREATE TABLE IF NOT EXISTS audit_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        business_id INTEGER NOT NULL DEFAULT 1,
        user_id INTEGER,
        action TEXT NOT NULL,
        entity_type TEXT NOT NULL,
        entity_id INTEGER,
        details TEXT DEFAULT '',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(business_id) REFERENCES businesses(id),
        FOREIGN KEY(user_id) REFERENCES users(id)
    );
    """
    try:
        pre_migration_report = None
        if DB_PATH.exists():
            with database_connection() as conn:
                pre_migration_report = inspect_database_schema(conn)
            if (pre_migration_report["missing_tables"]
                    or pre_migration_report["missing_columns"]):
                create_database_backup()

        with database_connection() as conn:
            conn.executescript(schema_sql)

        with database_connection() as conn:
            conn.execute("BEGIN")
            migrations = apply_safe_column_migrations(conn)
            conn.execute(
                "INSERT OR IGNORE INTO businesses(id, name) VALUES (1, 'My Business')"
            )
            conn.execute(
                "INSERT OR IGNORE INTO schema_migrations(version) VALUES (1)"
            )
            conn.execute(
                "INSERT OR IGNORE INTO schema_migrations(version) VALUES (2)"
            )
            if migrations:
                conn.execute(
                    "INSERT OR IGNORE INTO schema_migrations(version) VALUES (3)"
                )
                logger.info(
                    "Applied idempotent SQLite migrations: %s",
                    migrations,
                )
            verify_database_schema(conn)
    except sqlite3.Error as exc:
        logger.exception("Database initialization or migration failed for %s", DB_PATH)
        raise DatabaseInitializationError("Database initialization failed.") from exc
    except DatabaseInitializationError:
        logger.exception("Database schema verification failed for %s", DB_PATH)
        raise


def initialize_database(force: bool = False) -> None:
    init_db(force)


def add_budget(category: str, period: str, budgeted: float, actual: float = 0.0,
               notes: str = "", category_type: str = "expense",
               business_id: int = 1) -> int:
    category_type = category_type.lower().strip()
    if category_type not in {"expense", "revenue"}:
        raise ValueError("category_type must be 'expense' or 'revenue'.")
    if DATABASE_URL:
        execute(
            DATABASE_URL,
            """INSERT INTO budgets
               (business_id, category, category_type, period, budgeted, actual, notes)
               VALUES (:business_id, :category, :category_type, :period, :budgeted, :actual, :notes)
               RETURNING id""",
            {
                "business_id": int(business_id),
                "category": category.strip(),
                "category_type": category_type,
                "period": period.strip(),
                "budgeted": float(budgeted),
                "actual": float(actual),
                "notes": notes.strip(),
            },
        )
        row = fetch_one(
            DATABASE_URL,
            "SELECT id FROM budgets WHERE business_id = :business_id "
            "ORDER BY id DESC LIMIT 1",
            {"business_id": int(business_id)},
        )
        return int(row["id"])
    with database_connection() as conn:
        cur = conn.execute(
            """INSERT INTO budgets(category, category_type, period, budgeted, actual, notes, business_id)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (category.strip(), category_type, period.strip(), float(budgeted),
             float(actual), notes.strip(), int(business_id)),
        )
        return int(cur.lastrowid)


def get_budgets(period: Optional[str] = None, category: Optional[str] = None,
                business_id: int = 1):
    if DATABASE_URL:
        clauses = ["business_id = :business_id"]
        params = {"business_id": int(business_id)}
        if period:
            clauses.append("period = :period")
            params["period"] = period
        if category:
            clauses.append("category = :category")
            params["category"] = category
        statement = "SELECT * FROM budgets WHERE " + " AND ".join(clauses)
        statement += " ORDER BY period DESC, category, id DESC"
        return fetch_all(DATABASE_URL, statement, params)
    clauses = ["business_id = ?"]
    params = [int(business_id)]
    if period:
        clauses.append("period = ?")
        params.append(period)
    if category:
        clauses.append("category = ?")
        params.append(category)
    sql = "SELECT * FROM budgets"
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY period DESC, category, id DESC"
    with database_connection() as conn:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


def delete_budget(row_id: int, business_id: int = 1) -> None:
    if DATABASE_URL:
        execute(
            DATABASE_URL,
            "DELETE FROM budgets WHERE id = :row_id AND business_id = :business_id",
            {"row_id": int(row_id), "business_id": int(business_id)},
        )
        return
    with database_connection() as conn:
        conn.execute("DELETE FROM budgets WHERE id = ? AND business_id = ?",
                     (int(row_id), int(business_id)))


def update_budget(row_id: int, category: str, period: str, budgeted: float,
                  actual: float, notes: str, category_type: str = "expense",
                  business_id: int = 1) -> None:
    category_type = category_type.lower().strip()
    if category_type not in {"expense", "revenue"}:
        raise ValueError("category_type must be 'expense' or 'revenue'.")
    if DATABASE_URL:
        execute(
            DATABASE_URL,
            """UPDATE budgets
               SET category = :category, category_type = :category_type,
                   period = :period, budgeted = :budgeted, actual = :actual,
                   notes = :notes
               WHERE id = :row_id AND business_id = :business_id""",
            {
                "row_id": int(row_id),
                "business_id": int(business_id),
                "category": category.strip(),
                "category_type": category_type,
                "period": period.strip(),
                "budgeted": float(budgeted),
                "actual": float(actual),
                "notes": notes.strip(),
            },
        )
        return
    with database_connection() as conn:
        conn.execute(
            """UPDATE budgets
               SET category = ?, category_type = ?, period = ?, budgeted = ?, actual = ?, notes = ?
               WHERE id = ? AND business_id = ?""",
            (category.strip(), category_type, period.strip(), float(budgeted),
             float(actual), notes.strip(), int(row_id), int(business_id)),
        )


def save_scenario(name: str, values: dict, business_id: int = 1) -> int:
    if DATABASE_URL:
        execute(
            DATABASE_URL,
            """INSERT INTO scenarios
               (business_id, name, dm, dl, mo, quantity, selling_price,
                variable_cost, fixed_cost)
               VALUES (:business_id, :name, :dm, :dl, :mo, :quantity,
                       :selling_price, :variable_cost, :fixed_cost)""",
            {"business_id": int(business_id), "name": name.strip(), **values},
        )
        row = fetch_one(
            DATABASE_URL,
            "SELECT id FROM scenarios WHERE business_id = :business_id "
            "ORDER BY id DESC LIMIT 1",
            {"business_id": int(business_id)},
        )
        return int(row["id"])
    with database_connection() as conn:
        cur = conn.execute(
            """INSERT INTO scenarios(name, dm, dl, mo, quantity, selling_price, variable_cost, fixed_cost, business_id)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (name.strip(), values["dm"], values["dl"], values["mo"], values["quantity"],
             values["selling_price"], values["variable_cost"], values["fixed_cost"],
             int(business_id)),
        )
        return int(cur.lastrowid)


def get_scenarios(business_id: int = 1):
    if DATABASE_URL:
        return fetch_all(
            DATABASE_URL,
            "SELECT * FROM scenarios WHERE business_id = :business_id "
            "ORDER BY id DESC",
            {"business_id": int(business_id)},
        )
    with database_connection() as conn:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM scenarios WHERE business_id = ? ORDER BY id DESC",
            (int(business_id),)
        ).fetchall()]


def bulk_insert_budgets(rows, business_id: int = 1) -> int:
    normalized = []
    for row in rows:
        if len(row) == 5:
            category, period, budgeted, actual, notes = row
            normalized.append((category, "expense", period, budgeted, actual, notes, int(business_id)))
        else:
            normalized.append((*tuple(row), int(business_id)))
    with database_connection() as conn:
        before = conn.total_changes
        conn.executemany(
            """INSERT INTO budgets(category, category_type, period, budgeted, actual, notes, business_id)
               VALUES (?, ?, ?, ?, ?, ?, ?)""", normalized
        )
        return conn.total_changes - before


def get_businesses():
    if DATABASE_URL:
        return fetch_all(
            DATABASE_URL,
            "SELECT id, name, base_currency, created_at "
            "FROM businesses ORDER BY name",
        )
    with database_connection() as conn:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM businesses ORDER BY name"
        ).fetchall()]


def add_revenue(period: str, category: str, amount: float, quantity: float = 0,
                notes: str = "", business_id: int = 1) -> int:
    amount = float(amount)
    quantity = float(quantity)
    if amount < 0 or quantity < 0:
        raise ValueError("Revenue amount and quantity cannot be negative.")
    with database_connection() as conn:
        cur = conn.execute(
            """INSERT INTO revenue_records(business_id, period, category, amount, quantity, notes)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (int(business_id), period.strip(), category.strip(), amount, quantity, notes.strip()),
        )
        return int(cur.lastrowid)


def get_revenues(business_id: int = 1, period: Optional[str] = None):
    clauses = ["business_id = ?"]
    params = [int(business_id)]
    if period:
        clauses.append("period = ?")
        params.append(period)
    with database_connection() as conn:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM revenue_records WHERE " + " AND ".join(clauses) +
            " ORDER BY period DESC, id DESC", params
        ).fetchall()]


def add_expense(period: str, category: str, amount: float, notes: str = "",
                business_id: int = 1) -> int:
    amount = float(amount)
    if amount < 0:
        raise ValueError("Expense amount cannot be negative.")
    with database_connection() as conn:
        cur = conn.execute(
            """INSERT INTO expense_records(business_id, period, category, amount, notes)
               VALUES (?, ?, ?, ?, ?)""",
            (int(business_id), period.strip(), category.strip(), amount, notes.strip()),
        )
        return int(cur.lastrowid)


def get_expenses(business_id: int = 1, period: Optional[str] = None):
    clauses = ["business_id = ?"]
    params = [int(business_id)]
    if period:
        clauses.append("period = ?")
        params.append(period)
    with database_connection() as conn:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM expense_records WHERE " + " AND ".join(clauses) +
            " ORDER BY period DESC, id DESC", params
        ).fetchall()]


def add_product(name: str, sku: str, unit_cost: float, selling_price: float,
                reorder_level: float = 0, business_id: int = 1) -> int:
    values = tuple(map(float, (unit_cost, selling_price, reorder_level)))
    if any(value < 0 for value in values):
        raise ValueError("Product cost, price, and reorder level cannot be negative.")
    with database_connection() as conn:
        cur = conn.execute(
            """INSERT INTO products(business_id, name, sku, unit_cost, selling_price, reorder_level)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (int(business_id), name.strip(), sku.strip(), *values),
        )
        return int(cur.lastrowid)


def get_products(business_id: int = 1):
    with database_connection() as conn:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM products WHERE business_id = ? ORDER BY name",
            (int(business_id),)
        ).fetchall()]


def add_inventory_movement(business_id: int, product_id: int, movement_type: str,
                           quantity: float, unit_cost: float, period: str,
                           reference: str = "") -> int:
    quantity = float(quantity)
    unit_cost = float(unit_cost)
    if quantity < 0 or unit_cost < 0:
        raise ValueError("Movement quantity and unit cost cannot be negative.")
    if movement_type not in {"stock_in", "stock_out", "adjustment", "transfer"}:
        raise ValueError("Unsupported inventory movement.")
    with database_connection() as conn:
        cur = conn.execute(
            """INSERT INTO inventory_transactions
               (business_id, product_id, movement_type, quantity, unit_cost, reference, period)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (int(business_id), int(product_id), movement_type, quantity, unit_cost,
             reference.strip(), period.strip()),
        )
        return int(cur.lastrowid)


def get_inventory_movements(business_id: int = 1):
    with database_connection() as conn:
        return [dict(r) for r in conn.execute(
            """SELECT t.*, p.name AS product_name, p.reorder_level
               FROM inventory_transactions t
               JOIN products p ON p.id = t.product_id
               WHERE t.business_id = ?
               ORDER BY t.period DESC, t.id DESC""",
            (int(business_id),)
        ).fetchall()]


def add_cash_transaction(business_id: int, period: str, category: str, cash_flow_type: str,
                         direction: str, amount: float, counterparty: str = "",
                         due_date: str = "", status: str = "recorded",
                         notes: str = "") -> int:
    amount = float(amount)
    if amount < 0:
        raise ValueError("Cash amount cannot be negative.")
    if cash_flow_type not in {"operating", "investing", "financing"}:
        raise ValueError("Invalid cash-flow type.")
    if direction not in {"inflow", "outflow"}:
        raise ValueError("Invalid cash direction.")
    with database_connection() as conn:
        cur = conn.execute(
            """INSERT INTO cash_transactions
               (business_id, period, category, cash_flow_type, direction, amount,
                counterparty, due_date, status, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (int(business_id), period.strip(), category.strip(), cash_flow_type,
             direction, amount, counterparty.strip(), due_date or None, status, notes.strip()),
        )
        return int(cur.lastrowid)


def get_cash_transactions(business_id: int = 1, period: Optional[str] = None):
    clauses = ["business_id = ?"]
    params = [int(business_id)]
    if period:
        clauses.append("period = ?")
        params.append(period)
    with database_connection() as conn:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM cash_transactions WHERE " + " AND ".join(clauses) +
            " ORDER BY period DESC, id DESC", params
        ).fetchall()]


def save_financial_alerts(alerts, business_id: int = 1) -> int:
    with database_connection() as conn:
        conn.execute("DELETE FROM financial_alerts WHERE business_id = ? AND resolved = 0",
                     (int(business_id),))
        before = conn.total_changes
        conn.executemany(
            """INSERT INTO financial_alerts
               (business_id, period, category, issue, severity, baseline, actual,
                deviation, suggested_action)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            [
                (int(business_id), alert["period"], alert["category"], alert["issue"],
                 alert["severity"], alert["baseline"], alert["actual"],
                 alert["deviation"], alert["suggested_action"])
                for alert in alerts
            ],
        )
        return conn.total_changes - before


def get_financial_alerts(business_id: int = 1):
    with database_connection() as conn:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM financial_alerts WHERE business_id = ? AND resolved = 0 "
            "ORDER BY severity DESC, period DESC",
            (int(business_id),)
        ).fetchall()]


def create_business(name: str, base_currency: str = "INR") -> int:
    if not name.strip():
        raise ValueError("Business name is required.")
    with database_connection() as conn:
        cur = conn.execute(
            "INSERT INTO businesses(name, base_currency) VALUES (?, ?)",
            (name.strip(), base_currency.strip() or "INR"),
        )
        return int(cur.lastrowid)


def register_user(email: str, display_name: str, password: str,
                  business_id: int = 1, role: str = "Business Owner") -> int:
    email = email.strip().lower()
    if not email or "@" not in email:
        raise ValueError("A valid email address is required.")
    if role not in {"Business Owner", "Administrator", "Finance Manager", "Analyst"}:
        raise ValueError("Invalid role.")
    password_hash, salt = hash_password(password)
    with database_connection() as conn:
        try:
            cur = conn.execute(
                """INSERT INTO users(email, display_name, password_hash, password_salt)
                   VALUES (?, ?, ?, ?)""",
                (email, display_name.strip(), password_hash, salt),
            )
            user_id = int(cur.lastrowid)
            conn.execute(
                "INSERT INTO memberships(business_id, user_id, role) VALUES (?, ?, ?)",
                (int(business_id), user_id, role),
            )
            return user_id
        except sqlite3.IntegrityError as exc:
            raise ValueError("Email is already registered.") from exc


def authenticate_user(email: str, password: str):
    with database_connection() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE email = ? AND is_active = 1",
            (email.strip().lower(),),
        ).fetchone()
    if not row:
        return None
    if not verify_password(password, row["password_hash"], row["password_salt"]):
        return None
    return dict(row)


def get_user_memberships(user_id: int):
    with database_connection() as conn:
        return [dict(r) for r in conn.execute(
            """SELECT m.role, b.id AS business_id, b.name, b.base_currency
               FROM memberships m
               JOIN businesses b ON b.id = m.business_id
               WHERE m.user_id = ?""",
            (int(user_id),)
        ).fetchall()]


def write_audit_log(business_id: int, user_id: Optional[int], action: str,
                    entity_type: str, entity_id: Optional[int] = None,
                    details: str = "") -> int:
    with database_connection() as conn:
        cur = conn.execute(
            """INSERT INTO audit_logs(business_id, user_id, action, entity_type, entity_id, details)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (int(business_id), user_id, action, entity_type, entity_id, details),
        )
        return int(cur.lastrowid)
