# FinPilot

FinPilot is a deploy-ready Streamlit Cost & Management Accounting application. It separates the UI (`app.py`) from SQLite CRUD (`database.py`), pure CMA formulas (`modules/`), configuration, and import/report utilities.

## Local setup

```powershell
python -m pip install -r requirements.txt
streamlit run app.py
```

The SQLite database is persisted at `data/finpilot.db`.

## Tests

```powershell
python -m pytest
# or
python -m unittest discover
```

## Architecture

- `app.py`: Streamlit navigation, KPI cards, charts, forms, and downloads only.
- `database.py`: SQLite connection factory, idempotent initialization/migrations, parameterized CRUD.
- `modules/costing.py`: Product costing and marginal costing formulas.
- `modules/budgeting.py`: Variance and budget aggregation formulas.
- `modules/io_reports.py`: normalized CSV/XLSX imports and in-memory Excel/PDF exports.
- `modules/config.py`: currency, defaults, upload types, and schema aliases.

Formula customization belongs in the costing/budgeting modules; currency, defaults, upload types, and import column aliases belong in `modules/config.py`. UI styling can be adjusted in the CSS block in `app.py` and theme tokens in `.streamlit/config.toml`.

## Deployment

SQLite fits a persistent single-instance VM/container or Streamlit Community Cloud deployment better than serverless/ephemeral hosting because SQLite is a local file database and is sensitive to instance replacement and multiple writers. Use a persistent mounted volume for containers/VMs, run one application instance, configure backups, and pin dependencies. Community Cloud persistence can be affected by restarts/redeployments, so use external managed storage if database durability across redeployments is required.
