"""Deterministic retrieval evaluation for CoreCheck's RAG pipeline."""

import math
from typing import Any, Callable, Dict, Iterable, List, Set


def _relevant(result: Dict[str, Any], case: Dict[str, Any]) -> bool:
    expected_sources: Set[str] = set(case.get("expected_sources", []))
    expected_chunks: Set[str] = set(case.get("expected_chunks", []))
    return (
        (result.get("source_file") in expected_sources)
        or (result.get("chunk_id") in expected_chunks)
    )


def _relevance_key(result: Dict[str, Any], case: Dict[str, Any]) -> str:
    """Deduplicate repeated chunks from the same relevant source."""
    if case.get("expected_sources"):
        return f"source:{result.get('source_file')}"
    return f"chunk:{result.get('chunk_id')}"


def evaluate_retriever(
    cases: Iterable[Dict[str, Any]],
    retrieve: Callable[[str, int], List[Dict[str, Any]]],
    top_k: int = 5,
) -> Dict[str, Any]:
    """Evaluate retrieval using Hit Rate, MRR, and binary NDCG.

    A result is relevant when its source file or chunk ID is listed in the
    evaluation case. This keeps the benchmark transparent and independent of
    an LLM judge.
    """
    if top_k < 1:
        raise ValueError("top_k must be at least 1")

    per_query: List[Dict[str, Any]] = []
    for case in cases:
        results = retrieve(case["query"], top_k)
        results = results[:top_k]
        relevant_ranks = []
        seen_relevant = set()
        for rank, result in enumerate(results, start=1):
            relevance_key = _relevance_key(result, case)
            if _relevant(result, case) and relevance_key not in seen_relevant:
                relevant_ranks.append(rank)
                seen_relevant.add(relevance_key)
        first_rank = relevant_ranks[0] if relevant_ranks else None
        hit = first_rank is not None
        reciprocal_rank = 1.0 / first_rank if first_rank else 0.0
        dcg = sum(
            1.0 / math.log2(rank + 1)
            for rank in relevant_ranks
        )
        ideal_relevant_count = min(
            len(case.get("expected_chunks", [])) or len(case.get("expected_sources", [])),
            top_k,
        )
        ideal_dcg = sum(
            1.0 / math.log2(rank + 1)
            for rank in range(1, ideal_relevant_count + 1)
        )
        ndcg = dcg / ideal_dcg if ideal_dcg else 0.0
        per_query.append({
            "id": case.get("id", case["query"]),
            "query": case["query"],
            "hit": hit,
            "first_relevant_rank": first_rank,
            "reciprocal_rank": round(reciprocal_rank, 6),
            "ndcg": round(ndcg, 6),
            "retrieved_sources": [result.get("source_file") for result in results],
        })

    count = len(per_query)
    return {
        "queries": count,
        "top_k": top_k,
        "hit_rate": round(sum(row["hit"] for row in per_query) / count, 6) if count else 0.0,
        "mrr": round(sum(row["reciprocal_rank"] for row in per_query) / count, 6) if count else 0.0,
        "ndcg": round(sum(row["ndcg"] for row in per_query) / count, 6) if count else 0.0,
        "per_query": per_query,
    }
