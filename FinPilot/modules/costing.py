"""Pure product-costing and marginal-costing formulas."""
import math


def product_cost(dm: float, dl: float, mo: float, quantity: float):
    dm, dl, mo, quantity = map(float, (dm, dl, mo, quantity))
    if any(value < 0 for value in (dm, dl, mo)):
        raise ValueError("Cost inputs cannot be negative.")
    if quantity <= 0:
        raise ValueError("Quantity must be greater than zero.")
    tpc = (dm * quantity) + (dl * quantity) + mo
    cpu = tpc / quantity
    return {"TPC": tpc, "CPU": cpu}


def gross_profit_per_unit(selling_price: float, cost_per_unit: float):
    return float(selling_price) - float(cost_per_unit)


def marginal_costing(selling_price: float, variable_cost: float, fixed_cost: float, quantity: float = 0):
    sp, vc, fc, q = map(float, (selling_price, variable_cost, fixed_cost, quantity))
    contribution = sp - vc
    pvr = (contribution / sp * 100) if sp else 0.0
    if contribution <= 0:
        return {
            "Contribution": contribution, "PVR": pvr, "BEP_units": None,
            "BEP_sales": None, "MOS_units": None, "MOS_sales": None,
            "Net_Profit": (q * contribution) - fc,
        }
    bep_units = math.ceil(fc / contribution)
    bep_sales = bep_units * sp
    mos_units = q - bep_units
    mos_sales = mos_units * sp
    return {
        "Contribution": contribution, "PVR": pvr, "BEP_units": bep_units,
        "BEP_sales": bep_sales, "MOS_units": mos_units, "MOS_sales": mos_sales,
        "Net_Profit": (q * contribution) - fc,
    }


def cvp_series(selling_price: float, variable_cost: float, fixed_cost: float,
               max_units: int):
    units = list(range(0, int(max_units) + 1, max(1, int(max_units) // 30)))
    return {
        "units": units,
        "revenue": [u * float(selling_price) for u in units],
        "total_cost": [float(fixed_cost) + u * float(variable_cost) for u in units],
    }
