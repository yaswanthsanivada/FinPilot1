import pandas as pd

from modules.io_reports import normalize_budget_frame


def test_normalize_budget_frame_skips_bad_rows():
    df = pd.DataFrame({
        "Cost Category": ["Materials", "", "Labor"],
        "Month": ["2026-01", "2026-01", "bad"],
        "Budget": [100, 50, -1],
        "Actual": [90, "bad", 2],
    })
    valid, warnings = normalize_budget_frame(df)
    assert len(valid) == 1
    assert warnings


def test_normalize_budget_frame_accepts_aliases():
    df = pd.DataFrame({"category": ["Admin"], "period": ["2026-12"], "planned_amount": [100], "actual": [80]})
    valid, warnings = normalize_budget_frame(df)
    assert len(valid) == 1
    assert not warnings
