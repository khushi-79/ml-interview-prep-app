"""
Unit and integration tests for EvaluationService and evaluation endpoints.
"""

import sys
import unittest
from pathlib import Path

# Add backend to sys.path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from services.evaluation_service import evaluation_service
from services.session_service import session_service
from app import app


class TestEvaluationService(unittest.TestCase):
    def test_evaluate_answer_schema(self):
        sample_answer = """
        In standard Adam, adding L2 regularization directly to the loss causes the penalty to pass into the first and second moment estimates m_t and v_t. Because the adaptive step scales by 1 / sqrt(v_t), weights with large or frequent gradients experience reduced weight decay, while infrequent weights receive amplified decay.
        AdamW decouples weight decay by subtracting lambda * w directly from the parameter update after the gradient step, ensuring uniform regularization independent of gradient magnitudes.
        Trade-offs include needing different hyperparameter scales (0.01 to 0.1 for AdamW vs 1e-4 for Adam) and improved generalization on deep Transformers.
        """
        scorecard = evaluation_service.evaluate_answer("ml-fund-01", sample_answer)

        self.assertIn("overall_score", scorecard)
        self.assertIsInstance(scorecard["overall_score"], (int, float))
        self.assertGreaterEqual(scorecard["overall_score"], 0.0)
        self.assertLessEqual(scorecard["overall_score"], 10.0)

        self.assertIn("breakdown", scorecard)
        bd = scorecard["breakdown"]
        self.assertIn("technical_accuracy", bd)
        self.assertIn("key_concepts_coverage", bd)
        self.assertIn("tradeoffs_and_edge_cases", bd)
        self.assertIn("communication_clarity", bd)

        self.assertIn("verdict", scorecard)
        self.assertIn("strengths", scorecard)
        self.assertIsInstance(scorecard["strengths"], list)
        self.assertIn("missing_concepts", scorecard)
        self.assertIn("misconceptions_or_errors", scorecard)
        self.assertIn("follow_up_question", scorecard)
        self.assertIn("model_exemplar_answer", scorecard)
        self.assertIn("grounded_references", scorecard)

    def test_high_quality_answer_passes(self):
        strong_answer = """
        KV cache in autoregressive decoding caches Keys and Values for past tokens to prevent O(N^2) redundant projections at each generation step.
        Queries are not cached because at step t, we only compute attention using the current token's query Q_t against historical K and V; past queries are never reused.
        Memory formula scales with 2 * layers * heads * dim * seq_len * batch_size.
        Grouped-Query Attention (GQA) mitigates this by having multiple query heads share a single key-value head, reducing memory bandwidth by 4x to 8x.
        PagedAttention eliminates fragmentation by allocating KV memory in non-contiguous pages like OS virtual memory.
        """
        scorecard = evaluation_service.evaluate_answer("llm-rag-01", strong_answer)
        self.assertGreaterEqual(scorecard["overall_score"], 7.5)
        self.assertIn("Pass", scorecard["verdict"])

    def test_low_quality_answer_fails(self):
        weak_answer = "I don't know much, maybe it caches stuff to make it faster."
        scorecard = evaluation_service.evaluate_answer("llm-rag-01", weak_answer)
        self.assertLess(scorecard["overall_score"], 7.0)

    def test_empty_answer_raises_error(self):
        with self.assertRaises(ValueError):
            evaluation_service.evaluate_answer("ml-fund-01", "   ")

    def test_invalid_question_id_raises_error(self):
        with self.assertRaises(ValueError):
            evaluation_service.evaluate_answer("non-existent-id-xyz", "Some answer")


class TestEvaluationEndpoints(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_api_evaluate_endpoint(self):
        res = self.client.post(
            "/api/evaluate",
            json={
                "question_id": "backend-api-01",
                "user_answer": "Use asyncio event loops for I/O multiplexing, connection pooling with Redis and PostgreSQL, Token Bucket rate limiting, and bounded worker queues with circuit breakers to shed load under 10k QPS."
            }
        )
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertIn("evaluation", data)
        self.assertIn("overall_score", data["evaluation"])
        self.assertIn("verdict", data["evaluation"])

    def test_api_evaluate_missing_params(self):
        res = self.client.post("/api/evaluate", json={"question_id": "ml-fund-01"})
        self.assertEqual(res.status_code, 400)

        res2 = self.client.post("/api/evaluate", json={"user_answer": "answer without question_id"})
        self.assertEqual(res2.status_code, 400)

    def test_mock_interview_scoring_and_report(self):
        session_id = "test_mock_eval_session"

        # Start 2-question mock
        start_res = self.client.post(
            "/api/mock/start",
            json={"session_id": session_id, "num_questions": 2}
        )
        self.assertEqual(start_res.status_code, 200)
        mock = start_res.get_json()["mock_interview"]
        q1_id = mock["questions"][0]["id"]
        q2_id = mock["questions"][1]["id"]

        # Submit Q1 with evaluation
        sub1 = self.client.post(
            "/api/mock/answer",
            json={
                "session_id": session_id,
                "question_id": q1_id,
                "user_answer": "LayerNorm normalizes across the feature dimension for each token independently, making it invariant to batch sizes and padding, unlike BatchNorm. Pre-LN keeps residual gradients unscaled."
            }
        )
        self.assertEqual(sub1.status_code, 200)
        data1 = sub1.get_json()
        self.assertIn("evaluation", data1)
        self.assertIsNotNone(data1["evaluation"])
        self.assertEqual(data1["mock_interview"]["status"], "in_progress")

        # Submit Q2 (Final Question)
        sub2 = self.client.post(
            "/api/mock/answer",
            json={
                "session_id": session_id,
                "question_id": q2_id,
                "user_answer": "FlashAttention uses on-chip SRAM tiling and online softmax to compute exact attention without writing the N x N matrix to HBM."
            }
        )
        self.assertEqual(sub2.status_code, 200)
        data2 = sub2.get_json()
        mock_final = data2["mock_interview"]
        self.assertEqual(mock_final["status"], "completed")
        self.assertIn("summary", mock_final)
        self.assertIn("average_score", mock_final["summary"])
        self.assertIn("verdict", mock_final["summary"])
        self.assertEqual(mock_final["summary"]["total_answered"], 2)


if __name__ == "__main__":
    unittest.main()
