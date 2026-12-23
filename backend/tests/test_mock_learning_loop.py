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


if __name__ == "__main__":
    unittest.main()
