# FinPilot Database Setup

## Local SQLite

The default local database is `FinPilot/data/finpilot.db`.
Set `FINPILOT_DB_PATH` to use an alternate SQLite file.

```powershell
$env:FINPILOT_DB_PATH="C:\data\finpilot.db"
python -m streamlit run FinPilot/app.py
```

## PostgreSQL

Set `DATABASE_URL` or `FINPILOT_DATABASE_URL` to a PostgreSQL URL:

```text
postgresql://USER:PASSWORD@HOST:5432/DATABASE
```

Streamlit Community Cloud users should place the same value in app Secrets under `DATABASE_URL`.
Do not commit credentials.

## Alembic

```powershell
$env:DATABASE_URL="postgresql://..."
python -m alembic upgrade head
```

The initial migration creates the normalized FinPilot schema.

## SQLite migration

Use the migration utility in a controlled maintenance process:

```python
from modules.data_migration import migrate_sqlite_to_destination
from modules.db_factory import get_engine

report = migrate_sqlite_to_destination(
    "FinPilot/data/finpilot.db",
    get_engine("postgresql://..."),
    dry_run=True,
)
print(report)
```

Run with `dry_run=False` only after row counts, financial validation, and foreign-key checks pass.
