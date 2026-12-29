"""Controlled SQLAlchemy operations for PostgreSQL-backed FinPilot."""
from sqlalchemy import text

from modules.db_factory import get_engine


def fetch_all(database_url: str, statement: str, parameters=None):
    with get_engine(database_url).connect() as connection:
        rows = connection.execute(text(statement), parameters or {}).mappings().all()
        return [dict(row) for row in rows]


def fetch_one(database_url: str, statement: str, parameters=None):
    with get_engine(database_url).connect() as connection:
        row = connection.execute(text(statement), parameters or {}).mappings().first()
        return dict(row) if row else None


def execute(database_url: str, statement: str, parameters=None):
    with get_engine(database_url).begin() as connection:
        result = connection.execute(text(statement), parameters or {})
        try:
            return result.scalar_one()
        except Exception:
            return result.rowcount
