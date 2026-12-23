"""
Unit tests for QuestionService: schema validation, filtering, and mock assembly.
"""

import sys
import unittest
from pathlib import Path

# Add backend to sys.path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from services.question_service import QuestionService
from config import QUESTIONS_DIR


class TestQuestionService(unittest.TestCase):
    def setUp(self):
        self.service = QuestionService(QUESTIONS_DIR)

    def test_questions_loaded(self):
        self.assertGreater(len(self.service._questions), 0, "Questions should be loaded")

    def test_topics_structure(self):
        topics = self.service.get_topics()
        self.assertGreater(len(topics), 0, "Should have at least one topic")
        topic_names = [t["topic"] for t in topics]
        
        # Verify our newly requested backend bank is included
        self.assertIn("Backend, APIs & Data Systems", topic_names)
        self.assertIn("ML Fundamentals", topic_names)
        self.assertIn("LLMs / RAG / Agents", topic_names)

        for t in topics:
            self.assertIn("topic", t)
            self.assertIn("subtopics", t)
            self.assertIn("difficulties", t)
            self.assertGreater(t["question_count"], 0)

    def test_filter_by_topic(self):
        backend_qs = self.service.get_questions(topic="Backend, APIs & Data Systems")
        self.assertGreater(len(backend_qs), 0)
        for q in backend_qs:
            self.assertEqual(q["topic"], "Backend, APIs & Data Systems")

    def test_filter_by_difficulty(self):
        senior_qs = self.service.get_questions(difficulty="Senior")
        self.assertGreater(len(senior_qs), 0)
        for q in senior_qs:
            self.assertEqual(q["difficulty"], "Senior")

    def test_filter_by_tag(self):
        tag_qs = self.service.get_questions(tag="kv-cache")
        self.assertGreater(len(tag_qs), 0)
        for q in tag_qs:
            self.assertIn("kv-cache", q.get("tags", []))

    def test_search_questions(self):
        results = self.service.get_questions(search="FlashAttention")
        self.assertGreater(len(results), 0)
        self.assertTrue(any("flashattention" in q["question"].lower() for q in results))

    def test_ideal_answer_sanitization(self):
        without_answer = self.service.get_questions(include_answers=False)
        self.assertGreater(len(without_answer), 0)
        for q in without_answer:
            self.assertNotIn("ideal_answer", q)

        with_answer = self.service.get_questions(include_answers=True)
        self.assertGreater(len(with_answer), 0)
        for q in with_answer:
            self.assertIn("ideal_answer", q)

    def test_generate_mock_interview(self):
        playlist = self.service.generate_mock_interview(num_questions=3)
        self.assertEqual(len(playlist), 3)
        # Ensure questions are unique
        ids = [q["id"] for q in playlist]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(q.get("type", "written") != "mcq" for q in playlist))


if __name__ == "__main__":
    unittest.main()
