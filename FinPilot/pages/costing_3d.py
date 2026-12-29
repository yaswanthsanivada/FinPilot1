"""Costing and 3D profit surface page."""
import numpy as np
import plotly.graph_objects as go
import streamlit as st

from database import save_scenario
from modules.config import CURRENCY_SYMBOL, DEFAULT_WORKSHOP
from modules.costing import cvp_series, gross_profit_per_unit, marginal_costing, product_cost


def costing_3d():
    st.title("Costing & 3D Simulator")
    d = DEFAULT_WORKSHOP

    c1, c2, c3, c4 = st.columns(4)
    dm = c1.number_input("Direct Material / unit (DM)", min_value=0.0, value=d["dm"])
    dl = c2.number_input("Direct Labor / unit (DL)", min_value=0.0, value=d["dl"])
    mo = c3.number_input("Manufacturing Overhead (MO)", min_value=0.0, value=d["mo"])
    quantity = c4.number_input("Quantity (Q)", min_value=0.01, value=d["quantity"])
    c1, c2, c3 = st.columns(3)
    selling_price = c1.number_input("Selling Price (SP)", min_value=0.0, value=d["selling_price"])
    variable_cost = c2.number_input("Variable Cost (VC)", min_value=0.0, value=d["variable_cost"])
    fixed_cost = c3.number_input("Fixed Cost (FC)", min_value=0.0, value=d["fixed_cost"])

    try:
        costing = product_cost(dm, dl, mo, quantity)
        gpu = gross_profit_per_unit(selling_price, costing["CPU"])
        marginal = marginal_costing(selling_price, variable_cost, fixed_cost, quantity)
    except ValueError as exc:
        st.error(str(exc))
        return

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("TPC", f"{CURRENCY_SYMBOL}{costing['TPC']:,.2f}")
    k2.metric("CPU", f"{CURRENCY_SYMBOL}{costing['CPU']:,.2f}")
    k3.metric("GPU", f"{CURRENCY_SYMBOL}{gpu:,.2f}")
    k4.metric("BEP Units",
              "N/A" if marginal["BEP_units"] is None else f"{marginal['BEP_units']:,.0f}")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Contribution", f"{CURRENCY_SYMBOL}{marginal['Contribution']:,.2f}")
    k2.metric("P/V Ratio", f"{marginal['PVR']:,.2f}%")
    k3.metric("Margin of Safety", f"{marginal['MOS_units']:,.0f} units" if marginal["MOS_units"] is not None else "N/A")
    k4.metric("Net Profit", f"{CURRENCY_SYMBOL}{marginal['Net_Profit']:,.2f}")

    if marginal["Contribution"] <= 0:
        st.warning("Contribution is zero or negative. Break-even cannot be calculated.")

    surface_col, line_col = st.columns([1.35, 1])
    with surface_col:
        price_span = max(selling_price * 0.25, 1.0)
        prices = np.linspace(max(0, selling_price - price_span), selling_price + price_span, 24)
        max_units = max(int(quantity * 1.5), 100)
        volumes = np.linspace(0, max_units, 24)
        z = np.array([[(p * u) - fixed_cost - (variable_cost * u) for u in volumes] for p in prices])
        surface = go.Surface(
            x=volumes, y=prices, z=z,
            colorscale="Teal", opacity=.92,
            colorbar=dict(title=f"Profit ({CURRENCY_SYMBOL})"),
            contours={"z": {"show": True, "usecolormap": True, "project": {"z": True}}},
            hovertemplate="Volume=%{x:,.0f}<br>Price=%{y:,.2f}<br>Profit=" + CURRENCY_SYMBOL + "%{z:,.2f}<extra></extra>",
            lighting=dict(ambient=.55, diffuse=.75, roughness=.8, specular=.25),
        )
        fig = go.Figure(surface)
        fig.update_layout(
            title="Profit Surface: Price x Volume",
            height=520,
            scene=dict(
                xaxis_title="Volume (units)",
                yaxis_title=f"Price ({CURRENCY_SYMBOL})",
                zaxis_title=f"Profit ({CURRENCY_SYMBOL})",
            ),
            margin=dict(l=0, r=0, t=50, b=0),
        )
        st.plotly_chart(fig, width="stretch")

    with line_col:
        bep = marginal["BEP_units"]
        plot_max = max(int(quantity * 1.5), int(bep * 2) if bep else int(quantity))
        series = cvp_series(selling_price, variable_cost, fixed_cost, plot_max)
        fig = go.Figure()
        fig.add_scatter(x=series["units"], y=series["revenue"],
                        name="Revenue", mode="lines", line=dict(width=3))
        fig.add_scatter(x=series["units"], y=series["total_cost"],
                        name="Total Cost", mode="lines", line=dict(width=3))
        if bep is not None:
            fig.add_vline(x=bep, line_dash="dash", line_color="#ef4444",
                          annotation_text=f"BEP {bep:,.0f}", annotation_position="top")
        fig.update_layout(
            title="Break-even: Revenue vs Total Cost",
            height=520, hovermode="x unified",
            xaxis_title="Units", yaxis_title=CURRENCY_SYMBOL,
        )
        st.plotly_chart(fig, width="stretch")

    with st.form("save_scenario"):
        name = st.text_input("Scenario name", "Workshop Scenario")
        saved = st.form_submit_button("Save scenario")
    if saved:
        save_scenario(name, {
            "dm": dm, "dl": dl, "mo": mo, "quantity": quantity,
            "selling_price": selling_price, "variable_cost": variable_cost,
            "fixed_cost": fixed_cost,
        }, int(st.session_state.get("business_id", 1)))
        st.success("Scenario saved.")
