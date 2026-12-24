"""Tests for explicit storage backend selection."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

import storage.factory as factory
from storage.repositories import SQLiteSessionRepository


class TestStorageFactory(unittest.TestCase):
    def test_default_backend_is_sqlite(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch.object(factory, "STORAGE_BACKEND", "sqlite"):
                repository = factory.create_session_repository(Path(temp_dir) / "corecheck.db")
            self.assertIsInstance(repository, SQLiteSessionRepository)

    def test_invalid_backend_fails_clearly(self):
        with patch.object(factory, "STORAGE_BACKEND", "mysql"):
            with self.assertRaisesRegex(ValueError, "STORAGE_BACKEND"):
                factory.create_session_repository()

    def test_postgres_backend_requires_database_url(self):
        with patch.object(factory, "STORAGE_BACKEND", "postgres"), patch.object(factory, "DATABASE_URL", ""):
            with self.assertRaisesRegex(ValueError, "DATABASE_URL"):
                factory.create_session_repository()


if __name__ == "__main__":
    unittest.main()
