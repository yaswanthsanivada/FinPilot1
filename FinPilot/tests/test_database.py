import sqlite3

from database import (
    REQUIRED_TABLES,
    add_budget,
    delete_budget,
    get_budgets,
    get_businesses,
    init_db,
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
