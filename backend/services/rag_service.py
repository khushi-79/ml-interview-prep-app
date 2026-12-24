"""
RAG Service: Ingestion, chunking, embedding, hybrid retrieval (dense + BM25),
and grounded citation for the ML & Backend Interview Prep App.

Supports:
  - Header-aware markdown chunking preserving code blocks and section metadata
  - Dense retrieval via Gemini embeddings (gemini-embedding-001) with local disk cache
  - BM25 sparse/lexical retrieval as primary offline fallback
  - Reciprocal Rank Fusion (RRF) hybrid scoring
  - Grounded snippets with source file and section citations
"""

import json
import hashlib
import math
import os
import re
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any

from config import (
    KNOWLEDGE_BASE_DIR,
    GEMINI_EMBEDDING_MODEL,
    DATA_DIR,
    RAG_BUILD_EMBEDDINGS_ON_STARTUP,
    RAG_EMBEDDING_CACHE_SCHEMA_VERSION,
    STORAGE_BACKEND,
    DATABASE_URL,
)


# ── CHUNKING ──────────────────────────────────────────────────

def chunk_markdown(
    text: str,
    source_file: str,
    max_chunk_tokens: int = 400,
    overlap_tokens: int = 50
) -> List[Dict[str, Any]]:
    """
    Split markdown into chunks that preserve:
      - Section headings (used as metadata)
      - Code blocks (never split mid-block)
      - Approximate token budget (word-count proxy)
    
    Returns list of chunk dicts:
      { "chunk_id", "text", "source_file", "section", "start_line", "token_estimate" }
    """
    lines = text.split("\n")
    chunks: List[Dict[str, Any]] = []
    
    current_section = "Introduction"
    section_stack: List[str] = []
    current_lines: List[str] = []
    current_tokens = 0
    start_line = 1
    in_code_block = False

    def flush_chunk():
        nonlocal current_lines, current_tokens, start_line
        if not current_lines:
            return
        chunk_text = "\n".join(current_lines).strip()
        if not chunk_text:
            current_lines = []
            current_tokens = 0
            return
        
        effective_lines = list(current_lines)
        while effective_lines and not effective_lines[-1].strip():
            effective_lines.pop()
        end_line = start_line + max(len(effective_lines), 1) - 1
        content_hash = hashlib.sha256(chunk_text.encode("utf-8")).hexdigest()
        chunk_id = hashlib.sha256(
            f"{source_file}:{start_line}:{end_line}:{content_hash}".encode()
        ).hexdigest()[:16]

        chunks.append({
            "chunk_id": chunk_id,
            "document_id": source_file,
            "text": chunk_text,
            "source_file": source_file,
            "section": current_section,
            "section_path": list(section_stack) or [current_section],
            "start_line": start_line,
            "end_line": end_line,
            "content_hash": content_hash,
            "token_estimate": _estimate_tokens(chunk_text),
        })
        
        # Keep overlap: last N tokens worth of lines
        if overlap_tokens > 0 and len(current_lines) > 2:
            overlap_text = ""
            overlap_lines = []
            for ln in reversed(current_lines):
                overlap_text = ln + "\n" + overlap_text
                overlap_lines.insert(0, ln)
                if _estimate_tokens(overlap_text) >= overlap_tokens:
                    break
            current_lines = overlap_lines
            current_tokens = _estimate_tokens("\n".join(current_lines))
            start_line = max(1, start_line + len(current_lines))
        else:
            current_lines = []
            current_tokens = 0

    for i, line in enumerate(lines, start=1):
        # Track code blocks to avoid splitting inside them
        if line.strip().startswith("```"):
            in_code_block = not in_code_block

        # Detect section headers
        heading_match = re.match(r"^(#{1,3})\s+(.+)", line)
        if heading_match and not in_code_block:
            # Flush current chunk before starting a new section
            flush_chunk()
            level = len(heading_match.group(1))
            heading = heading_match.group(2).strip()
            section_stack = section_stack[:level - 1]
            section_stack.append(heading)
            current_section = heading
            start_line = i

        line_tokens = _estimate_tokens(line)
        
        # If adding this line exceeds budget and we're not mid-code-block, flush
        if (current_tokens + line_tokens > max_chunk_tokens
                and not in_code_block
                and current_lines):
            flush_chunk()
            if not current_lines:
                start_line = i

        current_lines.append(line)
        current_tokens += line_tokens

    # Flush remaining
    flush_chunk()

    return chunks


