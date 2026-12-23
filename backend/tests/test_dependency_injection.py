"""Tests proving evaluation can run without a real Gemini network call."""

import sys
import unittest
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))
sys.path.insert(0, str(backend_dir / "tests"))

from services.evaluation_service import EvaluationService
from services.question_service import QuestionService
from services.rag_service import RAGService
from fakes import FakeGeminiService


class TestEvaluationDependencyInjection(unittest.TestCase):
    def test_evaluation_uses_injected_gemini_provider(self):
        fake_gemini = FakeGeminiService()
        evaluator = EvaluationService(
            gemini=fake_gemini,
            questions=QuestionService(),
            rag=RAGService(build_embeddings_on_startup=False),
        )

        result = evaluator.evaluate_answer(
            "ml-fund-01",
            "AdamW decouples weight decay from the adaptive gradient update."
        )

        self.assertEqual(result["overall_score"], 8.0)
        self.assertEqual(len(fake_gemini.calls), 1)


if __name__ == "__main__":
    unittest.main()
