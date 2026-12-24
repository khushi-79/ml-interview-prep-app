"""Import checked-in question and knowledge-base content into normalized storage."""

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

from services.rag_service import _infer_chunk_metadata, chunk_markdown
from services.question_service import QuestionService
from storage.protocols import SessionStore


def seed_questions(store: SessionStore, questions_dir: Path) -> int:
    service = QuestionService(questions_dir)
    questions = service._questions
    for question in questions:
        store.upsert_question(question)
    return len(questions)


def seed_documents(store: SessionStore, knowledge_base_dir: Path) -> Dict[str, int]:
    document_count = 0
    chunk_count = 0
    for path in sorted(knowledge_base_dir.glob("*.md")):
        content = path.read_text(encoding="utf-8")
        document_id = path.name
        content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
        store.upsert_document(
            document_id=document_id,
            source_file=path.name,
            content_hash=content_hash,
            publisher="CoreCheck curated knowledge base",
            fetched_at=datetime.now().isoformat(),
        )
        document_count += 1

        for chunk in chunk_markdown(content, source_file=path.name):
            chunk.update(_infer_chunk_metadata(path.name, chunk))
            store.upsert_document_chunk(
                chunk_id=chunk["chunk_id"],
                document_id=document_id,
                content=chunk["text"],
                section=chunk.get("section"),
                section_path_json=json.dumps(chunk.get("section_path", [])),
                start_line=chunk.get("start_line"),
                end_line=chunk.get("end_line"),
                content_hash=chunk["content_hash"],
                metadata_json=json.dumps({
                    "track": chunk.get("track"),
                    "content_type": chunk.get("content_type"),
                    "tags": chunk.get("tags", []),
                }),
            )
            chunk_count += 1
    return {"documents": document_count, "chunks": chunk_count}
