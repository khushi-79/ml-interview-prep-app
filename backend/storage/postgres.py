"""Lazy PostgreSQL + pgvector connection support."""

from pathlib import Path
from typing import Optional

from config import DATABASE_URL, POSTGRES_POOL_MAX_SIZE, POSTGRES_POOL_MIN_SIZE


class PostgresStorage:
    """Connection and schema adapter used by the future production backend.

    Connections are created only when explicitly requested; importing the app
    remains safe when PostgreSQL is not configured.
    """

    def __init__(self, database_url: Optional[str] = None):
        # ``None`` means use application configuration; an explicit empty
        # string must remain empty so missing credentials fail clearly.
        self.database_url = DATABASE_URL if database_url is None else database_url
        if not self.database_url:
            raise ValueError("DATABASE_URL is required for PostgreSQL storage")
        self._pool = None

    def connect(self):
        try:
            from psycopg.rows import dict_row
            from psycopg_pool import ConnectionPool
        except ImportError as exc:
            raise RuntimeError("Install psycopg[binary,pool] to use PostgreSQL storage") from exc
        if self._pool is None:
            self._pool = ConnectionPool(
                conninfo=self.database_url,
                kwargs={"row_factory": dict_row},
                min_size=POSTGRES_POOL_MIN_SIZE,
                max_size=POSTGRES_POOL_MAX_SIZE,
                open=False,
            )
            self._pool.open()
        return self._pool.connection()

    def close(self) -> None:
        """Close pooled connections during application shutdown or tests."""
        if self._pool is not None:
            self._pool.close()
            self._pool = None

    def check_connection(self) -> bool:
        with self.connect() as connection:
            connection.execute("SELECT 1")
        return True

    def initialize_schema(self, schema_path: Optional[Path] = None) -> None:
        path = schema_path or Path(__file__).with_name("postgres_schema.sql")
        sql = path.read_text(encoding="utf-8")
        with self.connect() as connection:
            connection.execute(sql)
            connection.commit()
