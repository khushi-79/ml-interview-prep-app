"""Tests for bounded mock-interview attempts, hints, and review marking."""

import sys
import tempfile
import unittest
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from services.session_service import SessionService


class TestMockLearningLoop(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.service = SessionService(sessions_dir=Path(self.temp_dir.name))
        self.questions = [{
            "id": "q1",
            "question": "Explain backpressure.",
            "rubric": {"key_concepts": ["bounded queues", "load shedding", "recovery"]},
        }, {
            "id": "q2",
            "question": "Explain retries.",
            "rubric": {"key_concepts": ["backoff"]},
        }]
        self.service.start_mock_interview("learning-test", self.questions)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_hints_are_bounded_and_persisted(self):
        for expected in (1, 2, 3):
            hint = self.service.record_mock_hint("learning-test", "q1")
            self.assertEqual(hint["hint_number"], expected)
        with self.assertRaises(ValueError):
            self.service.record_mock_hint("learning-test", "q1")

    def test_third_attempt_marks_question_for_review_and_advances(self):
        for attempt in (1, 2):
            state = self.service.record_mock_answer(
                "learning-test", "q1", f"answer {attempt}",
                evaluation={"overall_score": 3.0},
                stay_on_question=True,
            )
            self.assertEqual(state["current_index"], 0)

        state = self.service.record_mock_answer(
            "learning-test", "q1", "answer 3",
            evaluation={"overall_score": 3.0},
            needs_review=True,
        )
        self.assertEqual(state["current_index"], 1)
        self.assertIn("q1", state["needs_review_questions"])
        self.assertEqual(state["submissions"][-1]["attempt_number"], 3)
        self.assertTrue(state["submissions"][-1]["needs_review"])

    def test_runtime_events_are_written_to_normalized_tables(self):
        self.service.record_mock_hint("learning-test", "q1")
        self.service.record_mock_answer(
            "learning-test", "q1", "answer",
            evaluation={"overall_score": 7.5},
        )
        connection = self.service.db.database._get_connection()
        try:
            counts = {
                table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                for table in ("questions", "interview_attempts", "question_attempts", "hints", "student_progress")
            }
        finally:
            connection.close()

        self.assertEqual(counts["questions"], 1)
        self.assertEqual(counts["interview_attempts"], 1)
        self.assertEqual(counts["question_attempts"], 1)
        self.assertEqual(counts["hints"], 1)
        self.assertEqual(counts["student_progress"], 1)


if __name__ == "__main__":
    unittest.main()
