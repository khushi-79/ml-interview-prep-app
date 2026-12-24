"""Schema contract tests for the normalized learning/RAG tables."""

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from services.db_service import DatabaseService


class TestNormalizedSchema(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db = DatabaseService(Path(self.temp_dir.name) / "schema.db")

    def tearDown(self):
        self.temp_dir.cleanup()

    def table_names(self):
        connection = sqlite3.connect(self.db.db_path)
        try:
            rows = connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
            return {row[0] for row in rows}
        finally:
            connection.close()

    def test_normalized_tables_exist(self):
        tables = self.table_names()
        self.assertTrue({
            "users", "user_sessions", "questions", "interview_attempts",
            "question_attempts", "hints", "student_progress", "documents",
            "document_chunks", "chunk_embeddings", "schema_migrations",
        }.issubset(tables))

    def test_numeric_columns_have_numeric_affinity(self):
        connection = sqlite3.connect(self.db.db_path)
        try:
            columns = {
                row[1]: row[2]
                for row in connection.execute("PRAGMA table_info(question_attempts)")
            }
            self.assertEqual(columns["attempt_number"], "INTEGER")
            self.assertEqual(columns["overall_score"], "REAL")
            self.assertEqual(columns["needs_review"], "INTEGER")
        finally:
            connection.close()

    def test_foreign_keys_are_declared(self):
        connection = sqlite3.connect(self.db.db_path)
        try:
            foreign_keys = connection.execute(
                "PRAGMA foreign_key_list(question_attempts)"
            ).fetchall()
            referenced_tables = {row[2] for row in foreign_keys}
            self.assertIn("interview_attempts", referenced_tables)
            self.assertIn("questions", referenced_tables)
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main()
