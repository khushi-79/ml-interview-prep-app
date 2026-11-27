"""
Integration tests for Flask API endpoints.
"""

import sys
import json
import unittest
from pathlib import Path

# Add backend to sys.path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from app import app


class TestAPIEndpoints(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_health(self):
        res = self.client.get("/health")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["status"], "ok")
        self.assertIn("embedding_model", data)
        self.assertGreater(data["total_questions"], 0)

    def test_topics_endpoint(self):
        res = self.client.get("/api/topics")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertIn("topics", data)
        topics = [t["topic"] for t in data["topics"]]
        self.assertIn("Backend, APIs & Data Systems", topics)

    def test_questions_endpoint(self):
        res = self.client.get("/api/questions?difficulty=Senior")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertIn("questions", data)
        self.assertGreater(data["count"], 0)

    def test_single_question_endpoint(self):
        res = self.client.get("/api/questions/ml-fund-01")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertIn("question", data)
        self.assertEqual(data["question"]["id"], "ml-fund-01")

    def test_random_question_endpoint(self):
        res = self.client.get("/api/questions/random")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertIn("question", data)

    def test_mock_interview_endpoints(self):
        session_id = "test_mock_api_session"

        # Start mock
        start_res = self.client.post(
            "/api/mock/start",
            json={"session_id": session_id, "num_questions": 2}
        )
        self.assertEqual(start_res.status_code, 200)
        data = start_res.get_json()
        self.assertIn("mock_interview", data)
        mock = data["mock_interview"]
        self.assertEqual(mock["status"], "in_progress")
        first_q_id = mock["questions"][0]["id"]

        # Get state
        state_res = self.client.get(f"/api/mock/{session_id}")
        self.assertEqual(state_res.status_code, 200)

        # Answer question
        ans_res = self.client.post(
            "/api/mock/answer",
            json={
                "session_id": session_id,
                "question_id": first_q_id,
                "user_answer": "This is a detailed technical answer."
            }
        )
        self.assertEqual(ans_res.status_code, 200)
        ans_data = ans_res.get_json()
        self.assertEqual(len(ans_data["mock_interview"]["submissions"]), 1)

    def test_chat_greeting(self):
        # Greetings return immediate response via SSE
        res = self.client.post(
            "/chat",
            json={"message": "hello", "session_id": "greeting_test"}
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn("text/event-stream", res.content_type)
        output = res.get_data(as_text=True)
        self.assertIn("Ready for your ML & Backend interview prep", output)
        self.assertIn("[DONE]", output)

    def test_mock_report_endpoint_and_score_rank(self):
        session_id = "test_report_session"
        # Start mock
        self.client.post("/api/mock/start", json={"session_id": session_id, "num_questions": 1})
        # Answer question
        self.client.post("/api/mock/answer", json={
            "session_id": session_id,
            "question_id": "backend-api-01",
            "user_answer": "In Python async event loops, we decouple async I/O from compute and use connection pooling and rate limiting."
        })
        # Request report (without email configured, should return markdown and safe fallback message)
        res = self.client.post("/api/mock/report", json={"session_id": session_id, "email": "candidate@example.com"})
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data["success"])
        self.assertIn("score_rank", data)
        self.assertIn("rank_tier", data)
        self.assertIn("report_markdown", data)
        self.assertIn("CoreCheck", data["report_markdown"])
        self.assertIn("email_sent", data)


if __name__ == "__main__":
    unittest.main()
