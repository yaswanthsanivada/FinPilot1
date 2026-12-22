"""Pure budgeting and variance calculations."""


def variance(actual: float, budget: float):
    a, b = float(actual), float(budget)
    cv = a - b
    cv_pct = (cv / b * 100) if b else 0.0
    bu_pct = (a / b * 100) if b else 0.0
    if cv > 0:
        classification = "Unfavorable"
    elif cv < 0:
        classification = "Favorable"
    else:
        classification = "On Budget"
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
