import pytest

from modules.cashflow import cash_flow_summary
from modules.intelligence import detect_variance_alerts
from modules.inventory import apply_stock_movement, weighted_average_value


def test_inventory_rejects_negative_movement():
    with pytest.raises(ValueError):
        apply_stock_movement(10, "stock_out", 20)


def test_inventory_weighted_average():
    value = weighted_average_value([
        {"quantity": 10, "unit_cost": 100},
        {"quantity": 10, "unit_cost": 150},
    ])
    assert value == 125


def test_cash_flow_distinguishes_movements():
    summary = cash_flow_summary([
        {"cash_flow_type": "operating", "direction": "inflow", "amount": 100},
        {"cash_flow_type": "operating", "direction": "outflow", "amount": 30},
        {"cash_flow_type": "investing", "direction": "outflow", "amount": 20},
    ])
    assert summary["operating"] == 70
    assert summary["investing"] == -20
    assert summary["Net_Cash_Flow"] == 50


def test_intelligence_threshold():
    alerts = detect_variance_alerts([
        {"category": "Materials", "period": "2026-12", "budgeted": 100, "actual": 120},
    ], 15)
    assert len(alerts) == 1
    assert alerts[0]["deviation"] == 20