def _estimate_tokens(text: str) -> int:
    """Rough token count estimate (words * 1.3)."""
    return max(1, int(len(text.split()) * 1.3))


# ── BM25 SPARSE RETRIEVAL ────────────────────────────────────

class BM25Index:
    """
    Simple in-memory BM25 index for lexical keyword matching.
    Used as the primary offline/fallback retriever and as the sparse
    component in hybrid retrieval.
    """

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.docs: List[Dict[str, Any]] = []
        self.doc_term_freqs: List[Counter] = []
        self.doc_lengths: List[int] = []
        self.avg_dl: float = 0.0
        self.df: Counter = Counter()  # document frequency per term
        self.N: int = 0

    def index(self, chunks: List[Dict[str, Any]]) -> None:
        """Build the BM25 index from chunk dicts."""
        self.docs = chunks
        self.doc_term_freqs = []
        self.doc_lengths = []
        self.df = Counter()

        for chunk in chunks:
            tokens = _tokenize(chunk["text"])
            tf = Counter(tokens)
            self.doc_term_freqs.append(tf)
            self.doc_lengths.append(len(tokens))
            for term in set(tokens):
                self.df[term] += 1

        self.N = len(chunks)
        self.avg_dl = sum(self.doc_lengths) / max(self.N, 1)

    def search(
        self,
        query: str,
        top_k: int = 10,
        allowed_indices: Optional[set] = None,
    ) -> List[Tuple[int, float]]:
        """
        Return (doc_index, bm25_score) tuples, sorted descending.
        """
        query_tokens = _tokenize(query)
        scores = []

        for idx in range(self.N):
            if allowed_indices is not None and idx not in allowed_indices:
                continue
            score = 0.0
            tf = self.doc_term_freqs[idx]
            dl = self.doc_lengths[idx]

            for term in query_tokens:
                if term not in tf:
                    continue
                term_tf = tf[term]
                term_df = self.df.get(term, 0)
                idf = math.log((self.N - term_df + 0.5) / (term_df + 0.5) + 1.0)
                numerator = term_tf * (self.k1 + 1)
                denominator = term_tf + self.k1 * (1 - self.b + self.b * dl / self.avg_dl)
                score += idf * numerator / denominator

            if score > 0:
                scores.append((idx, score))

        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:top_k]


def _tokenize(text: str) -> List[str]:
    """Lowercase tokenization with basic punctuation removal."""
    text = text.lower()
    text = re.sub(r"[^a-z0-9_\-/\.]+", " ", text)
    return [t for t in text.split() if len(t) > 1]


def _infer_chunk_metadata(source_file: str, chunk: Dict[str, Any]) -> Dict[str, Any]:
    """Attach stable, queryable metadata without changing source documents."""
    source = source_file.lower()
    track_by_source = {
        "ml_fundamentals.md": "ml-fundamentals",
        "transformers_attention.md": "deep-learning",
        "llm_inference_and_rag.md": "llm-rag-agents",
        "backend_and_data_systems.md": "backend-data-systems",
        "ml_system_design.md": "mlops-system-design",
    }
    text = chunk.get("text", "")
    content_type = "code" if "```" in text else "markdown"
    section_path = chunk.get("section_path", [])
    searchable = " ".join([source_file, *section_path]).lower()
    tags = sorted(set(_tokenize(searchable)))
    return {
        "track": track_by_source.get(source_file, "general"),
        "content_type": content_type,
        "tags": tags,
        "section_path": section_path,
    }


# ── DENSE RETRIEVAL + EMBEDDING CACHE ─────────────────────────

EMBEDDING_CACHE_FILE = DATA_DIR / "embedding_cache.json"


