"""
SQLite Database Management Service for CoreCheck.
Handles persistent ACID storage for sessions, messages, mock interview state,
evaluations, and voice transcriptions with zero external server dependencies.
"""

import json
import sqlite3
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any

from config import DATA_DIR, DEFAULT_SESSION_ID
from storage.schema import SCHEMA_VERSION, create_normalized_schema


class DatabaseService:
    def __init__(self, db_path: Optional[Path] = None):
        if db_path:
            self.db_path = Path(db_path)
        else:
            self.db_path = DATA_DIR / "corecheck.db"

        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init_db(self) -> None:
        """Create tables and indexes if they do not exist."""
        with self._lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS sessions (
                        session_id TEXT PRIMARY KEY,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        metadata_json TEXT DEFAULT '{}'
                    )
                """)

                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS chat_threads (
                        thread_id TEXT PRIMARY KEY,
                        session_id TEXT NOT NULL,
                        title TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        FOREIGN KEY (session_id) REFERENCES sessions (session_id) ON DELETE CASCADE
                    )
                """)

                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS messages (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        session_id TEXT NOT NULL,
                        thread_id TEXT DEFAULT 'main',
                        role TEXT NOT NULL,
                        content TEXT NOT NULL,
                        audio_transcription TEXT,
                        timestamp TEXT NOT NULL,
                        FOREIGN KEY (session_id) REFERENCES sessions (session_id) ON DELETE CASCADE
                    )
                """)

                try:
                    cursor.execute("ALTER TABLE messages ADD COLUMN thread_id TEXT DEFAULT 'main'")
                except Exception:
                    pass

                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_messages_session 
                    ON messages(session_id, timestamp)
                """)

                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_messages_thread 
                    ON messages(thread_id, timestamp)
                """)

                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS mock_interviews (
                        session_id TEXT PRIMARY KEY,
                        state_json TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        FOREIGN KEY (session_id) REFERENCES sessions (session_id) ON DELETE CASCADE
                    )
                """)

                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS mock_interview_records (
                        interview_id TEXT PRIMARY KEY,
                        session_id TEXT NOT NULL,
                        difficulty TEXT,
                        role_target TEXT,
                        status TEXT NOT NULL,
                        score REAL,
                        verdict TEXT,
                        state_json TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        FOREIGN KEY (session_id) REFERENCES sessions (session_id) ON DELETE CASCADE
                    )
                """)

                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_mock_records_session 
                    ON mock_interview_records(session_id, updated_at DESC)
                """)

                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS evaluations (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        session_id TEXT NOT NULL,
                        question_id TEXT NOT NULL,
                        score REAL,
                        verdict TEXT,
                        data_json TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        FOREIGN KEY (session_id) REFERENCES sessions (session_id) ON DELETE CASCADE
                    )
                """)

                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS voice_transcriptions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        session_id TEXT NOT NULL,
                        transcription_text TEXT NOT NULL,
                        audio_format TEXT,
                        created_at TEXT NOT NULL,
                        FOREIGN KEY (session_id) REFERENCES sessions (session_id) ON DELETE CASCADE
                    )
                """)

                create_normalized_schema(cursor)
                cursor.execute(
                    "INSERT OR IGNORE INTO schema_migrations (version, applied_at) VALUES (?, ?)",
                    (SCHEMA_VERSION, datetime.now().isoformat()),
                )

                conn.commit()
            finally:
                conn.close()

    def upsert_document(
        self,
        document_id: str,
        source_file: str,
        content_hash: str,
        source_url: Optional[str] = None,
        publisher: Optional[str] = None,
        version: int = 1,
        status: str = "active",
        fetched_at: Optional[str] = None,
    ) -> None:
        now = datetime.now().isoformat()
        with self._lock:
            conn = self._get_connection()
            try:
                conn.execute("""
                    INSERT INTO documents (
                        document_id, source_file, source_url, publisher,
                        content_hash, version, status, fetched_at,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(document_id) DO UPDATE SET
                        source_file = excluded.source_file,
                        source_url = excluded.source_url,
                        publisher = excluded.publisher,
                        content_hash = excluded.content_hash,
                        version = excluded.version,
                        status = excluded.status,
                        fetched_at = excluded.fetched_at,
                        updated_at = excluded.updated_at
                """, (
                    document_id, source_file, source_url, publisher,
                    content_hash, version, status, fetched_at, now, now,
                ))
                conn.commit()
            finally:
                conn.close()

    def upsert_document_chunk(
        self,
        chunk_id: str,
        document_id: str,
        content: str,
        section: Optional[str],
        section_path_json: str,
        start_line: Optional[int],
        end_line: Optional[int],
        content_hash: str,
        metadata_json: str,
    ) -> None:
        now = datetime.now().isoformat()
        with self._lock:
            conn = self._get_connection()
            try:
                conn.execute("""
                    INSERT INTO document_chunks (
                        chunk_id, document_id, content, section,
                        section_path_json, start_line, end_line, content_hash,
                        metadata_json, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(chunk_id) DO UPDATE SET
                        document_id = excluded.document_id,
                        content = excluded.content,
                        section = excluded.section,
                        section_path_json = excluded.section_path_json,
                        start_line = excluded.start_line,
                        end_line = excluded.end_line,
                        content_hash = excluded.content_hash,
                        metadata_json = excluded.metadata_json
                """, (
                    chunk_id, document_id, content, section,
                    section_path_json, start_line, end_line, content_hash,
                    metadata_json, now,
                ))
                conn.commit()
            finally:
                conn.close()

    # ── SESSION CRUD ──────────────────────────────────────────

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM sessions WHERE session_id = ?", (session_id,))
                row = cursor.fetchone()
                if not row:
                    return None

                # Fetch messages
                cursor.execute(
                    "SELECT role, content, timestamp FROM messages WHERE session_id = ? ORDER BY id ASC",
                    (session_id,)
                )
                history = [
                    {"role": r["role"], "content": r["content"], "timestamp": r["timestamp"]}
                    for r in cursor.fetchall()
                ]

                # Fetch mock interview
                cursor.execute("SELECT state_json FROM mock_interviews WHERE session_id = ?", (session_id,))
                mock_row = cursor.fetchone()
                mock_state = json.loads(mock_row["state_json"]) if mock_row else None

                metadata = json.loads(row["metadata_json"] or "{}")

                return {
                    "session_id": row["session_id"],
                    "created_at": row["created_at"],
                    "updated_at": row["updated_at"],
                    "metadata": metadata,
                    "history": history,
                    "mock_interview": mock_state,
                }
            finally:
                conn.close()

    def upsert_session(self, session_id: str, metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        now = datetime.now().isoformat()
        # Preserve existing metadata when callers only want to touch the
        # session timestamp. An empty object must not erase stored metadata.
        meta_json = json.dumps(metadata) if metadata is not None else None
        with self._lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO sessions (session_id, created_at, updated_at, metadata_json)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(session_id) DO UPDATE SET
                        updated_at = excluded.updated_at,
                        metadata_json = COALESCE(excluded.metadata_json, sessions.metadata_json)
                """, (session_id, now, now, meta_json))
                conn.commit()
            finally:
                conn.close()
        return self.get_session(session_id)

    # ── CHAT THREADS MANAGEMENT ──────────────────────────────

    def get_threads(self, session_id: str) -> List[Dict[str, Any]]:
        self.upsert_session(session_id)
        with self._lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT t.thread_id, t.title, t.created_at, t.updated_at,
                           COUNT(m.id) as message_count,
                           (SELECT content FROM messages WHERE thread_id = t.thread_id AND role = 'user' ORDER BY id ASC LIMIT 1) as first_question
                    FROM chat_threads t
                    LEFT JOIN messages m ON t.thread_id = m.thread_id
                    WHERE t.session_id = ?
                    GROUP BY t.thread_id
                    ORDER BY t.updated_at DESC
                """, (session_id,))
                rows = cursor.fetchall()
                threads = [
                    {
                        "thread_id": r["thread_id"],
                        "title": r["title"],
                        "created_at": r["created_at"],
                        "updated_at": r["updated_at"],
                        "message_count": r["message_count"],
                        "first_question": r["first_question"] or r["title"],
                    }
                    for r in rows
                ]

                # If no threads registered yet, check if there are legacy messages for this session
                if not threads:
                    cursor.execute("SELECT COUNT(*) as count, MIN(timestamp) as min_ts FROM messages WHERE session_id = ?", (session_id,))
                    msg_count = cursor.fetchone()
                    count = msg_count["count"] if msg_count else 0
                    if count > 0:
                        cursor.execute("SELECT content FROM messages WHERE session_id = ? AND role = 'user' ORDER BY id ASC LIMIT 1", (session_id,))
                        first_msg = cursor.fetchone()
                        title = (first_msg["content"][:36] + "...") if first_msg else "General Discussion"
                        now = datetime.now().isoformat()
                        cursor.execute("""
                            INSERT OR IGNORE INTO chat_threads (thread_id, session_id, title, created_at, updated_at)
                            VALUES ('main', ?, ?, ?, ?)
                        """, (session_id, title, msg_count["min_ts"] or now, now))
                        cursor.execute("UPDATE messages SET thread_id = 'main' WHERE session_id = ? AND (thread_id IS NULL OR thread_id = '')", (session_id,))
                        conn.commit()
                        return [{
                            "thread_id": "main",
                            "title": title,
                            "created_at": msg_count["min_ts"] or now,
                            "updated_at": now,
                            "message_count": count,
                            "first_question": first_msg["content"] if first_msg else title,
                        }]
                return threads
            finally:
                conn.close()

    def create_thread(self, session_id: str, title: Optional[str] = None) -> Dict[str, Any]:
        self.upsert_session(session_id)
        thread_id = "th_" + str(uuid.uuid4())[:8]
        now = datetime.now().isoformat()
        t_title = title or "New Conversation"
        with self._lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO chat_threads (thread_id, session_id, title, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                """, (thread_id, session_id, t_title, now, now))
                conn.commit()
                return {
                    "thread_id": thread_id,
                    "session_id": session_id,
                    "title": t_title,
                    "created_at": now,
                    "updated_at": now,
                    "message_count": 0,
                    "first_question": ""
                }
            finally:
                conn.close()

    def delete_thread(self, session_id: str, thread_id: str) -> None:
        with self._lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM messages WHERE session_id = ? AND thread_id = ?", (session_id, thread_id))
                cursor.execute("DELETE FROM chat_threads WHERE session_id = ? AND thread_id = ?", (session_id, thread_id))
                conn.commit()
            finally:
                conn.close()

    # ── MESSAGES / CONVERSATION ───────────────────────────────

    def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        audio_transcription: Optional[str] = None,
        timestamp: Optional[str] = None,
        thread_id: Optional[str] = None
    ) -> None:
        now = timestamp or datetime.now().isoformat()
        tid = thread_id or "main"
        self.upsert_session(session_id)
        with self._lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                # Ensure thread exists
                cursor.execute("SELECT title FROM chat_threads WHERE thread_id = ?", (tid,))
                t_row = cursor.fetchone()
                if not t_row:
                    initial_title = (content[:36] + ("..." if len(content) > 36 else "")) if role == "user" else "Conversation"
                    cursor.execute("""
                        INSERT INTO chat_threads (thread_id, session_id, title, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?)
                    """, (tid, session_id, initial_title, now, now))
                elif role == "user" and t_row["title"] in ("New Conversation", "General Discussion"):
                    new_title = (content[:36] + ("..." if len(content) > 36 else ""))
                    cursor.execute("UPDATE chat_threads SET title = ?, updated_at = ? WHERE thread_id = ?", (new_title, now, tid))
                else:
                    cursor.execute("UPDATE chat_threads SET updated_at = ? WHERE thread_id = ?", (now, tid))

                cursor.execute("""
                    INSERT INTO messages (session_id, thread_id, role, content, audio_transcription, timestamp)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (session_id, tid, role, content, audio_transcription, now))
                cursor.execute("UPDATE sessions SET updated_at = ? WHERE session_id = ?", (now, session_id))
                conn.commit()
            finally:
                conn.close()

    def get_history(self, session_id: str, thread_id: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                if thread_id and thread_id != "all":
                    cursor.execute(
                        "SELECT role, content, timestamp, audio_transcription, thread_id FROM messages WHERE session_id = ? AND thread_id = ? ORDER BY id ASC",
                        (session_id, thread_id)
                    )
                else:
                    cursor.execute(
                        "SELECT role, content, timestamp, audio_transcription, thread_id FROM messages WHERE session_id = ? ORDER BY id ASC",
                        (session_id,)
                    )
                return [
                    {
                        "role": r["role"],
                        "content": r["content"],
                        "timestamp": r["timestamp"],
                        "audio_transcription": r["audio_transcription"],
                        "thread_id": r["thread_id"] if "thread_id" in r.keys() else "main"
                    }
                    for r in cursor.fetchall()
                ]
            finally:
                conn.close()

    def clear_history(self, session_id: str, thread_id: Optional[str] = None) -> None:
        with self._lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                if thread_id:
                    cursor.execute("DELETE FROM messages WHERE session_id = ? AND thread_id = ?", (session_id, thread_id))
                    cursor.execute("UPDATE chat_threads SET updated_at = ? WHERE thread_id = ?", (datetime.now().isoformat(), thread_id))
                else:
                    cursor.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
                    cursor.execute("DELETE FROM chat_threads WHERE session_id = ?", (session_id,))
                cursor.execute("UPDATE sessions SET updated_at = ? WHERE session_id = ?", (datetime.now().isoformat(), session_id))
                conn.commit()
            finally:
                conn.close()

    # ── MOCK INTERVIEW ────────────────────────────────────────

    def save_mock_state(self, session_id: str, mock_state: Dict[str, Any]) -> None:
        self.upsert_session(session_id)
        now = datetime.now().isoformat()
        state_str = json.dumps(mock_state)
        interview_id = mock_state.get("interview_id") or "mock_default"
        difficulty = mock_state.get("difficulty") or "Mixed"
        role_target = mock_state.get("role_target") or "Senior ML Engineer"
        status = mock_state.get("status") or "in_progress"
        summary = mock_state.get("summary") or {}
        score = summary.get("average_score")
        verdict = summary.get("verdict")
        created_at = mock_state.get("started_at") or now

        with self._lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                # 1. Update active session pointer in mock_interviews
                cursor.execute("""
                    INSERT INTO mock_interviews (session_id, state_json, updated_at)
                    VALUES (?, ?, ?)
                    ON CONFLICT(session_id) DO UPDATE SET
                        state_json = excluded.state_json,
                        updated_at = excluded.updated_at
                """, (session_id, state_str, now))

                # 2. Persist in mock_interview_records history table
                cursor.execute("""
                    INSERT INTO mock_interview_records (
                        interview_id, session_id, difficulty, role_target, status,
                        score, verdict, state_json, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(interview_id) DO UPDATE SET
                        status = excluded.status,
                        score = excluded.score,
                        verdict = excluded.verdict,
                        state_json = excluded.state_json,
                        updated_at = excluded.updated_at
                """, (
                    interview_id, session_id, difficulty, role_target, status,
                    score, verdict, state_str, created_at, now
                ))

                cursor.execute("UPDATE sessions SET updated_at = ? WHERE session_id = ?", (now, session_id))
                conn.commit()
            finally:
                conn.close()

    def get_mock_state(self, session_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute("SELECT state_json FROM mock_interviews WHERE session_id = ?", (session_id,))
                row = cursor.fetchone()
                return json.loads(row["state_json"]) if row else None
            finally:
                conn.close()

    def get_mock_records(self, session_id: str) -> List[Dict[str, Any]]:
        """Retrieve all mock interview records for the session, sorted by updated_at DESC."""
        with self._lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT interview_id, session_id, difficulty, role_target, status,
                           score, verdict, created_at, updated_at, state_json
                    FROM mock_interview_records
                    WHERE session_id = ?
                    ORDER BY updated_at DESC
                """, (session_id,))
                records = []
                for row in cursor.fetchall():
                    try:
                        state = json.loads(row["state_json"])
                    except Exception:
                        state = {}
                    records.append({
                        "interview_id": row["interview_id"],
                        "session_id": row["session_id"],
                        "difficulty": row["difficulty"],
                        "role_target": row["role_target"],
                        "status": row["status"],
                        "score": row["score"],
                        "verdict": row["verdict"],
                        "total_questions": state.get("total_questions", len(state.get("questions", []))),
                        "answered_count": len(state.get("submissions", [])),
                        "created_at": row["created_at"],
                        "updated_at": row["updated_at"]
                    })
                return records
            finally:
                conn.close()

    def get_mock_record_by_id(self, session_id: str, interview_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a specific mock interview record by interview_id."""
        with self._lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT state_json FROM mock_interview_records
                    WHERE session_id = ? AND interview_id = ?
                """, (session_id, interview_id))
                row = cursor.fetchone()
                return json.loads(row["state_json"]) if row else None
            finally:
                conn.close()

    def delete_mock_record(self, session_id: str, interview_id: str) -> None:
        """Delete a mock interview record."""
        with self._lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute("""
                    DELETE FROM mock_interview_records
                    WHERE session_id = ? AND interview_id = ?
                """, (session_id, interview_id))
                conn.commit()
            finally:
                conn.close()

    # ── EVALUATIONS & VOICE TRANSCRIPTIONS ────────────────────

    def save_evaluation(
        self,
        session_id: str,
        question_id: str,
        score: Optional[float],
        verdict: Optional[str],
        data: Dict[str, Any]
    ) -> None:
        self.upsert_session(session_id)
        now = datetime.now().isoformat()
        with self._lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO evaluations (session_id, question_id, score, verdict, data_json, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (session_id, question_id, score, verdict, json.dumps(data), now))
                conn.commit()
            finally:
                conn.close()

    def save_voice_transcription(
        self,
        session_id: str,
        transcription_text: str,
        audio_format: str = "audio/webm"
    ) -> int:
        self.upsert_session(session_id)
        now = datetime.now().isoformat()
        with self._lock:
            conn = self._get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO voice_transcriptions (session_id, transcription_text, audio_format, created_at)
                    VALUES (?, ?, ?, ?)
                """, (session_id, transcription_text, audio_format, now))
                conn.commit()
                return cursor.lastrowid
            finally:
                conn.close()

    # ── NORMALIZED LEARNING / RAG STORAGE ────────────────────────────────

    def upsert_question(self, question: Dict[str, Any]) -> None:
        """Persist the question needed by normalized attempt foreign keys."""
        now = datetime.now().isoformat()
        with self._lock:
            conn = self._get_connection()
            try:
                conn.execute("""
                    INSERT INTO questions (
                        question_id, topic, subtopic, difficulty, question_type,
                        prompt, source_file, rubric_json, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(question_id) DO UPDATE SET
                        topic = excluded.topic,
                        subtopic = excluded.subtopic,
                        difficulty = excluded.difficulty,
                        question_type = excluded.question_type,
                        prompt = excluded.prompt,
                        source_file = excluded.source_file,
                        rubric_json = excluded.rubric_json,
                        updated_at = excluded.updated_at
                """, (
                    question["id"],
                    question.get("topic", "General"),
                    question.get("subtopic", "General"),
                    question.get("difficulty", "Mid"),
                    question.get("type", "written"),
                    question.get("question", ""),
                    question.get("source_file"),
                    json.dumps(question.get("rubric", {})),
                    now,
                    now,
                ))
                conn.commit()
            finally:
                conn.close()

    def save_interview_attempt(self, session_id: str, mock_state: Dict[str, Any]) -> None:
        now = datetime.now().isoformat()
        status = mock_state.get("status", "in_progress")
        with self._lock:
            conn = self._get_connection()
            try:
                conn.execute("""
                    INSERT INTO interview_attempts (
                        attempt_id, session_id, status, role_target, difficulty,
                        total_questions, started_at, completed_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(attempt_id) DO UPDATE SET
                        status = excluded.status,
                        role_target = excluded.role_target,
                        difficulty = excluded.difficulty,
                        total_questions = excluded.total_questions,
                        completed_at = excluded.completed_at
                """, (
                    mock_state.get("interview_id"),
                    session_id,
                    status,
                    mock_state.get("role_target"),
                    mock_state.get("difficulty"),
                    mock_state.get("total_questions", 0),
                    mock_state.get("started_at", now),
                    mock_state.get("completed_at"),
                ))
                conn.commit()
            finally:
                conn.close()

    def save_question_attempt(
        self,
        attempt_id: str,
        question_id: str,
        attempt_number: int,
        answer_text: str,
        evaluation: Optional[Dict[str, Any]],
        needs_review: bool,
        submitted_at: str,
    ) -> int:
        with self._lock:
            conn = self._get_connection()
            try:
                cursor = conn.execute("""
                    INSERT INTO question_attempts (
                        attempt_id, question_id, attempt_number, answer_text,
                        overall_score, evaluation_json, needs_review, submitted_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    attempt_id,
                    question_id,
                    attempt_number,
                    answer_text,
                    evaluation.get("overall_score") if evaluation else None,
                    json.dumps(evaluation) if evaluation else None,
                    1 if needs_review else 0,
                    submitted_at,
                ))
                conn.commit()
                return int(cursor.lastrowid)
            finally:
                conn.close()

    def save_hint(
        self,
        session_id: str,
        question_id: str,
        hint_number: int,
        hint_text: str,
        requested_at: str,
        question_attempt_id: Optional[int] = None,
    ) -> int:
        with self._lock:
            conn = self._get_connection()
            try:
                cursor = conn.execute("""
                    INSERT INTO hints (
                        question_attempt_id, session_id, question_id,
                        hint_number, hint_text, requested_at
                    ) VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    question_attempt_id,
                    session_id,
                    question_id,
                    hint_number,
                    hint_text,
                    requested_at,
                ))
                conn.commit()
                return int(cursor.lastrowid)
            finally:
                conn.close()

    def upsert_student_progress(
        self,
        session_id: str,
        question_id: str,
        attempts_count: int,
        best_score: Optional[float],
        hints_used: int,
        needs_review: bool,
        last_attempted_at: str,
    ) -> None:
        with self._lock:
            conn = self._get_connection()
            try:
                conn.execute("""
                    INSERT INTO student_progress (
                        session_id, question_id, attempts_count, best_score,
                        hints_used, needs_review, last_attempted_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(session_id, question_id) DO UPDATE SET
                        attempts_count = excluded.attempts_count,
                        best_score = CASE
                            WHEN student_progress.best_score IS NULL THEN excluded.best_score
                            WHEN excluded.best_score IS NULL THEN student_progress.best_score
                            WHEN excluded.best_score > student_progress.best_score THEN excluded.best_score
                            ELSE student_progress.best_score
                        END,
                        hints_used = excluded.hints_used,
                        needs_review = excluded.needs_review,
                        last_attempted_at = excluded.last_attempted_at
                """, (
                    session_id,
                    question_id,
                    attempts_count,
                    best_score,
                    hints_used,
                    1 if needs_review else 0,
                    last_attempted_at,
                ))
                conn.commit()
            finally:
                conn.close()
