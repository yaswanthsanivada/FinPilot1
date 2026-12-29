from modules.budgeting import category_aggregations, variance


def test_variance_favorable():
    result = variance(80, 100)
    assert result["CV"] == -20
    assert result["classification"] == "Favorable"
    assert result["CV_pct"] == -20
    assert result["BU_pct"] == 80


def test_variance_zero_budget():
    result = variance(10, 0)
    assert result["CV_pct"] is None
    assert result["BU_pct"] is None


def test_revenue_variance_is_inverse():
    assert variance(120, 100, "revenue")["classification"] == "Favorable"
    assert variance(80, 100, "revenue")["classification"] == "Unfavorable"


def test_category_aggregations():
    rows = [{"category": "A", "budgeted": 10, "actual": 12}, {"category": "A", "budgeted": 5, "actual": 4}]
    assert category_aggregations(rows)[0] == {"category": "A", "budgeted": 15, "actual": 16}
