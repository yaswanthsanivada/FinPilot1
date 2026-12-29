import sqlite3
from database import (
    REQUIRED_TABLES,
    add_budget,
    delete_budget,
    get_budgets,
    get_businesses,
    init_db,
    inspect_database_schema,
    update_budget,
)


def test_budget_crud(tmp_path, monkeypatch):
    monkeypatch.setattr("database.DB_PATH", tmp_path / "test.db")
    init_db(force=True)
    row_id = add_budget("Test", "2026-12", 100, 80)
    rows = get_budgets(period="2026-12")
    assert any(row["id"] == row_id and row["category"] == "Test" for row in rows)
    delete_budget(row_id)
    assert not get_budgets(period="2026-12")


def test_budget_update(tmp_path, monkeypatch):
    monkeypatch.setattr("database.DB_PATH", tmp_path / "test.db")
    init_db(force=True)
    row_id = add_budget("Test", "2026-12", 100, 80)
    update_budget(row_id, "Updated", "2027-01", 150, 120, "edited")
    row = get_budgets()[0]
    assert row["category"] == "Updated"
    assert row["period"] == "2027-01"
    assert row["budgeted"] == 150


def test_fresh_database_initializes_all_required_tables(tmp_path, monkeypatch):
    database_path = tmp_path / "missing" / "fresh.db"
    monkeypatch.setattr("database.DB_PATH", database_path)
    init_db(force=True)
    with sqlite3.connect(database_path) as conn:
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
    assert REQUIRED_TABLES <= tables
    assert get_businesses()


def test_repeated_initialization_is_idempotent(tmp_path, monkeypatch):
    database_path = tmp_path / "repeat.db"
    monkeypatch.setattr("database.DB_PATH", database_path)
    init_db(force=True)
    init_db(force=True)
    init_db(force=True)
    assert len(get_businesses()) >= 1


def test_existing_database_migrates_missing_businesses_table(tmp_path, monkeypatch):
    database_path = tmp_path / "legacy.db"
    with sqlite3.connect(database_path) as conn:
        conn.execute(
            "CREATE TABLE budgets("
            "id INTEGER PRIMARY KEY, category TEXT, period TEXT,"
            "budgeted REAL, actual REAL, notes TEXT)"
        )
        conn.execute(
            "INSERT INTO budgets(category, period, budgeted, actual, notes)"
            " VALUES ('Materials', '2026-12', 100, 80, 'preserved')"
        )
    monkeypatch.setattr("database.DB_PATH", database_path)
    init_db(force=True)
    assert get_businesses()
    assert get_budgets()[0]["category"] == "Materials"


def test_missing_database_directory_is_created(tmp_path, monkeypatch):
    database_path = tmp_path / "new" / "nested" / "finpilot.db"
    monkeypatch.setattr("database.DB_PATH", database_path)
    init_db(force=True)
    assert database_path.exists()
    assert database_path.parent.is_dir()


def test_existing_financial_data_is_preserved(tmp_path, monkeypatch):
    database_path = tmp_path / "preserve.db"
    monkeypatch.setattr("database.DB_PATH", database_path)
    init_db(force=True)
    row_id = add_budget("Preserved", "2026-12", 500, 450)
    init_db(force=True)
    rows = get_budgets(period="2026-12")
    assert any(row["id"] == row_id and row["category"] == "Preserved" for row in rows)


def test_database_connection_uses_monkeypatched_path(tmp_path, monkeypatch):
    database_path = tmp_path / "path-check.db"
    monkeypatch.setattr("database.DB_PATH", database_path)
    init_db(force=True)
    assert database_path.exists()
    assert get_budgets() == []


def test_missing_businesses_columns_are_reported_exactly(tmp_path, monkeypatch):
    database_path = tmp_path / "businesses-legacy.db"
    with sqlite3.connect(database_path) as conn:
        conn.execute("CREATE TABLE businesses(id INTEGER PRIMARY KEY, name TEXT)")
        conn.execute("INSERT INTO businesses(name) VALUES ('Legacy Business')")
    monkeypatch.setattr("database.DB_PATH", database_path)
    init_db(force=True)
    with sqlite3.connect(database_path) as conn:
        report = inspect_database_schema(conn)
    assert "base_currency" in {
        column["name"] for column in report["column_details"]["businesses"]
    }
    assert "created_at" in {
        column["name"] for column in report["column_details"]["businesses"]
    }


def test_missing_users_columns_are_migrated(tmp_path, monkeypatch):
    database_path = tmp_path / "users-legacy.db"
    with sqlite3.connect(database_path) as conn:
        conn.execute("CREATE TABLE users(id INTEGER PRIMARY KEY)")
    monkeypatch.setattr("database.DB_PATH", database_path)
    init_db(force=True)
    with sqlite3.connect(database_path) as conn:
        columns = {
            row[1]
            for row in conn.execute("PRAGMA table_info(users)")
        }
    assert {"email", "display_name", "password_hash", "password_salt",
            "is_active", "created_at"} <= columns


def test_missing_budget_and_scenario_columns_preserve_records(tmp_path, monkeypatch):
    database_path = tmp_path / "legacy-financial.db"
    with sqlite3.connect(database_path) as conn:
        conn.execute(
            "CREATE TABLE budgets(id INTEGER PRIMARY KEY, category TEXT,"
            " month_year TEXT, planned_amount REAL, actual_amount REAL,"
            " period TEXT DEFAULT '', budgeted REAL, actual REAL,"
            " notes TEXT DEFAULT '')"
        )
        conn.execute(
            "INSERT INTO budgets(category, month_year, planned_amount,"
            " actual_amount) VALUES ('Materials', '2026-12', 900, 750)"
        )
        conn.execute(
            "CREATE TABLE scenarios(id INTEGER PRIMARY KEY, name TEXT,"
            " dm REAL, dl REAL, mo REAL, quantity REAL,"
            " selling_price REAL, variable_cost REAL, fixed_cost REAL,"
            " created_at TEXT)"
        )
        conn.execute(
            "INSERT INTO scenarios(name, dm, dl, mo, quantity,"
            " selling_price, variable_cost, fixed_cost)"
            " VALUES ('Legacy', 10, 5, 20, 100, 50, 30, 1000)"
        )
    monkeypatch.setattr("database.DB_PATH", database_path)
    init_db(force=True)
    with sqlite3.connect(database_path) as conn:
        budget = conn.execute("SELECT * FROM budgets").fetchone()
        scenario = conn.execute("SELECT * FROM scenarios").fetchone()
    assert budget is not None
    assert scenario is not None
    assert budget[1] == "Materials"


def test_migration_backup_is_created(tmp_path, monkeypatch):
    database_path = tmp_path / "backup.db"
    with sqlite3.connect(database_path) as conn:
        conn.execute("CREATE TABLE legacy_data(id INTEGER PRIMARY KEY, value TEXT)")
        conn.execute("INSERT INTO legacy_data(value) VALUES ('keep-me')")
    monkeypatch.setattr("database.DB_PATH", database_path)
    init_db(force=True)
    backups = list((tmp_path / "backups").glob("*.db"))
    assert backups
    with sqlite3.connect(backups[0]) as conn:
        row = conn.execute("SELECT value FROM legacy_data").fetchone()
    assert row[0] == "keep-me"


def test_foreign_key_integrity_after_initialization(tmp_path, monkeypatch):
    database_path = tmp_path / "foreign-keys.db"
    monkeypatch.setattr("database.DB_PATH", database_path)
    init_db(force=True)
    with sqlite3.connect(database_path) as conn:
        violations = conn.execute("PRAGMA foreign_key_check").fetchall()
    assert violations == []
