from database import delete_budget, get_budgets, init_db, add_budget, update_budget


def test_budget_crud(tmp_path, monkeypatch):
    monkeypatch.setattr("database.DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr("database._DB_INITIALIZED", False)
    init_db(force=True)
    row_id = add_budget("Test", "2026-12", 100, 80)
    rows = get_budgets(period="2026-12")
    assert any(row["id"] == row_id and row["category"] == "Test" for row in rows)
    delete_budget(row_id)
    assert not get_budgets(period="2026-12")


def test_budget_update(tmp_path, monkeypatch):
    monkeypatch.setattr("database.DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr("database._DB_INITIALIZED", False)
    init_db(force=True)
    row_id = add_budget("Test", "2026-12", 100, 80)
    update_budget(row_id, "Updated", "2027-01", 150, 120, "edited")
    row = get_budgets()[0]
    assert row["category"] == "Updated"
    assert row["period"] == "2027-01"
    assert row["budgeted"] == 150
