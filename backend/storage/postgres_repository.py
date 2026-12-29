"""PostgreSQL implementation of the CoreCheck session storage contract."""

import json
from datetime import datetime
from typing import Any, Dict, List, Optional

from storage.postgres import PostgresStorage


def _json_value(value: Any):
    from psycopg.types.json import Jsonb
    return Jsonb(value if value is not None else {})


class PostgresSessionRepository:
    """Production repository using PostgreSQL transactions and JSONB fields."""

    def __init__(self, database_url: Optional[str] = None):
        self.storage = PostgresStorage(database_url)

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        with self.storage.connect() as conn:
            session = conn.execute("SELECT * FROM sessions WHERE session_id = %s", (session_id,)).fetchone()
            if not session:
                return None
            messages = conn.execute(
                "SELECT role, content, timestamp, audio_transcription, thread_id FROM messages WHERE session_id = %s ORDER BY id",
                (session_id,),
            ).fetchall()
            mock = conn.execute(
                "SELECT state FROM mock_interviews WHERE session_id = %s", (session_id,)
            ).fetchone()
            return {
                "session_id": session["session_id"],
                "created_at": session["created_at"].isoformat(),
                "updated_at": session["updated_at"].isoformat(),
                "metadata": session["metadata"] or {},
                "history": [dict(row) for row in messages],
                "mock_interview": mock["state"] if mock else None,
            }

    def upsert_session(self, session_id: str, metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        now = datetime.now()
        with self.storage.connect() as conn:
            conn.execute("""
                INSERT INTO sessions (session_id, created_at, updated_at, metadata)
                VALUES (%s, %s, %s, COALESCE(%s, '{}'::jsonb))
                ON CONFLICT(session_id) DO UPDATE SET
                    updated_at = EXCLUDED.updated_at,
                    metadata = COALESCE(%s, sessions.metadata)
            """, (session_id, now, now, _json_value(metadata) if metadata is not None else None,
                   _json_value(metadata) if metadata is not None else None))
        return self.get_session(session_id)

    def get_threads(self, session_id: str) -> List[Dict[str, Any]]:
        self.upsert_session(session_id)
        with self.storage.connect() as conn:
            rows = conn.execute("""
                SELECT t.thread_id, t.title, t.created_at, t.updated_at,
                       COUNT(m.id) AS message_count,
                       MIN(CASE WHEN m.role = 'user' THEN m.content END) AS first_question
                FROM chat_threads t
                LEFT JOIN messages m ON t.thread_id = m.thread_id
                WHERE t.session_id = %s
                GROUP BY t.thread_id
                ORDER BY t.updated_at DESC
            """, (session_id,)).fetchall()
            return [dict(row) for row in rows]

    def create_thread(self, session_id: str, title: Optional[str] = None) -> Dict[str, Any]:
        import uuid
        self.upsert_session(session_id)
        thread_id = "th_" + str(uuid.uuid4())[:8]
        now = datetime.now()
        thread = {"thread_id": thread_id, "session_id": session_id, "title": title or "New Conversation",
                  "created_at": now, "updated_at": now, "message_count": 0, "first_question": ""}
        with self.storage.connect() as conn:
            conn.execute("""
                INSERT INTO chat_threads (thread_id, session_id, title, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s)
            """, (thread_id, session_id, thread["title"], now, now))
        return thread

    def delete_thread(self, session_id: str, thread_id: str) -> None:
        with self.storage.connect() as conn:
            conn.execute("DELETE FROM chat_threads WHERE session_id = %s AND thread_id = %s", (session_id, thread_id))

    def add_message(self, session_id: str, role: str, content: str, **kwargs: Any) -> None:
        now = kwargs.get("timestamp") or datetime.now()
        thread_id = kwargs.get("thread_id") or "main"
        default_title = (content[:36] + "...") if role == "user" and len(content) > 36 else (content if role == "user" else "Conversation")
        self.upsert_session(session_id)
        with self.storage.connect() as conn:
            conn.execute("""
                INSERT INTO chat_threads (thread_id, session_id, title, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT(thread_id) DO NOTHING
            """, (thread_id, session_id, default_title, now, now))
            conn.execute("""
                INSERT INTO messages (session_id, thread_id, role, content, audio_transcription, timestamp)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (session_id, thread_id, role, content, kwargs.get("audio_transcription"), now))
            conn.execute("UPDATE sessions SET updated_at = %s WHERE session_id = %s", (now, session_id))

    def get_history(self, session_id: str, thread_id: Optional[str] = None) -> List[Dict[str, Any]]:
        with self.storage.connect() as conn:
            if thread_id and thread_id != "all":
                rows = conn.execute("""
                    SELECT role, content, timestamp, audio_transcription, thread_id
                    FROM messages WHERE session_id = %s AND thread_id = %s ORDER BY id
                """, (session_id, thread_id)).fetchall()
            else:
                rows = conn.execute("""
                    SELECT role, content, timestamp, audio_transcription, thread_id
                    FROM messages WHERE session_id = %s ORDER BY id
                """, (session_id,)).fetchall()
            return [dict(row) for row in rows]

    def clear_history(self, session_id: str, thread_id: Optional[str] = None) -> None:
        with self.storage.connect() as conn:
            if thread_id:
                conn.execute("DELETE FROM messages WHERE session_id = %s AND thread_id = %s", (session_id, thread_id))
            else:
                conn.execute("DELETE FROM messages WHERE session_id = %s", (session_id,))

    def save_mock_state(self, session_id: str, mock_state: Dict[str, Any]) -> None:
        self.upsert_session(session_id)
        now = datetime.now()
        state_json = _json_value(mock_state)
        interview_id = mock_state.get("interview_id")
        summary = mock_state.get("summary") or {}
        score = summary.get("average_score")
        verdict = summary.get("verdict")
        created_at = mock_state.get("started_at") or now
        with self.storage.connect() as conn:
            conn.execute("""
                INSERT INTO mock_interviews (session_id, state, updated_at)
                VALUES (%s, %s, %s)
                ON CONFLICT(session_id) DO UPDATE SET state = EXCLUDED.state, updated_at = EXCLUDED.updated_at
            """, (session_id, state_json, now))
            if interview_id:
                conn.execute("""
                    INSERT INTO mock_interview_records (
                        interview_id, session_id, difficulty, role_target, status,
                        score, verdict, state, created_at, updated_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT(interview_id) DO UPDATE SET
                        status = EXCLUDED.status,
                        score = EXCLUDED.score,
                        verdict = EXCLUDED.verdict,
                        state = EXCLUDED.state,
                        updated_at = EXCLUDED.updated_at
                """, (
                    interview_id,
                    session_id,
                    mock_state.get("difficulty") or "Mixed",
                    mock_state.get("role_target") or "Senior ML Engineer",
                    mock_state.get("status") or "in_progress",
                    score,
                    verdict,
                    state_json,
                    created_at,
                    now,
                ))

    def get_mock_state(self, session_id: str) -> Optional[Dict[str, Any]]:
        with self.storage.connect() as conn:
            row = conn.execute("SELECT state FROM mock_interviews WHERE session_id = %s", (session_id,)).fetchone()
            return row["state"] if row else None

    def save_interview_attempt(self, session_id: str, mock_state: Dict[str, Any]) -> None:
        self.upsert_session(session_id)
        with self.storage.connect() as conn:
            conn.execute("""
                INSERT INTO interview_attempts (
                    attempt_id, session_id, status, role_target, difficulty,
                    total_questions, started_at, completed_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT(attempt_id) DO UPDATE SET
                    status = EXCLUDED.status, completed_at = EXCLUDED.completed_at
            """, (mock_state["interview_id"], session_id, mock_state.get("status", "in_progress"),
                   mock_state.get("role_target"), mock_state.get("difficulty"),
                   mock_state.get("total_questions", 0), mock_state.get("started_at"),
                   mock_state.get("completed_at")))

    def get_mock_records(self, session_id: str) -> List[Dict[str, Any]]:
        with self.storage.connect() as conn:
            rows = conn.execute("""
                SELECT interview_id, session_id, difficulty, role_target, status, score,
                       verdict, created_at, updated_at, state
                FROM mock_interview_records WHERE session_id = %s ORDER BY updated_at DESC
            """, (session_id,)).fetchall()
            return [dict(row) for row in rows]

    def get_mock_record_by_id(self, session_id: str, interview_id: str) -> Optional[Dict[str, Any]]:
        with self.storage.connect() as conn:
            row = conn.execute("""
                SELECT state FROM mock_interview_records
                WHERE session_id = %s AND interview_id = %s
            """, (session_id, interview_id)).fetchone()
            return row["state"] if row else None

    def delete_mock_record(self, session_id: str, interview_id: str) -> None:
        with self.storage.connect() as conn:
            conn.execute("DELETE FROM mock_interview_records WHERE session_id = %s AND interview_id = %s", (session_id, interview_id))

    def save_evaluation(self, session_id: str, question_id: str, score: float, verdict: str, data: Dict[str, Any]) -> int:
        with self.storage.connect() as conn:
            row = conn.execute("""
                INSERT INTO evaluations (session_id, question_id, score, verdict, data, created_at)
                VALUES (%s, %s, %s, %s, %s, %s) RETURNING id
            """, (session_id, question_id, score, verdict, _json_value(data), datetime.now())).fetchone()
            return row["id"]

    def save_voice_transcription(self, session_id: str, transcription_text: str, audio_format: Optional[str] = None) -> int:
        with self.storage.connect() as conn:
            row = conn.execute("""
                INSERT INTO voice_transcriptions (session_id, transcription_text, audio_format, created_at)
                VALUES (%s, %s, %s, %s) RETURNING id
            """, (session_id, transcription_text, audio_format, datetime.now())).fetchone()
            return row["id"]

    def upsert_question(self, question: Dict[str, Any]) -> None:
        now = datetime.now()
        with self.storage.connect() as conn:
            conn.execute("""
                INSERT INTO questions (
                    question_id, topic, subtopic, difficulty, question_type,
                    prompt, source_file, rubric, created_at, updated_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT(question_id) DO UPDATE SET
                    topic = EXCLUDED.topic, subtopic = EXCLUDED.subtopic,
                    difficulty = EXCLUDED.difficulty, question_type = EXCLUDED.question_type,
                    prompt = EXCLUDED.prompt, source_file = EXCLUDED.source_file,
                    rubric = EXCLUDED.rubric, updated_at = EXCLUDED.updated_at
            """, (question["id"], question.get("topic", "General"), question.get("subtopic", "General"),
                   question.get("difficulty", "Mid"), question.get("type", "written"),
                   question.get("question", ""), question.get("source_file"),
                   _json_value(question.get("rubric", {})), now, now))

    def save_question_attempt(self, attempt_id: str, question_id: str, attempt_number: int,
                              answer_text: str, evaluation: Optional[Dict[str, Any]],
                              needs_review: bool, submitted_at: str) -> int:
        with self.storage.connect() as conn:
            row = conn.execute("""
                INSERT INTO question_attempts (
                    attempt_id, question_id, attempt_number, answer_text,
                    overall_score, evaluation, needs_review, submitted_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING question_attempt_id
            """, (attempt_id, question_id, attempt_number, answer_text,
                   evaluation.get("overall_score") if evaluation else None,
                   _json_value(evaluation) if evaluation else None,
                   needs_review, submitted_at)).fetchone()
            return row["question_attempt_id"]

    def save_hint(self, session_id: str, question_id: str, hint_number: int, hint_text: str,
                  requested_at: str, question_attempt_id: Optional[int] = None) -> int:
        with self.storage.connect() as conn:
            row = conn.execute("""
                INSERT INTO hints (
                    question_attempt_id, session_id, question_id,
                    hint_number, hint_text, requested_at
                ) VALUES (%s, %s, %s, %s, %s, %s) RETURNING hint_id
            """, (question_attempt_id, session_id, question_id, hint_number, hint_text, requested_at)).fetchone()
            return row["hint_id"]

    def upsert_student_progress(self, session_id: str, question_id: str, attempts_count: int,
                                best_score: Optional[float], hints_used: int,
                                needs_review: bool, last_attempted_at: str) -> None:
        with self.storage.connect() as conn:
            conn.execute("""
                INSERT INTO student_progress (
                    session_id, question_id, attempts_count, best_score,
                    hints_used, needs_review, last_attempted_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT(session_id, question_id) DO UPDATE SET
                    attempts_count = EXCLUDED.attempts_count,
                    best_score = GREATEST(COALESCE(student_progress.best_score, EXCLUDED.best_score), EXCLUDED.best_score),
                    hints_used = EXCLUDED.hints_used,
                    needs_review = EXCLUDED.needs_review,
                    last_attempted_at = EXCLUDED.last_attempted_at
            """, (session_id, question_id, attempts_count, best_score, hints_used, needs_review, last_attempted_at))

    def upsert_document(self, document_id: str, source_file: str, content_hash: str,
                        source_url: Optional[str] = None, publisher: Optional[str] = None,
                        version: int = 1, status: str = "active", fetched_at: Optional[str] = None) -> None:
        now = datetime.now()
        with self.storage.connect() as conn:
            conn.execute("""
                INSERT INTO documents (
                    document_id, source_file, source_url, publisher, content_hash,
                    version, status, fetched_at, created_at, updated_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT(document_id) DO UPDATE SET
                    source_file = EXCLUDED.source_file, source_url = EXCLUDED.source_url,
                    publisher = EXCLUDED.publisher, content_hash = EXCLUDED.content_hash,
                    version = EXCLUDED.version, status = EXCLUDED.status,
                    fetched_at = EXCLUDED.fetched_at, updated_at = EXCLUDED.updated_at
            """, (document_id, source_file, source_url, publisher, content_hash, version,
                   status, fetched_at, now, now))

    def upsert_document_chunk(self, chunk_id: str, document_id: str, content: str,
                              section: Optional[str], section_path_json: str,
                              start_line: Optional[int], end_line: Optional[int],
                              content_hash: str, metadata_json: str) -> None:
        with self.storage.connect() as conn:
            conn.execute("""
                INSERT INTO document_chunks (
                    chunk_id, document_id, content, section, section_path,
                    start_line, end_line, content_hash, metadata, created_at
                ) VALUES (%s, %s, %s, %s, %s::jsonb, %s, %s, %s, %s::jsonb, %s)
                ON CONFLICT(chunk_id) DO UPDATE SET
                    document_id = EXCLUDED.document_id, content = EXCLUDED.content,
                    section = EXCLUDED.section, section_path = EXCLUDED.section_path,
                    start_line = EXCLUDED.start_line, end_line = EXCLUDED.end_line,
                    content_hash = EXCLUDED.content_hash, metadata = EXCLUDED.metadata
            """, (chunk_id, document_id, content, section, section_path_json,
                   start_line, end_line, content_hash, metadata_json, datetime.now()))

    def upsert_chunk_embedding(self, chunk_id: str, model_name: str,
                               embedding: List[float]) -> None:
        """Persist one embedding using pgvector's text input format."""
        vector_value = "[" + ",".join(str(float(value)) for value in embedding) + "]"
        with self.storage.connect() as conn:
            conn.execute("""
                INSERT INTO chunk_embeddings (chunk_id, model_name, embedding, created_at)
                VALUES (%s, %s, %s::vector, %s)
                ON CONFLICT(chunk_id, model_name) DO UPDATE SET
                    embedding = EXCLUDED.embedding,
                    created_at = EXCLUDED.created_at
            """, (chunk_id, model_name, vector_value, datetime.now()))

    def vector_search(self, query_embedding: List[float], model_name: str,
                      top_k: int = 15,
                      metadata_filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Run filtered cosine-nearest-neighbor search over persisted embeddings."""
        vector_value = "[" + ",".join(str(float(value)) for value in query_embedding) + "]"
        filters = metadata_filters or {}
        conditions = ["e.model_name = %s"]
        params: List[Any] = [model_name]

        supported_fields = {
            "track": "c.metadata ->> 'track'",
            "content_type": "c.metadata ->> 'content_type'",
            "section": "c.section",
            "document_id": "c.document_id",
            "source_file": "d.source_file",
        }
        for key, column in supported_fields.items():
            expected = filters.get(key)
            if expected in (None, "", []):
                continue
            values = expected if isinstance(expected, list) else [expected]
            placeholders = ", ".join("%s" for _ in values)
            conditions.append(f"{column} IN ({placeholders})")
            params.extend(values)

        tags = filters.get("tags")
        if tags not in (None, "", []):
            tag_values = tags if isinstance(tags, list) else [tags]
            conditions.append(
                "EXISTS (SELECT 1 FROM jsonb_array_elements_text(c.metadata -> 'tags') AS tag(value) "
                "WHERE tag.value = ANY(%s))"
            )
            params.append(tag_values)

        params.extend([vector_value, max(1, int(top_k))])
        query = f"""
            SELECT c.chunk_id, c.content, c.section, c.section_path,
                   c.start_line, c.end_line, c.content_hash, c.metadata,
                   c.document_id, d.source_file,
                   1 - (e.embedding::halfvec(3072) <=> %s::halfvec(3072)) AS score
            FROM chunk_embeddings e
            JOIN document_chunks c ON c.chunk_id = e.chunk_id
            JOIN documents d ON d.document_id = c.document_id
            WHERE {' AND '.join(conditions)}
            ORDER BY e.embedding::halfvec(3072) <=> %s::halfvec(3072)
            LIMIT %s
        """
        # The query vector is needed once for SELECT and once for ORDER BY.
        params = [vector_value] + params[:-2] + [vector_value, params[-1]]
        with self.storage.connect() as conn:
            return list(conn.execute(query, params).fetchall())

    def __getattr__(self, name: str):
        """Fail clearly for normalized methods until their PG implementation lands."""
        raise AttributeError(f"PostgresSessionRepository does not implement '{name}' yet")
