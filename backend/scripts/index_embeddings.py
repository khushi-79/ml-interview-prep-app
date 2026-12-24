"""Generate and persist knowledge-base embeddings in PostgreSQL/pgvector.

Run this as a controlled ingestion job, not during web application startup:

    python backend/scripts/index_embeddings.py
"""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from config import GEMINI_EMBEDDING_MODEL, KNOWLEDGE_BASE_DIR, SESSIONS_DIR, STORAGE_BACKEND
from services.rag_service import RAGService
from storage.factory import create_session_repository


def main() -> None:
    if STORAGE_BACKEND != "postgres":
        raise RuntimeError("Set STORAGE_BACKEND=postgres before indexing embeddings.")

    rag = RAGService(
        knowledge_base_dir=KNOWLEDGE_BASE_DIR,
        build_embeddings_on_startup=True,
    )
    repository = create_session_repository(SESSIONS_DIR / "corecheck.db")
    upsert = getattr(repository, "upsert_chunk_embedding", None)
    if upsert is None:
        raise RuntimeError("The selected storage backend does not support pgvector indexing.")

    indexed = 0
    skipped = 0
    for chunk, embedding in zip(rag.chunks, rag.embeddings):
        if not embedding:
            skipped += 1
            continue
        upsert(chunk["chunk_id"], GEMINI_EMBEDDING_MODEL, embedding)
        indexed += 1

    print(f"Indexed {indexed} embeddings in pgvector.")
    if skipped:
        print(f"Skipped {skipped} chunks without embeddings.")


if __name__ == "__main__":
    main()
