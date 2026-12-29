"""Pure budgeting and variance calculations."""


def variance(actual: float, budget: float, category_type: str = "expense"):
    a, b = float(actual), float(budget)
    category_type = category_type.lower().strip()
    if category_type not in {"expense", "revenue"}:
        raise ValueError("category_type must be 'expense' or 'revenue'.")
    if a < 0 or b < 0:
        raise ValueError("Actual and budget values must be non-negative.")
    cv = a - b
    cv_pct = (cv / b * 100) if b else None
    bu_pct = (a / b * 100) if b else None
    if cv == 0:
        classification = "On Budget"
    elif (category_type == "expense" and cv < 0) or (category_type == "revenue" and cv > 0):
        classification = "Favorable"
    else:
        classification = "Unfavorable"
    return {"CV": cv, "CV_pct": cv_pct, "BU_pct": bu_pct, "classification": classification}


def category_aggregations(rows):
    totals = {}
    for row in rows:
        category = str(row["category"])
        totals.setdefault(category, [0.0, 0.0])
        totals[category][0] += float(row.get("budgeted", 0))
        totals[category][1] += float(row.get("actual", 0))
    return [
        {"category": category, "budgeted": values[0], "actual": values[1]}
        for category, values in sorted(totals.items())
    ]


def portfolio_summary(rows):
    budgeted = sum(float(row.get("budgeted", 0)) for row in rows)
    actual = sum(float(row.get("actual", 0)) for row in rows)
    net_variance = actual - budgeted
    utilization = (actual / budgeted * 100) if budgeted else 0.0
    return {
        "budgeted": budgeted, "actual": actual,
        "net_variance": net_variance, "utilization": utilization,
    }
