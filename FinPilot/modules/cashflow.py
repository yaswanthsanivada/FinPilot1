"""Cash-flow calculations based on recorded cash movements."""


def cash_flow_summary(transactions):
    summary = {"operating": 0.0, "investing": 0.0, "financing": 0.0}
    for transaction in transactions:
        category = str(transaction.get("cash_flow_type", "operating")).lower()
        amount = float(transaction.get("amount", 0))
        direction = str(transaction.get("direction", "outflow")).lower()
        signed = amount if direction == "inflow" else -amount
        if category in summary:
            summary[category] += signed
    summary["Net_Cash_Flow"] = sum(summary.values())
    return summary
