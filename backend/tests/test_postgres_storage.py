"""Offline tests for PostgreSQL configuration and schema assets."""

import sys
import unittest
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from storage.postgres import PostgresStorage
from storage.postgres_repository import PostgresSessionRepository


class TestPostgresStorage(unittest.TestCase):
    def test_missing_database_url_is_clear(self):
        with self.assertRaisesRegex(ValueError, "DATABASE_URL"):
            PostgresStorage("")

    def test_schema_contains_pgvector_and_core_tables(self):
        schema = (backend_dir / "storage" / "postgres_schema.sql").read_text(encoding="utf-8")
        self.assertIn("CREATE EXTENSION IF NOT EXISTS vector", schema)
        self.assertIn("embedding vector(3072)", schema)
        self.assertIn("CREATE TABLE IF NOT EXISTS question_attempts", schema)
        self.assertIn("CREATE INDEX IF NOT EXISTS idx_chunk_embeddings_hnsw", schema)
        self.assertIn("embedding::halfvec(3072)", schema)
        self.assertIn("halfvec_cosine_ops", schema)

    def test_postgres_repository_requires_database_url(self):
        with self.assertRaisesRegex(ValueError, "DATABASE_URL"):
            PostgresSessionRepository("")


if __name__ == "__main__":
    unittest.main()
