import pytest

from modules.db_factory import normalize_database_url, verify_database_connection


def test_postgres_url_normalization():
    assert normalize_database_url("postgres://user:pass@host/db").startswith(
        "postgresql+psycopg://"
    )
    assert normalize_database_url("postgresql://user:pass@host/db").startswith(
        "postgresql+psycopg://"
    )


def test_sqlite_engine_connection(tmp_path):
    result = verify_database_connection(
        f"sqlite:///{tmp_path / 'factory.db'}"
    )
    assert result == {"dialect": "sqlite", "result": 1}


@pytest.mark.skipif(
    not __import__("os").getenv("TEST_POSTGRES_URL"),
    reason="TEST_POSTGRES_URL is not configured",
)
def test_postgres_connectivity_when_configured():
    result = verify_database_connection(__import__("os").getenv("TEST_POSTGRES_URL"))
    assert result["dialect"] == "postgresql"
