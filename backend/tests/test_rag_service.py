"""
Unit & integration tests for RAGService: chunking, BM25 indexing,
RRF rank fusion, citation formatting, and API endpoints.
"""

import sys
import unittest
from pathlib import Path

# Add backend to sys.path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from services.rag_service import (
    RAGService,
    chunk_markdown,
    BM25Index,
    reciprocal_rank_fusion,
    _cosine_similarity,
    _estimate_tokens,
    _tokenize,
)
from config import KNOWLEDGE_BASE_DIR
from app import app


class TestRAGService(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rag = RAGService(KNOWLEDGE_BASE_DIR)

    def test_knowledge_base_ingested(self):
        self.assertGreater(len(self.rag.chunks), 0, "Chunks should be extracted from knowledge base")
        stats = self.rag.get_stats()
        self.assertGreater(stats["total_chunks"], 0)
        self.assertEqual(stats["total_documents"], 5)
        self.assertIn("ml_fundamentals.md", stats["source_files"])
        self.assertIn("transformers_attention.md", stats["source_files"])
        self.assertIn("llm_inference_and_rag.md", stats["source_files"])
        self.assertIn("ml_system_design.md", stats["source_files"])
        self.assertIn("backend_and_data_systems.md", stats["source_files"])

    def test_chunk_markdown_structure(self):
        sample_md = """# Main Title

## Section 1
This is the first paragraph about AdamW and optimization.

```python
# Code block that should not be split
def adamw_step(w, grad, lr, decay):
    return w - lr * grad - lr * decay * w
```

## Section 2
Here is information about FlashAttention and GPU memory hierarchy.
"""
        chunks = chunk_markdown(sample_md, "test_doc.md", max_chunk_tokens=50)
        self.assertGreater(len(chunks), 0)
        for c in chunks:
            self.assertIn("chunk_id", c)
            self.assertIn("text", c)
            self.assertEqual(c["source_file"], "test_doc.md")
            self.assertIn("section", c)
            self.assertGreater(c["token_estimate"], 0)

    def test_bm25_retrieval_relevance(self):
        # Query specific to FlashAttention
        results = self.rag.retrieve("FlashAttention SRAM HBM memory bandwidth", top_k=3)
        self.assertGreater(len(results), 0)
        top_result = results[0]
        self.assertIn("transformers_attention.md", top_result["source_file"])
        self.assertIn("FlashAttention", top_result["text"])

        # Query specific to AdamW weight decay
        adam_results = self.rag.retrieve("AdamW decoupled weight decay L2 regularization", top_k=3)
        self.assertGreater(len(adam_results), 0)
        self.assertIn("ml_fundamentals.md", adam_results[0]["source_file"])

        # Query specific to Kafka idempotency
        kafka_results = self.rag.retrieve("Kafka consumer idempotency unique constraint outbox pattern", top_k=3)
        self.assertGreater(len(kafka_results), 0)
        self.assertIn("backend_and_data_systems.md", kafka_results[0]["source_file"])

    def test_reciprocal_rank_fusion(self):
        rankings = [
            [(0, 0.9), (1, 0.8), (2, 0.7)],
            [(1, 15.0), (0, 12.0), (3, 8.0)],
        ]
        fused = reciprocal_rank_fusion(rankings, k=60)
        self.assertGreater(len(fused), 0)
        # Doc 0 and Doc 1 appear in both rankings, so their RRF scores should be highest
        top_doc_ids = [doc_idx for doc_idx, _ in fused[:2]]
        self.assertIn(0, top_doc_ids)
        self.assertIn(1, top_doc_ids)

    def test_cosine_similarity(self):
        v1 = [1.0, 0.0, 0.0]
        v2 = [1.0, 0.0, 0.0]
        v3 = [0.0, 1.0, 0.0]
        self.assertAlmostEqual(_cosine_similarity(v1, v2), 1.0, places=4)
        self.assertAlmostEqual(_cosine_similarity(v1, v3), 0.0, places=4)
        self.assertEqual(_cosine_similarity([], []), 0.0)

    def test_grounded_context_citations(self):
        grounded = self.rag.get_grounded_context("KV cache memory bottleneck and Grouped-Query Attention", top_k=3)
        self.assertIn("context", grounded)
        self.assertIn("citations", grounded)
        self.assertGreater(len(grounded["citations"]), 0)

        first_cite = grounded["citations"][0]
        self.assertIn("ref_number", first_cite)
        self.assertIn("source_file", first_cite)
        self.assertIn("section", first_cite)
        self.assertIn("snippet", first_cite)
        self.assertIn("[Ref 1:", grounded["context"])


class TestRAGAPIEndpoints(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_api_explain_endpoint(self):
        res = self.client.post(
            "/api/explain",
            json={"query": "Explain how PagedAttention reduces memory fragmentation in vLLM"}
        )
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertIn("query", data)
        self.assertIn("context", data)
        self.assertIn("citations", data)
        self.assertGreater(len(data["citations"]), 0)
        self.assertIn("llm_inference_and_rag.md", [c["source_file"] for c in data["citations"]])

    def test_api_explain_empty_query(self):
        res = self.client.post("/api/explain", json={"query": ""})
        self.assertEqual(res.status_code, 400)

    def test_api_rag_stats(self):
        res = self.client.get("/api/rag/stats")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertIn("total_chunks", data)
        self.assertIn("total_documents", data)
        self.assertEqual(data["total_documents"], 5)


if __name__ == "__main__":
    unittest.main()
