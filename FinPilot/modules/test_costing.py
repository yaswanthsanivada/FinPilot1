import pytest

from modules.costing import marginal_costing, product_cost


def test_product_cost():
    assert product_cost(10, 5, 100, 10) == {"TPC": 250.0, "CPU": 25.0}


def test_marginal_bep():
    result = marginal_costing(100, 60, 1000, 30)
    assert result["Contribution"] == 40
    assert result["BEP_units"] == 25
    assert result["BEP_sales"] == 2500


def test_negative_contribution():
    result = marginal_costing(50, 60, 100, 10)
    assert result["BEP_units"] is None


def test_zero_quantity():
    with pytest.raises(ValueError):
        product_cost(1, 1, 1, 0)
