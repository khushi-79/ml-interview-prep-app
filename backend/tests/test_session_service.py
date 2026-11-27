"""
Unit tests for SessionService: session scoping, history isolation, and mock interview state.
"""

import sys
import unittest
import tempfile
import shutil
from pathlib import Path

# Add backend to sys.path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from services.session_service import SessionService


class TestSessionService(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.service = SessionService(sessions_dir=Path(self.test_dir))

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_session_isolation(self):
        session_a = "user_alpha_123"
        session_b = "user_beta_456"

        self.service.add_turn(session_a, "What is AdamW?", "AdamW decouples weight decay.")
        self.service.add_turn(session_b, "What is GQA?", "GQA groups query heads.")

        hist_a = self.service.get_history(session_a)
        hist_b = self.service.get_history(session_b)

        self.assertEqual(len(hist_a), 2)
        self.assertEqual(len(hist_b), 2)
        self.assertEqual(hist_a[0]["content"], "What is AdamW?")
        self.assertEqual(hist_b[0]["content"], "What is GQA?")

    def test_clear_history_scoped(self):
        session_a = "session_a"
        session_b = "session_b"

        self.service.add_turn(session_a, "Msg A", "Resp A")
        self.service.add_turn(session_b, "Msg B", "Resp B")

        self.service.clear_history(session_a)

        self.assertEqual(len(self.service.get_history(session_a)), 0)
        self.assertEqual(len(self.service.get_history(session_b)), 2)

    def test_mock_interview_flow(self):
        session_id = "mock_test_session"
        sample_questions = [
            {"id": "q1", "question": "Question 1", "rubric": {}},
            {"id": "q2", "question": "Question 2", "rubric": {}},
        ]

        mock_state = self.service.start_mock_interview(session_id, sample_questions)
        self.assertEqual(mock_state["status"], "in_progress")
        self.assertEqual(mock_state["current_index"], 0)
        self.assertEqual(mock_state["total_questions"], 2)

        # Answer Q1
        updated = self.service.record_mock_answer(session_id, "q1", "My answer to Q1")
        self.assertEqual(updated["current_index"], 1)
        self.assertEqual(updated["status"], "in_progress")
        self.assertEqual(len(updated["submissions"]), 1)

        # Answer Q2 (Final)
        final_state = self.service.record_mock_answer(session_id, "q2", "My answer to Q2")
        self.assertEqual(final_state["status"], "completed")
        self.assertIsNotNone(final_state["completed_at"])
        self.assertEqual(len(final_state["submissions"]), 2)


if __name__ == "__main__":
    unittest.main()
