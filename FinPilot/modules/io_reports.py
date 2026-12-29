"""Data ingestion and in-memory report exporters."""
import re
from io import BytesIO

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from modules.config import SCHEMA_COLUMN_MAPS


def normalize_headers(columns):
    return [re.sub(r"[^a-z0-9]+", "_", str(c).strip().lower()).strip("_") for c in columns]


def read_tabular(source):
    name = getattr(source, "name", "").lower()
    if name.endswith(".csv"):
        return pd.read_csv(source)
    if name.endswith(".xlsx"):
        return pd.read_excel(source, engine="openpyxl")
    raise ValueError("Unsupported file type.")


def normalize_budget_frame(df):
    df = df.copy()
    df.columns = normalize_headers(df.columns)
    aliases = SCHEMA_COLUMN_MAPS["budgets"]
    renamed = {}
    for canonical, choices in aliases.items():
        normalized_choices = normalize_headers(choices)
        match = next((c for c in normalized_choices if c in df.columns), None)
        if match:
            renamed[match] = canonical
    df = df.rename(columns=renamed)
    required = {"category", "period", "budgeted"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(sorted(missing)))
    if "actual" not in df.columns:
        df["actual"] = 0.0
    if "notes" not in df.columns:
        df["notes"] = ""
    if "category_type" not in df.columns:
        df["category_type"] = "expense"
    df["category"] = df["category"].astype("string").str.strip()
    df["period"] = df["period"].astype("string").str.strip()
    df["budgeted"] = pd.to_numeric(df["budgeted"], errors="coerce")
    df["actual"] = pd.to_numeric(df["actual"], errors="coerce").fillna(0)
    df["notes"] = df["notes"].fillna("").astype(str).str.strip()
    df["category_type"] = df["category_type"].fillna("expense").astype(str).str.strip().str.lower()
    df["category_type"] = df["category_type"].where(df["category_type"].isin(["expense", "revenue"]), "expense")
    df["period"] = pd.to_datetime(df["period"], errors="coerce").dt.strftime("%Y-%m")
    valid = df[
        df["category"].notna() & df["category"].ne("")
        & df["period"].notna()
        & df["budgeted"].notna() & df["actual"].notna()
        & df["budgeted"].ge(0) & df["actual"].ge(0)
    ].copy()
    skipped = len(df) - len(valid)
    warnings = []
    if skipped:
        warnings.append(f"{skipped} invalid or blank row(s) skipped.")
    return valid, warnings


def import_budgets(source, bulk_insert) -> tuple[int, int, list]:
    try:
        df = read_tabular(source)
        valid, warnings = normalize_budget_frame(df)
    except (ValueError, pd.errors.ParserError) as exc:
        return 0, 0, [str(exc)]
    rows = [(r.category, r.category_type, r.period, float(r.budgeted), float(r.actual), r.notes)
            for r in valid.itertuples(index=False)]
    inserted = bulk_insert(rows) if rows else 0
    return inserted, len(df) - len(valid), warnings


def generate_excel(sheets):
    wb = Workbook()
    wb.remove(wb.active)
    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    for name, df in sheets:
        ws = wb.create_sheet(name[:31])
        for col, value in enumerate(df.columns, 1):
            cell = ws.cell(row=1, column=col, value=str(value))
            cell.fill = header_fill
            cell.font = Font(color="FFFFFF", bold=True)
        for r_index, row in enumerate(df.itertuples(index=False, name=None), 2):
            for c_index, value in enumerate(row, 1):
                ws.cell(r_index, c_index, value=None if pd.isna(value) else value)
        for column in ws.columns:
            width = min(40, max(len(str(c.value or "")) for c in column) + 2)
            ws.column_dimensions[column[0].column_letter].width = width
    output = BytesIO()
    wb.save(output)
    return output.getvalue()


def generate_pdf(title, tables):
    output = BytesIO()
    doc = SimpleDocTemplate(output, pagesize=A4)
    styles = getSampleStyleSheet()
    elements = [Paragraph(title, styles["Title"]), Spacer(1, 12)]
    for heading, df in tables:
        elements.append(Paragraph(str(heading), styles["Heading2"]))
        data = [list(df.columns)] + [[("" if pd.isna(v) else str(v)) for v in row]
                                      for row in df.itertuples(index=False, name=None)]
        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E78")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
        ]))
        elements.append(table)
        elements.append(Spacer(1, 12))
    doc.build(elements)
    return output.getvalue()
