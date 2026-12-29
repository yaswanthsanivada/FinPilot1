import pytest

from modules.profitability import profitability


def test_profitability_reconciliation():
    result = profitability(1000, 400, 250, 50, 20, 30)
    assert result["Gross_Profit"] == 600
    assert result["Operating_Profit"] == 350
    assert result["Net_Profit"] == 350
    assert result["Gross_Margin"] == 60
    assert result["Net_Margin"] == pytest.approx(33.33333333333333)


def test_profitability_rejects_negative_values():
    with pytest.raises(ValueError):
        profitability(100, -10, 20)


def test_profitability_zero_revenue_uses_na_margins():
    result = profitability(0, 0, 0)
    assert result["Gross_Margin"] is None
    assert result["Net_Margin"] is None
