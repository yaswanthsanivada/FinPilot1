"""SQLite connection factory, schema setup, migrations, and CRUD helpers."""
import sqlite3
from typing import Optional
from modules.config import DB_PATH

_DB_INITIALIZED = False


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(force: bool = False) -> None:
    global _DB_INITIALIZED
    if _DB_INITIALIZED and not force:
        return
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS budgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                period TEXT NOT NULL,
                budgeted REAL NOT NULL,
                actual REAL NOT NULL DEFAULT 0,
                notes TEXT DEFAULT ''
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
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        budget_columns = {row["name"] for row in conn.execute("PRAGMA table_info(budgets)").fetchall()}
        for column, definition in (
            ("period", "TEXT"), ("budgeted", "REAL"), ("actual", "REAL"), ("notes", "TEXT DEFAULT ''")
        ):
            if column not in budget_columns:
                conn.execute(f"ALTER TABLE budgets ADD COLUMN {column} {definition}")
        budget_columns = {row["name"] for row in conn.execute("PRAGMA table_info(budgets)").fetchall()}
        if "planned_amount" in budget_columns and "budgeted" in budget_columns:
            conn.execute("UPDATE budgets SET budgeted = COALESCE(budgeted, planned_amount)")
        if "month_year" in budget_columns and "period" in budget_columns:
            conn.execute("UPDATE budgets SET period = COALESCE(NULLIF(period, ''), month_year)")
        if "actual_amount" in budget_columns and "actual" in budget_columns:
            conn.execute("UPDATE budgets SET actual = COALESCE(actual, actual_amount)")
        conn.execute("INSERT OR IGNORE INTO schema_migrations(version) VALUES (1)")
    _DB_INITIALIZED = True


def initialize_database(force: bool = False) -> None:
    init_db(force)


def add_budget(category: str, period: str, budgeted: float, actual: float = 0.0, notes: str = "") -> int:
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO budgets(category, period, budgeted, actual, notes) VALUES (?, ?, ?, ?, ?)",
            (category.strip(), period.strip(), float(budgeted), float(actual), notes.strip()),
        )
        return int(cur.lastrowid)


def get_budgets(period: Optional[str] = None, category: Optional[str] = None):
    clauses, params = [], []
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
    with get_connection() as conn:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


def delete_budget(row_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM budgets WHERE id = ?", (int(row_id),))


def update_budget(row_id: int, category: str, period: str, budgeted: float,
                  actual: float, notes: str) -> None:
    with get_connection() as conn:
        conn.execute(
            """UPDATE budgets
               SET category = ?, period = ?, budgeted = ?, actual = ?, notes = ?
               WHERE id = ?""",
            (category.strip(), period.strip(), float(budgeted), float(actual),
             notes.strip(), int(row_id)),
        )


def save_scenario(name: str, values: dict) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            """INSERT INTO scenarios(name, dm, dl, mo, quantity, selling_price, variable_cost, fixed_cost)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (name.strip(), values["dm"], values["dl"], values["mo"], values["quantity"],
             values["selling_price"], values["variable_cost"], values["fixed_cost"]),
        )
        return int(cur.lastrowid)


def get_scenarios():
    with get_connection() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM scenarios ORDER BY id DESC").fetchall()]


def bulk_insert_budgets(rows) -> int:
    with get_connection() as conn:
        before = conn.total_changes
        conn.executemany(
            "INSERT INTO budgets(category, period, budgeted, actual, notes) VALUES (?, ?, ?, ?, ?)", rows
        )
        return conn.total_changes - before
