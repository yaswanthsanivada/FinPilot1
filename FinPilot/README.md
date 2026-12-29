# FinPilot

FinPilot is a deploy-ready, multi-page Streamlit Cost & Management Accounting application. It uses `st.Page` and `st.navigation`, SQLite CRUD, pure CMA formulas, Plotly charts, and in-memory Excel/PDF exports.

## Local setup

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

The SQLite database is persisted at `data/finpilot.db`.

## Tests

```powershell
python -m pytest
# or
python -m unittest discover
```

## Architecture

- `app.py`: Modern Streamlit navigation frame, shared filters, database setup, and theme.
- `pages/`: Overview, cost management, budgeting, profitability, inventory, cash flow,
  financial intelligence, reports, and administration screens.
- `database.py`: SQLite connection factory, idempotent initialization/migrations, parameterized CRUD.
- `modules/costing.py`: Product costing and marginal costing formulas.
- `modules/budgeting.py`: Variance and budget aggregation formulas.
- `modules/io_reports.py`: normalized CSV/XLSX imports and in-memory Excel/PDF exports.
- `modules/profitability.py`: gross, operating, and net profitability calculations.
- `modules/inventory.py`: stock movement validation and inventory valuation.
- `modules/cashflow.py`: operating, investing, financing, and net cash-flow aggregation.
- `modules/intelligence.py`: transparent threshold-based financial anomaly detection.
- `modules/auth.py`: PBKDF2 password hashing and verification.
- `modules/config.py`: currency, defaults, upload types, and schema aliases.

Formula customization belongs in the costing/budgeting modules; currency, defaults, upload types, and import column aliases belong in `modules/config.py`. UI styling can be adjusted in the CSS block in `app.py` and theme tokens in `.streamlit/config.toml`.

## Deployment

SQLite fits a persistent single-instance VM/container or Streamlit Community Cloud deployment better than serverless/ephemeral hosting because SQLite is a local file database and is sensitive to instance replacement and multiple writers. Use a persistent mounted volume for containers/VMs, run one application instance, configure backups, and pin dependencies. Community Cloud persistence can be affected by restarts/redeployments, so use external managed storage if database durability across redeployments is required.

### Streamlit Community Cloud (free)

1. Push this repository to GitHub.
2. Open Streamlit Community Cloud and choose **Create app**.
3. Select this repository and the `main` branch.
4. Set the main file path to `FinPilot/app.py`.
5. Deploy. Streamlit will install `FinPilot/requirements.txt` automatically.

The free tier should be used for demos and single-instance use. SQLite data may be reset when the app restarts or is redeployed; use a managed database for durable production data.

## PostgreSQL

Set `DATABASE_URL` or `FINPILOT_DATABASE_URL` for PostgreSQL-backed deployments.
Streamlit Community Cloud Secrets are supported with a `DATABASE_URL` secret.
See `docs/DATABASE_SETUP.md` for local setup, Alembic, and SQLite-to-PostgreSQL migration.
