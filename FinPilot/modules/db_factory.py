"""Central SQLAlchemy database factory for SQLite and PostgreSQL."""
import os
from functools import lru_cache

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine


def normalize_database_url(url: str) -> str:
    url = (url or "").strip()
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


@lru_cache(maxsize=4)
def get_engine(database_url: str = "") -> Engine:
    url = normalize_database_url(database_url or os.getenv("DATABASE_URL", ""))
    if not url:
        raise RuntimeError("DATABASE_URL is not configured.")
    if url.startswith("sqlite"):
        return create_engine(url, connect_args={"check_same_thread": False}, pool_pre_ping=True)
    return create_engine(
        url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
        pool_recycle=1800,
    )


def verify_database_connection(database_url: str = "") -> dict:
    engine = get_engine(database_url)
    with engine.connect() as connection:
        result = connection.execute(text("SELECT 1")).scalar_one()
        dialect = connection.dialect.name
    return {"dialect": dialect, "result": result}
