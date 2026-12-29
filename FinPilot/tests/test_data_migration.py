import sqlite3

from modules.data_migration import migrate_sqlite_to_destination
from modules.db_factory import get_engine


def test_sqlite_to_sqlite_dry_run_preserves_row_counts(tmp_path):
    source = tmp_path / "source.db"
    destination = tmp_path / "destination.db"
    with sqlite3.connect(source) as conn:
        conn.execute(
            "CREATE TABLE businesses(id INTEGER PRIMARY KEY, name TEXT,"
            " base_currency TEXT, created_at TEXT)"
        )
        conn.execute(
            "INSERT INTO businesses(id, name, base_currency)"
            " VALUES (7, 'Legacy Business', 'INR')"
        )

    report = migrate_sqlite_to_destination(
        source,
        get_engine(f"sqlite:///{destination}"),
        dry_run=True,
    )
    assert report["tables"]["businesses"]["source_rows"] == 1
    assert report["tables"]["businesses"]["destination_rows"] == 0
    assert report["tables"]["businesses"]["status"] == "would_migrate"


def test_sqlite_to_sqlite_migration_preserves_primary_key(tmp_path):
    source = tmp_path / "source.db"
    destination = tmp_path / "destination.db"
    with sqlite3.connect(source) as conn:
        conn.execute(
            "CREATE TABLE businesses(id INTEGER PRIMARY KEY, name TEXT,"
            " base_currency TEXT, created_at TEXT)"
        )
        conn.execute(
            "INSERT INTO businesses(id, name, base_currency)"
            " VALUES (7, 'Legacy Business', 'INR')"
        )

    report = migrate_sqlite_to_destination(
        source,
        get_engine(f"sqlite:///{destination}"),
        dry_run=False,
    )
    assert report["tables"]["businesses"]["migrated_rows"] == 1
    with sqlite3.connect(destination) as conn:
        row = conn.execute(
            "SELECT id, name, base_currency FROM businesses"
        ).fetchone()
    assert row == (7, "Legacy Business", "INR")


def test_negative_financial_amount_blocks_migration(tmp_path):
    source = tmp_path / "source.db"
    destination = tmp_path / "destination.db"
    with sqlite3.connect(source) as conn:
        conn.execute(
            "CREATE TABLE budgets(id INTEGER PRIMARY KEY,"
            " business_id INTEGER, category TEXT, category_type TEXT,"
            " period TEXT, budgeted REAL, actual REAL, notes TEXT)"
        )
        conn.execute(
            "INSERT INTO budgets(id, business_id, category, period,"
            " budgeted, actual) VALUES (1, 1, 'Materials', '2026-12',"
            " 100, -5)"
        )

    import pytest

    with pytest.raises(ValueError):
        migrate_sqlite_to_destination(
            source,
            get_engine(f"sqlite:///{destination}"),
            dry_run=False,
        )