def _load_embedding_cache() -> Dict[str, List[float]]:
    if EMBEDDING_CACHE_FILE.exists():
        try:
            with open(EMBEDDING_CACHE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def _save_embedding_cache(cache: Dict[str, List[float]]) -> None:
    try:
        with open(EMBEDDING_CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(cache, f)
    except Exception as e:
        print(f"Warning: Failed to persist embedding cache: {e}")


def _cosine_similarity(a: List[float], b: List[float]) -> float:
    if len(a) != len(b) or not a:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


# ── RECIPROCAL RANK FUSION (RRF) ─────────────────────────────

def reciprocal_rank_fusion(
    rankings: List[List[Tuple[int, float]]],
    k: int = 60
) -> List[Tuple[int, float]]:
    """
    Merge multiple ranked lists using RRF.
    rankings: list of [(doc_idx, score), ...] lists
    Returns: [(doc_idx, rrf_score), ...] sorted descending
    """
    rrf_scores: Dict[int, float] = {}
    for ranking in rankings:
        for rank, (doc_idx, _score) in enumerate(ranking):
            rrf_scores[doc_idx] = rrf_scores.get(doc_idx, 0.0) + 1.0 / (k + rank + 1)

    result = sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)
    return result


# ── RAG SERVICE ───────────────────────────────────────────────

class RAGService:
    """
    Full RAG pipeline: ingest knowledge base, build indexes, retrieve
    grounded context with citations.
    """

    def __init__(
        self,
        knowledge_base_dir: Optional[Path] = None,
        build_embeddings_on_startup: Optional[bool] = None,
        vector_store: Optional[Any] = None,
    ):
        self.kb_dir = Path(knowledge_base_dir) if knowledge_base_dir else KNOWLEDGE_BASE_DIR
        self.chunks: List[Dict[str, Any]] = []
        self.bm25 = BM25Index()
        self.embeddings: List[List[float]] = []
        self._embedding_cache: Dict[str, List[float]] = {}
        self._dense_available = False
        self._gemini_service = None
        self._vector_store = vector_store
        self._build_embeddings_on_startup = (
            RAG_BUILD_EMBEDDINGS_ON_STARTUP
            if build_embeddings_on_startup is None
            else build_embeddings_on_startup
        )

        # Ingest on initialization
        self.ingest()

    def ingest(self) -> None:
        """Load all markdown files from the knowledge base and build indexes."""
        self.chunks = []

        if not self.kb_dir.exists():
            print(f"Warning: Knowledge base directory not found: {self.kb_dir}")
            return

        md_files = sorted(self.kb_dir.glob("*.md"))
        for md_path in md_files:
            try:
                text = md_path.read_text(encoding="utf-8")
                file_chunks = chunk_markdown(text, source_file=md_path.name)
                for chunk in file_chunks:
                    chunk.update(_infer_chunk_metadata(md_path.name, chunk))
                self.chunks.extend(file_chunks)
            except Exception as e:
                print(f"Error loading {md_path}: {e}")

        # Build BM25 index
        self.bm25.index(self.chunks)

        # Attempt to load/build dense embeddings
        self._load_or_build_embeddings()

        print(f"RAG: Ingested {len(self.chunks)} chunks from {len(md_files)} documents. "
              f"Dense retrieval: {'enabled' if self._dense_available else 'disabled (BM25 fallback)'}.")

    def _get_gemini_service(self):
        """Lazy import to avoid circular dependency."""
        if self._gemini_service is None:
            try:
                from services.gemini_service import gemini_service
                self._gemini_service = gemini_service
            except Exception:
                self._gemini_service = None
        return self._gemini_service

    def _load_or_build_embeddings(self) -> None:
        """
        Try to load cached embeddings. Build new ones via Gemini if cache misses.
        Falls back gracefully to BM25-only if embedding API is unavailable.
        """
        self._embedding_cache = _load_embedding_cache()
        self.embeddings = []
        self._dense_available = False

        missing_indices = []
        for i, chunk in enumerate(self.chunks):
            cache_key = self._embedding_cache_key(chunk)
            cached = self._embedding_cache.get(cache_key)
            if isinstance(cached, list) and all(isinstance(v, (int, float)) for v in cached):
                self.embeddings.append(cached)
            else:
                self.embeddings.append([])
                missing_indices.append(i)

        if not missing_indices:
            # All embeddings cached
            if self.embeddings and self.embeddings[0]:
                self._dense_available = True
            return

        if not self._build_embeddings_on_startup:
            return

        # Try generating missing embeddings only when explicitly enabled.
        gemini = self._get_gemini_service()
        if gemini is None:
            return

        generated_count = 0
        for idx in missing_indices:
            try:
                emb = gemini.generate_embedding(self.chunks[idx]["text"])
                if emb:
                    self.embeddings[idx] = emb
                    self._embedding_cache[self._embedding_cache_key(self.chunks[idx])] = emb
                    generated_count += 1
            except Exception as e:
                # API unavailable or quota exceeded — stop trying
                print(f"Embedding generation stopped (processed {generated_count}): {e}")
                break

        if generated_count > 0:
            _save_embedding_cache(self._embedding_cache)

        # Dense is available if we have at least some valid embeddings
        self._dense_available = any(len(e) > 0 for e in self.embeddings)

    @staticmethod
    def _embedding_cache_key(chunk: Dict[str, Any]) -> str:
        """Include schema, model, and content identity in the cache key."""
        raw = json.dumps({
            "schema": RAG_EMBEDDING_CACHE_SCHEMA_VERSION,
            "model": GEMINI_EMBEDDING_MODEL,
            "content_hash": chunk.get("content_hash"),
            "chunk_id": chunk.get("chunk_id"),
        }, sort_keys=True)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        use_hybrid: bool = True,
        metadata_filters: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Retrieve top-k grounded chunks for a query.
        Uses hybrid (dense + BM25 with RRF) when dense is available,
        falls back to BM25-only otherwise.

        Returns list of dicts:
          { "chunk_id", "text", "source_file", "section", "score", "retrieval_method" }
        """
        if not self.chunks:
            return []

        allowed_indices = {
            idx for idx, chunk in enumerate(self.chunks)
            if self._matches_metadata(chunk, metadata_filters or {})
        }

        if not allowed_indices:
            return []

        # BM25 sparse retrieval
        bm25_results = self.bm25.search(
            query, top_k=top_k * 3, allowed_indices=allowed_indices
        )

        # Dense retrieval (if available)
        dense_results: List[Tuple[int, float]] = []
        retrieval_method = "BM25 (lexical)"
        if self._dense_available and use_hybrid:
            dense_results = self._dense_search(
                query, top_k=top_k * 3, allowed_indices=allowed_indices
            )

        # Prefer persisted pgvector embeddings in production. Local cached
        # embeddings remain available for development and graceful fallback.
        if use_hybrid and STORAGE_BACKEND == "postgres":
            persistent_results = self._persistent_dense_search(
                query, top_k=top_k * 3, metadata_filters=metadata_filters
            )
            if persistent_results:
                index_by_chunk_id = {
                    chunk["chunk_id"]: idx for idx, chunk in enumerate(self.chunks)
                }
                dense_results = [
                    (index_by_chunk_id[row["chunk_id"]], float(row["score"]))
                    for row in persistent_results
                    if row.get("chunk_id") in index_by_chunk_id
                ]
                retrieval_method = "hybrid (pgvector + BM25 RRF)"

        # Fuse or use BM25-only
        if dense_results and use_hybrid:
            fused = reciprocal_rank_fusion([dense_results, bm25_results])
            if retrieval_method == "BM25 (lexical)":
                retrieval_method = "hybrid (local dense + BM25 RRF)"
        else:
            fused = [(idx, score) for idx, score in bm25_results]
            retrieval_method = "BM25 (lexical)"

        # Build results
        results = []
        seen_ids = set()
        for doc_idx, score in fused[:top_k]:
            chunk = self.chunks[doc_idx]
            if chunk["chunk_id"] in seen_ids:
                continue
            seen_ids.add(chunk["chunk_id"])
            results.append({
                "chunk_id": chunk["chunk_id"],
                "text": chunk["text"],
                "source_file": chunk["source_file"],
                "section": chunk["section"],
                "section_path": chunk.get("section_path", [chunk["section"]]),
                "start_line": chunk.get("start_line", 0),
                "end_line": chunk.get("end_line", chunk.get("start_line", 0)),
                "document_id": chunk.get("document_id", chunk["source_file"]),
                "content_hash": chunk.get("content_hash"),
                "track": chunk.get("track", "general"),
                "content_type": chunk.get("content_type", "markdown"),
                "tags": chunk.get("tags", []),
                "score": round(score, 4),
                "retrieval_method": retrieval_method,
            })

        return results

    def _get_vector_store(self) -> Optional[Any]:
        """Create the production vector store lazily so SQLite stays offline-safe."""
        if self._vector_store is not None:
            return self._vector_store
        if STORAGE_BACKEND != "postgres" or not DATABASE_URL:
            return None
        try:
            from storage.postgres_repository import PostgresSessionRepository
            self._vector_store = PostgresSessionRepository(DATABASE_URL)
        except Exception:
            self._vector_store = None
        return self._vector_store

    def _persistent_dense_search(
        self,
        query: str,
        top_k: int = 15,
        metadata_filters: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """Query pgvector and return database-ranked chunks, if available."""
        vector_store = self._get_vector_store()
        gemini = self._get_gemini_service()
        if vector_store is None or gemini is None:
            return []
        try:
            query_embedding = gemini.generate_embedding(query)
            if not query_embedding:
                return []
            return vector_store.vector_search(
                query_embedding=query_embedding,
                model_name=GEMINI_EMBEDDING_MODEL,
                top_k=top_k,
                metadata_filters=metadata_filters,
            )
        except Exception as exc:
            # Keep user requests available if the hosted vector index is
            # temporarily unavailable or has not been indexed yet.
            print(f"Persistent vector retrieval unavailable; using BM25 fallback: {exc}")
            return []

    @staticmethod
    def _matches_metadata(
        chunk: Dict[str, Any],
        metadata_filters: Dict[str, Any],
    ) -> bool:
        """Return whether a chunk satisfies all requested metadata filters."""
        if not metadata_filters:
            return True

        for key, expected in metadata_filters.items():
            if expected in (None, "", []):
                continue
            actual = chunk.get(key)
            if key == "section":
                actual_values = [chunk.get("section", "")]
            elif key == "section_path":
                actual_values = chunk.get("section_path", [])
            elif key == "tags":
                actual_values = chunk.get("tags", [])
            else:
                actual_values = [actual]

            expected_values = expected if isinstance(expected, list) else [expected]
            actual_lower = {str(value).lower() for value in actual_values}
            expected_lower = {str(value).lower() for value in expected_values}

            if key in {"tags", "section_path"}:
                if not expected_lower.intersection(actual_lower):
                    return False
            elif not expected_lower.intersection(actual_lower):
                return False

        return True

    def _dense_search(
        self,
        query: str,
        top_k: int = 15,
        allowed_indices: Optional[set] = None,
    ) -> List[Tuple[int, float]]:
        """Embed query and find nearest chunks by cosine similarity."""
        gemini = self._get_gemini_service()
        if gemini is None:
            return []

        try:
            query_emb = gemini.generate_embedding(query)
        except Exception:
            return []

        if not query_emb:
            return []

        scored = []
        for idx, doc_emb in enumerate(self.embeddings):
            if allowed_indices is not None and idx not in allowed_indices:
                continue
            if not doc_emb:
                continue
            sim = _cosine_similarity(query_emb, doc_emb)
            scored.append((idx, sim))

        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_k]

    def get_grounded_context(
        self,
        query: str,
        top_k: int = 5,
        metadata_filters: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        High-level retrieval that returns both the concatenated context string
        (for prompt injection) and structured citations.
        """
        results = self.retrieve(
            query, top_k=top_k, metadata_filters=metadata_filters
        )

        if not results:
            return {
                "context": "",
                "citations": [],
                "retrieval_method": "none",
            }

        # Build context block for LLM prompt injection
        context_parts = []
        citations = []
        for i, r in enumerate(results, start=1):
            citation_label = f"[Ref {i}: {r['source_file']}, Section: {r['section']}]"
            context_parts.append(f"--- {citation_label} ---\n{r['text']}")
            citations.append({
                "ref_number": i,
                "source_file": r["source_file"],
                "section": r["section"],
                "section_path": r.get("section_path", [r["section"]]),
                "start_line": r.get("start_line", 0),
                "end_line": r.get("end_line", r.get("start_line", 0)),
                "document_id": r.get("document_id", r["source_file"]),
                "content_hash": r.get("content_hash"),
                "track": r.get("track"),
                "content_type": r.get("content_type"),
                "tags": r.get("tags", []),
                "score": r["score"],
                "snippet": r["text"][:200] + ("..." if len(r["text"]) > 200 else ""),
                "retrieval_method": r["retrieval_method"],
            })

        return {
            "context": "\n\n".join(context_parts),
            "citations": citations,
            "retrieval_method": results[0]["retrieval_method"] if results else "none",
        }

    def get_stats(self) -> Dict[str, Any]:
        """Return index statistics."""
        source_files = set(c["source_file"] for c in self.chunks)
        return {
            "total_chunks": len(self.chunks),
            "total_documents": len(source_files),
            "source_files": sorted(list(source_files)),
            "dense_retrieval_available": self._dense_available,
            "embedding_model": GEMINI_EMBEDDING_MODEL,
            "cached_embeddings": len(self._embedding_cache),
            "embedding_cache_schema_version": RAG_EMBEDDING_CACHE_SCHEMA_VERSION,
            "build_embeddings_on_startup": self._build_embeddings_on_startup,
            "tracks": sorted({c.get("track", "general") for c in self.chunks}),
        }


# Global singleton instance
rag_service = RAGService()
