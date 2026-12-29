"""Tests for bounded adaptive LangGraph interview routing."""

import sys
import unittest
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from workflows.interview_workflow import AdaptiveInterviewWorkflow


class FakeEvaluator:
    def __init__(self, score, missing=None):
        self.score = score
        self.missing = missing or []

    def evaluate_answer(self, **kwargs):
        return {
            "overall_score": self.score,
            "missing_concepts": self.missing,
            "breakdown": {},
        }


class TestAdaptiveInterviewWorkflow(unittest.TestCase):
    def setUp(self):
        self.questions = [
            {"id": "q1", "question": "Explain caching."},
            {"id": "q2", "question": "Explain queues."},
        ]

    def base_state(self):
        return {
            "session_id": "workflow-test",
            "question_id": "q1",
            "user_answer": "answer",
            "questions": self.questions,
            "current_index": 0,
            "total_questions": 2,
        }

    def test_strong_answer_advances(self):
        result = AdaptiveInterviewWorkflow(FakeEvaluator(8.0)).process_answer(self.base_state())
        self.assertEqual(result["status"], "in_progress")
        self.assertEqual(result["next_index"], 1)
        self.assertEqual(result["next_question"]["id"], "q2")

    def test_weak_answer_advances_and_marks_needs_review(self):
        result = AdaptiveInterviewWorkflow(FakeEvaluator(4.0, ["backpressure"])).process_answer(self.base_state())
        self.assertEqual(result["status"], "in_progress")
        self.assertEqual(result["next_index"], 1)
        self.assertEqual(result["next_question"]["id"], "q2")
        self.assertEqual(result["next_action"], "advance")
        self.assertTrue(result.get("needs_review", False))

    def test_last_question_completes(self):
        state = self.base_state()
        state["current_index"] = 1
        state["question_id"] = "q2"
        result = AdaptiveInterviewWorkflow(FakeEvaluator(8.0)).process_answer(state)
        self.assertEqual(result["status"], "completed")
        self.assertIsNone(result["next_question"])

    def test_successful_third_attempt_is_not_marked_for_review(self):
        state = self.base_state()
        state["attempt_number"] = 3
        result = AdaptiveInterviewWorkflow(FakeEvaluator(8.0)).process_answer(state)
        self.assertEqual(result["next_action"], "advance")
        self.assertFalse(result.get("needs_review", False))


if __name__ == "__main__":
    unittest.main()
