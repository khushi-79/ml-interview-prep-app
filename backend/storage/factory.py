"""Select a storage adapter from explicit application configuration."""

from pathlib import Path
from typing import Optional

from config import DATABASE_URL, STORAGE_BACKEND
from storage.repositories import SQLiteSessionRepository


def create_session_repository(db_path: Optional[Path] = None):
    if STORAGE_BACKEND not in {"sqlite", "postgres"}:
        raise ValueError("STORAGE_BACKEND must be either 'sqlite' or 'postgres'")
    if STORAGE_BACKEND == "postgres":
        from storage.postgres_repository import PostgresSessionRepository
        return PostgresSessionRepository(DATABASE_URL)
    return SQLiteSessionRepository(db_path=db_path)
