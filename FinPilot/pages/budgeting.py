"""Budget, variance, and record management page."""
import pandas as pd
import streamlit as st

from database import add_budget, delete_budget, get_budgets, update_budget
from modules.budgeting import variance
from modules.config import CURRENCY_SYMBOL


def budgeting():
    st.title("Budget & Variance")
    business_id = int(st.session_state.get("business_id", 1))
    all_rows = pd.DataFrame(get_budgets(business_id=business_id))

    with st.expander("Add budget record", expanded=True):
        with st.form("add_budget"):
            c1, c2, c3, c4 = st.columns(4)
            category = c1.text_input("Category")
            period = c2.text_input("Period", "2026-12")
            budgeted = c3.number_input("Budgeted", min_value=0.0, value=0.0)
            actual = c4.number_input("Actual", min_value=0.0, value=0.0)
            notes = st.text_input("Notes")
            category_type = st.selectbox("Category type", ["expense", "revenue"])
            submitted = st.form_submit_button("Save record")
        if submitted:
            if not category.strip():
                st.error("Category is required.")
            else:
                add_budget(category, period, budgeted, actual, notes,
                           category_type, business_id)
                st.success("Record saved.")
                st.rerun()

    c1, c2 = st.columns(2)
    periods = ["All periods"] + (sorted(all_rows["period"].dropna().unique()) if not all_rows.empty else [])
    categories = ["All categories"] + (sorted(all_rows["category"].dropna().unique()) if not all_rows.empty else [])
    period = c1.selectbox("Period", periods)
    category = c2.selectbox("Category", categories)

    global_period = st.session_state.get("period_filter", "All periods")
    period_filter = period
    if period == "All periods" and global_period not in ("All periods", ""):
        period_filter = global_period

    filtered = get_budgets(
        period=None if period_filter == "All periods" else period_filter,
        category=None if category == "All categories" else category,
        business_id=business_id,
    )
    report = pd.DataFrame(filtered)
    if report.empty:
        st.info("No records match the filters.")
        return

    calculations = [
        variance(row.actual, row.budgeted, getattr(row, "category_type", "expense"))
        for row in report.itertuples(index=False)
    ]
    calc_df = pd.DataFrame(calculations)
    report = pd.concat([report.reset_index(drop=True), calc_df], axis=1)

    def status_label(value):
        if value == "Favorable":
            return "Favorable"
        if value == "Unfavorable":
            return "Unfavorable"
        return "On Budget"

    display = report.copy()
    display["status"] = display["classification"].map(status_label)
    display["CV"] = display["CV"].map(lambda v: f"{CURRENCY_SYMBOL}{v:,.2f}")
    display["CV_pct"] = display["CV_pct"].map(lambda v: "N/A" if v is None else f"{v:,.2f}%")
    display["BU_pct"] = display["BU_pct"].map(lambda v: "N/A" if v is None else f"{v:,.2f}%")
    st.dataframe(display, width="stretch", hide_index=True)

    st.subheader("Edit or delete")
    for row in report.to_dict("records"):
        with st.expander(f"{row['category']} • {row['period']} • {row['classification']}", expanded=False):
            c1, c2, c3, c4 = st.columns(4)
            new_category = c1.text_input("Category", row["category"], key=f"c-{row['id']}")
            new_period = c2.text_input("Period", row["period"], key=f"p-{row['id']}")
            new_budgeted = c3.number_input("Budgeted", 0.0, None, float(row["budgeted"]), key=f"b-{row['id']}")
            new_actual = c4.number_input("Actual", 0.0, None, float(row["actual"]), key=f"a-{row['id']}")
            new_notes = st.text_input("Notes", row["notes"] or "", key=f"n-{row['id']}")
            new_category_type = st.selectbox(
                "Category type",
                ["expense", "revenue"],
                index=0 if row.get("category_type", "expense") == "expense" else 1,
                key=f"type-{row['id']}",
            )
            c1, c2 = st.columns(2)
            if c1.button("Update", key=f"update-{row['id']}", width="stretch"):
                update_budget(row["id"], new_category, new_period, new_budgeted,
                              new_actual, new_notes, new_category_type, business_id)
                st.success("Record updated.")
                st.rerun()
            if c2.button("Delete", key=f"delete-{row['id']}", width="stretch"):
                delete_budget(row["id"], business_id)
                st.success("Record deleted.")
                st.rerun()
