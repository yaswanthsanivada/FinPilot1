"""Transparent, deterministic financial anomaly detection."""


def detect_variance_alerts(rows, threshold_pct=15.0):
    alerts = []
    threshold = float(threshold_pct)
    for row in rows:
        category = str(row.get("category", "Unknown"))
        period = str(row.get("period", ""))
        actual = float(row.get("actual", 0))
        baseline = float(row.get("budgeted", 0))
        if baseline <= 0:
            continue
        deviation = (actual - baseline) / baseline * 100
        if deviation >= threshold:
            alerts.append({
                "category": category,
                "period": period,
                "issue": "Actual spend exceeded the budget baseline.",
                "baseline": baseline,
                "actual": actual,
                "deviation": deviation,
                "severity": "high" if deviation >= threshold * 2 else "medium",
                "suggested_action": "Review invoices, production volume, and category drivers.",
            })
    return alerts
