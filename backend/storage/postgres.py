"""Lazy PostgreSQL + pgvector connection support."""

from pathlib import Path
from typing import Optional

from config import DATABASE_URL


class PostgresStorage:
    """Connection and schema adapter used by the future production backend.

    Connections are created only when explicitly requested; importing the app
    remains safe when PostgreSQL is not configured.
    """

    def __init__(self, database_url: Optional[str] = None):
        self.database_url = database_url or DATABASE_URL
        if not self.database_url:
            raise ValueError("DATABASE_URL is required for PostgreSQL storage")

    def connect(self):
        try:
            import psycopg
            from psycopg.rows import dict_row
        except ImportError as exc:
            raise RuntimeError("Install psycopg[binary,pool] to use PostgreSQL storage") from exc
        return psycopg.connect(self.database_url, row_factory=dict_row)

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
