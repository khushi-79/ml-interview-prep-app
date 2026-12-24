"""Tests for importing source content into normalized tables."""

import sys
import tempfile
import unittest
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from storage.repositories import SQLiteSessionRepository
from storage.seed import seed_documents, seed_questions


class TestSeedDatabase(unittest.TestCase):
    def test_seed_questions_and_documents_is_repeatable(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            questions_dir = root / "questions"
            knowledge_dir = root / "knowledge"
            questions_dir.mkdir()
            knowledge_dir.mkdir()
            (questions_dir / "questions.json").write_text(
                '[{"id":"q1","topic":"ML","subtopic":"RAG","difficulty":"Mid",'
                '"question":"Explain retrieval.","rubric":{"key_concepts":["BM25"]}}]',
                encoding="utf-8",
            )
            (knowledge_dir / "rag.md").write_text(
                "# Retrieval\n\nBM25 and dense retrieval can be fused.",
                encoding="utf-8",
            )

            repository = SQLiteSessionRepository(root / "db.sqlite")
            self.assertEqual(seed_questions(repository, questions_dir), 1)
            self.assertEqual(seed_documents(repository, knowledge_dir), {"documents": 1, "chunks": 1})
            self.assertEqual(seed_questions(repository, questions_dir), 1)
            self.assertEqual(seed_documents(repository, knowledge_dir), {"documents": 1, "chunks": 1})

            connection = repository.database._get_connection()
            try:
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM questions").fetchone()[0], 1)
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM documents").fetchone()[0], 1)
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM document_chunks").fetchone()[0], 1)
            finally:
                connection.close()


if __name__ == "__main__":
    unittest.main()
