"""Tests for the storage boundary used by session services."""

import sys
import tempfile
import unittest
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from services.session_service import SessionService
from storage.repositories import SQLiteSessionRepository


class TestSQLiteSessionRepository(unittest.TestCase):
    def test_repository_persists_session_data(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            repository = SQLiteSessionRepository(Path(temp_dir) / "corecheck.db")
            repository.upsert_session("repo-test", {"mode": "student"})
            repository.add_message("repo-test", "user", "Explain RAG")

            session = repository.get_session("repo-test")
            self.assertEqual(session["metadata"]["mode"], "student")
            self.assertEqual(session["history"][0]["content"], "Explain RAG")

    def test_session_service_accepts_repository_injection(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            repository = SQLiteSessionRepository(Path(temp_dir) / "corecheck.db")
            service = SessionService(sessions_dir=Path(temp_dir), repository=repository)
            service.add_turn("injected", "Question", "Answer")

            history = service.get_history("injected")
            self.assertEqual(len(history), 2)
            self.assertIs(service.repository, repository)


if __name__ == "__main__":
    unittest.main()
