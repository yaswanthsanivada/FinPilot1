"""Import and export page."""
import pandas as pd
import streamlit as st

from database import bulk_insert_budgets, get_budgets
from modules.budgeting import variance
from modules.config import ALLOWED_UPLOAD_TYPES, MAX_UPLOAD_MB
from modules.io_reports import (
    generate_excel,
    generate_pdf,
    import_budgets,
    normalize_budget_frame,
    read_tabular,
)


def _variance_frame(df):
    if df.empty:
        return pd.DataFrame(columns=["category", "period", "budgeted", "actual",
                                     "CV", "CV_pct", "BU_pct", "classification"])
    output = df.copy()
    calculations = pd.DataFrame([
        variance(row.actual, row.budgeted) for row in output.itertuples(index=False)
    ])
    return pd.concat([output.reset_index(drop=True), calculations], axis=1)


def io_reports():
    st.title("Data Import & Exports")
    business_id = int(st.session_state.get("business_id", 1))

    st.subheader("Import budgets")
    uploaded = st.file_uploader(
        f"CSV or XLSX (maximum {MAX_UPLOAD_MB} MB)",
        type=ALLOWED_UPLOAD_TYPES,
    )
    if uploaded:
        if uploaded.size > MAX_UPLOAD_MB * 1024 * 1024:
            st.error(f"File exceeds the {MAX_UPLOAD_MB} MB upload limit.")
        else:
            try:
                preview = read_tabular(uploaded)
                uploaded.seek(0)
                st.caption("Preview before normalization")
                st.dataframe(preview.head(20), width="stretch", hide_index=True)

                try:
                    valid_preview, warnings = normalize_budget_frame(preview)
                    st.caption("Schema check")
                    st.write("Normalized columns: " + ", ".join(valid_preview.columns))
                    for warning in warnings:
                        st.warning(warning)
                except ValueError as exc:
                    st.error(str(exc))

                if st.button("Import file", width="content"):
                    inserted, skipped, warnings = import_budgets(
                        uploaded,
                        lambda rows: bulk_insert_budgets(rows, business_id),
                    )
                    st.success(f"Inserted: {inserted}")
                    st.info(f"Skipped: {skipped}")
                    for warning in warnings:
                        st.warning(warning)
            except (ValueError, pd.errors.ParserError) as exc:
                st.error(str(exc))

    st.subheader("In-memory downloads")
    budgets = pd.DataFrame(get_budgets(business_id=business_id))
    report = _variance_frame(budgets)
    excel = generate_excel([("Budgets", budgets), ("Variance", report)])
    pdf = generate_pdf("FinPilot CMA Report", [("Budgets", budgets), ("Variance", report)])

    c1, c2 = st.columns(2)
    c1.download_button(
        "Download Excel",
        excel,
        "finpilot.xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        width="stretch",
    )
    c2.download_button(
        "Download PDF",
        pdf,
        "finpilot.pdf",
        "application/pdf",
        width="stretch",
    )
