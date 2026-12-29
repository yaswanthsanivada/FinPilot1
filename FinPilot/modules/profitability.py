"""Centralized profitability calculations."""
from decimal import Decimal, InvalidOperation


def _decimal(value):
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("Financial amount is invalid.")
    if not amount.is_finite():
        raise ValueError("Financial amount must be finite.")
    if amount < 0:
        raise ValueError("Financial amount cannot be negative.")
    return amount


def profitability(revenue, cogs, operating_expenses, other_income=0,
                  finance_cost=0, tax=0):
    revenue = _decimal(revenue)
    cogs = _decimal(cogs)
    operating_expenses = _decimal(operating_expenses)
    other_income = _decimal(other_income)
    finance_cost = _decimal(finance_cost)
    tax = _decimal(tax)
    gross_profit = revenue - cogs
    operating_profit = gross_profit - operating_expenses
    net_profit = revenue + other_income - cogs - operating_expenses - finance_cost - tax
    gross_margin = (gross_profit / revenue * 100) if revenue else None
    net_margin = (net_profit / (revenue + other_income) * 100) if revenue + other_income else None
    return {
        "Revenue": float(revenue),
        "COGS": float(cogs),
        "Gross_Profit": float(gross_profit),
        "Gross_Margin": float(gross_margin) if gross_margin is not None else None,
        "Operating_Expenses": float(operating_expenses),
        "Operating_Profit": float(operating_profit),
        "Other_Income": float(other_income),
        "Finance_Cost": float(finance_cost),
        "Tax": float(tax),
        "Net_Profit": float(net_profit),
        "Net_Margin": float(net_margin) if net_margin is not None else None,
    }
