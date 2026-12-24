"""Regression tests for the first CoreCheck reliability migration."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from app import create_app
from services.rag_service import RAGService, chunk_markdown


class TestChunkProvenance(unittest.TestCase):
    def test_chunks_include_stable_provenance(self):
        text = "# Guide\n\n## Retrieval\nBM25 and dense retrieval work together.\n"
        chunks = chunk_markdown(text, "guide.md", max_chunk_tokens=100, overlap_tokens=0)

        self.assertGreaterEqual(len(chunks), 1)
        chunk = next(c for c in chunks if c["section"] == "Retrieval")
        self.assertEqual(chunk["document_id"], "guide.md")
        self.assertEqual(chunk["source_file"], "guide.md")
        self.assertEqual(chunk["section_path"], ["Guide", "Retrieval"])
        self.assertEqual(chunk["start_line"], 3)
        self.assertEqual(chunk["end_line"], 4)
        self.assertEqual(len(chunk["content_hash"]), 64)
        self.assertEqual(len(chunk["chunk_id"]), 16)


class TestOfflineRAGStartup(unittest.TestCase):
    def test_startup_does_not_request_missing_embeddings(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            kb_dir = Path(temp_dir)
            (kb_dir / "guide.md").write_text("# Guide\nBM25 retrieval", encoding="utf-8")

            with patch("services.rag_service.RAGService._get_gemini_service") as get_gemini:
                rag = RAGService(kb_dir, build_embeddings_on_startup=False)

            get_gemini.assert_not_called()
            self.assertFalse(rag.get_stats()["dense_retrieval_available"])

    def test_metadata_filters_limit_retrieval(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            kb_dir = Path(temp_dir)
            (kb_dir / "ml_fundamentals.md").write_text(
                "# Optimization\nAdamW decouples weight decay.", encoding="utf-8"
            )
            (kb_dir / "backend_and_data_systems.md").write_text(
                "# Messaging\nKafka uses partitions and consumer groups.", encoding="utf-8"
            )
            rag = RAGService(kb_dir, build_embeddings_on_startup=False)

            results = rag.retrieve(
                "weight decay", metadata_filters={"track": "ml-fundamentals"}
            )
            self.assertGreater(len(results), 0)
            self.assertTrue(all(r["track"] == "ml-fundamentals" for r in results))

            no_results = rag.retrieve(
                "weight decay", metadata_filters={"track": "backend-data-systems"}
            )
            self.assertEqual(no_results, [])

    def test_persistent_pgvector_results_join_bm25(self):
        class FakeGemini:
            def generate_embedding(self, _query):
                return [0.1, 0.2, 0.3]

        class FakeVectorStore:
            def vector_search(self, **kwargs):
                self.filters = kwargs["metadata_filters"]
                return [{
                    "chunk_id": rag.chunks[0]["chunk_id"],
                    "score": 0.99,
                }]

        with tempfile.TemporaryDirectory() as temp_dir:
            kb_dir = Path(temp_dir)
            (kb_dir / "ml_fundamentals.md").write_text(
                "# Optimization\nAdamW decouples weight decay.", encoding="utf-8"
            )
            vector_store = FakeVectorStore()
            rag = RAGService(kb_dir, vector_store=vector_store)
            rag._gemini_service = FakeGemini()
            with patch("services.rag_service.STORAGE_BACKEND", "postgres"):
                results = rag.retrieve(
                    "weight decay", metadata_filters={"track": "ml-fundamentals"}
                )

            self.assertGreater(len(results), 0)
            self.assertIn("pgvector", results[0]["retrieval_method"])
            self.assertEqual(vector_store.filters["track"], "ml-fundamentals")


class TestApplicationFactory(unittest.TestCase):
    def test_factory_creates_isolated_flask_app(self):
        application = create_app({"TESTING": True})
        self.assertTrue(application.config["TESTING"])
        self.assertEqual(application.test_client().get("/health").status_code, 200)

    def test_explain_validates_top_k(self):
        client = create_app({"TESTING": True}).test_client()
        response = client.post("/api/explain", json={"query": "retrieval", "top_k": 0})
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
