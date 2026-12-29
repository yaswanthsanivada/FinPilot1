"""Inventory management page."""
import streamlit as st

from database import (add_inventory_movement, add_product, get_inventory_movements,
                      get_products)
from modules.inventory import apply_stock_movement


def inventory_page():
    st.title("Inventory Management")
    business_id = int(st.session_state.get("business_id", 1))

    with st.expander("Add product", expanded=False):
        with st.form("add_product"):
            c1, c2 = st.columns(2)
            name = c1.text_input("Product name")
            sku = c2.text_input("SKU")
            c1, c2, c3 = st.columns(3)
            unit_cost = c1.number_input("Unit cost", min_value=0.0, value=0.0)
            selling_price = c2.number_input("Selling price", min_value=0.0, value=0.0)
            reorder_level = c3.number_input("Reorder level", min_value=0.0, value=0.0)
            submitted = st.form_submit_button("Add product")
        if submitted:
            if not name.strip():
                st.error("Product name is required.")
            else:
                try:
                    add_product(name, sku, unit_cost, selling_price,
                                reorder_level, business_id)
                    st.success("Product recorded.")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))

    products = get_products(business_id)
    if not products:
        st.info("Add a product before recording stock movements.")
        return

    with st.expander("Record stock movement", expanded=True):
        with st.form("stock_movement"):
            c1, c2, c3 = st.columns(3)
            product_id = c1.selectbox("Product", [p["id"] for p in products],
                                      format_func=lambda pid: next(
                                          p["name"] for p in products if p["id"] == pid
                                      ))
            movement_type = c2.selectbox("Movement", ["stock_in", "stock_out", "adjustment"])
            quantity = c3.number_input("Quantity", min_value=0.0, value=0.0)
            c1, c2, c3 = st.columns(3)
            unit_cost = c1.number_input("Unit cost", min_value=0.0, value=0.0)
            period = c2.text_input("Period", "2026-12")
            reference = c3.text_input("Reference")
            submitted_movement = st.form_submit_button("Record movement")
        if submitted_movement:
            try:
                movements = get_inventory_movements(business_id)
                current = sum(
                    (m["quantity"] if m["movement_type"] == "stock_in" else -m["quantity"])
                    for m in movements if m["product_id"] == product_id
                )
                movement_direction = "stock_in" if movement_type in ("stock_in", "adjustment") else "stock_out"
                apply_stock_movement(current, movement_direction, quantity)
                add_inventory_movement(business_id, product_id, movement_type,
                                       quantity, unit_cost, period, reference)
                st.success("Stock movement recorded.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))

    movements = get_inventory_movements(business_id)
    if not movements:
        st.info("No stock movements recorded.")
        return

    rows = []
    for product in products:
        product_movements = [m for m in movements if m["product_id"] == product["id"]]
        stock = sum(
            m["quantity"] if m["movement_type"] == "stock_in" else -m["quantity"]
            for m in product_movements
        )
        value = stock * float(product["unit_cost"])
        status = "Low stock" if stock <= float(product["reorder_level"]) else "In stock"
        rows.append({
            "Product": product["name"],
            "SKU": product["sku"] or "",
            "Stock": stock,
            "Reorder level": product["reorder_level"],
            "Estimated inventory value": value,
            "Status": status,
        })
    st.dataframe(rows, width="stretch", hide_index=True)
