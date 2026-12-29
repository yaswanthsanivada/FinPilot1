"""Inventory valuation and stock reconciliation helpers."""


def weighted_average_value(stock_records):
    total_quantity = 0.0
    total_value = 0.0
    for record in stock_records:
        quantity = float(record["quantity"])
        unit_cost = float(record["unit_cost"])
        if quantity < 0:
            raise ValueError("Stock receipt quantity cannot be negative.")
        total_quantity += quantity
        total_value += quantity * unit_cost
    return (total_value / total_quantity) if total_quantity else 0.0


def apply_stock_movement(current_quantity, movement_type, quantity, allow_negative=False):
    current = float(current_quantity)
    moved = float(quantity)
    if moved < 0:
        raise ValueError("Movement quantity cannot be negative.")
    if movement_type in ("stock_in", "adjustment_in"):
        next_quantity = current + moved
    elif movement_type in ("stock_out", "adjustment_out"):
        next_quantity = current - moved
    else:
        raise ValueError("Unsupported stock movement.")
    if next_quantity < 0 and not allow_negative:
        raise ValueError("Stock movement would create negative inventory.")
    return next_quantity
