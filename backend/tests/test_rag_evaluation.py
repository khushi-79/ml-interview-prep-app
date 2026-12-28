"""Tests for deterministic RAG retrieval metrics."""

import sys
import unittest
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from services.rag_evaluation import evaluate_retriever


class TestRAGEvaluation(unittest.TestCase):
    def test_metrics_for_ranked_results(self):
        cases = [
            {"id": "first", "query": "one", "expected_sources": ["guide.md"]},
            {"id": "second", "query": "two", "expected_sources": ["guide.md"]},
            {"id": "miss", "query": "three", "expected_sources": ["missing.md"]},
        ]
        rankings = {
            "one": [{"source_file": "guide.md", "chunk_id": "a"}],
            "two": [
                {"source_file": "other.md", "chunk_id": "b"},
                {"source_file": "guide.md", "chunk_id": "c"},
            ],
            "three": [{"source_file": "other.md", "chunk_id": "d"}],
        }

        metrics = evaluate_retriever(cases, lambda query, _k: rankings[query], top_k=3)

        self.assertEqual(metrics["queries"], 3)
        self.assertAlmostEqual(metrics["hit_rate"], 2 / 3, places=5)
        self.assertAlmostEqual(metrics["mrr"], (1.0 + 0.5) / 3, places=5)
        self.assertGreater(metrics["ndcg"], 0.0)
        self.assertEqual(metrics["per_query"][1]["first_relevant_rank"], 2)

    def test_invalid_top_k_fails(self):
        with self.assertRaises(ValueError):
            evaluate_retriever([], lambda _q, _k: [], top_k=0)


if __name__ == "__main__":
    unittest.main()
