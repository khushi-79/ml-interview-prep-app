"""Seed normalized CoreCheck tables from checked-in questions and Markdown."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from config import KNOWLEDGE_BASE_DIR, QUESTIONS_DIR, SESSIONS_DIR
from storage.repositories import SQLiteSessionRepository
from storage.seed import seed_documents, seed_questions


def main() -> None:
    repository = SQLiteSessionRepository(SESSIONS_DIR / "corecheck.db")
    question_count = seed_questions(repository, QUESTIONS_DIR)
    document_stats = seed_documents(repository, KNOWLEDGE_BASE_DIR)
    print(f"Seeded {question_count} questions.")
    print(
        f"Seeded {document_stats['documents']} documents and "
        f"{document_stats['chunks']} document chunks."
    )


if __name__ == "__main__":
    main()
