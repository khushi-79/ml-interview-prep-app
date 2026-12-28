"""Run the deterministic CoreCheck retrieval benchmark.

Examples:
    python backend/scripts/evaluate_rag.py --mode bm25
    python backend/scripts/evaluate_rag.py --mode hybrid --top-k 5
"""

import argparse
import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from services.rag_evaluation import evaluate_retriever
from services.rag_service import RAGService


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate CoreCheck retrieval quality")
    parser.add_argument("--mode", choices=("bm25", "hybrid"), default="hybrid")
    parser.add_argument("--top-k", type=int, default=5)
    args = parser.parse_args()

    dataset_path = BACKEND_DIR / "data" / "evaluation" / "rag_queries.json"
    cases = json.loads(dataset_path.read_text(encoding="utf-8"))
    rag = RAGService(build_embeddings_on_startup=False)
    use_hybrid = args.mode == "hybrid"
    metrics = evaluate_retriever(
        cases,
        lambda query, top_k: rag.retrieve(query, top_k=top_k, use_hybrid=use_hybrid),
        top_k=args.top_k,
    )
    print(json.dumps({"mode": args.mode, **metrics}, indent=2))


if __name__ == "__main__":
    main()
