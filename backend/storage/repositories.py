"""Repository adapters hiding the current SQLite implementation."""

from pathlib import Path
from typing import Any, Dict, List, Optional

from services.db_service import DatabaseService
from storage.protocols import SessionStore


class SQLiteSessionRepository(SessionStore):
    """SessionStore backed by SQLite.

    The service layer depends on this contract rather than constructing or
    querying SQLite directly. A PostgreSQL adapter can implement the same
    contract in a later phase.
    """

    def __init__(self, db_path: Optional[Path] = None, database: Optional[DatabaseService] = None):
        self._database = database or DatabaseService(db_path=db_path)

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        return self._database.get_session(session_id)

    def upsert_session(self, session_id: str, metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        return self._database.upsert_session(session_id, metadata)

    def get_threads(self, session_id: str) -> List[Dict[str, Any]]:
        return self._database.get_threads(session_id)

    def create_thread(self, session_id: str, title: Optional[str] = None) -> Dict[str, Any]:
        return self._database.create_thread(session_id, title)

    def delete_thread(self, session_id: str, thread_id: str) -> None:
        self._database.delete_thread(session_id, thread_id)

    def add_message(self, session_id: str, role: str, content: str, **kwargs: Any) -> None:
        self._database.add_message(session_id, role, content, **kwargs)

    def get_history(self, session_id: str, thread_id: Optional[str] = None) -> List[Dict[str, Any]]:
        return self._database.get_history(session_id, thread_id)

    def clear_history(self, session_id: str, thread_id: Optional[str] = None) -> None:
        self._database.clear_history(session_id, thread_id)

    def save_mock_state(self, session_id: str, mock_state: Dict[str, Any]) -> None:
        self._database.save_mock_state(session_id, mock_state)

    def get_mock_state(self, session_id: str) -> Optional[Dict[str, Any]]:
        return self._database.get_mock_state(session_id)

    def get_mock_records(self, session_id: str) -> List[Dict[str, Any]]:
        return self._database.get_mock_records(session_id)

    def get_mock_record_by_id(self, session_id: str, interview_id: str) -> Optional[Dict[str, Any]]:
        return self._database.get_mock_record_by_id(session_id, interview_id)

    def delete_mock_record(self, session_id: str, interview_id: str) -> None:
        self._database.delete_mock_record(session_id, interview_id)

    def save_evaluation(self, **kwargs: Any) -> int:
        return self._database.save_evaluation(**kwargs)

    def save_voice_transcription(self, **kwargs: Any) -> int:
        return self._database.save_voice_transcription(**kwargs)

    def upsert_question(self, question: Dict[str, Any]) -> None:
        self._database.upsert_question(question)

    def save_interview_attempt(self, session_id: str, mock_state: Dict[str, Any]) -> None:
        self._database.save_interview_attempt(session_id, mock_state)

    def save_question_attempt(self, **kwargs: Any) -> int:
        return self._database.save_question_attempt(**kwargs)

    def save_hint(self, **kwargs: Any) -> int:
        return self._database.save_hint(**kwargs)

    def upsert_student_progress(self, **kwargs: Any) -> None:
        self._database.upsert_student_progress(**kwargs)

    def upsert_document(self, **kwargs: Any) -> None:
        self._database.upsert_document(**kwargs)

    def upsert_document_chunk(self, **kwargs: Any) -> None:
        self._database.upsert_document_chunk(**kwargs)

    @property
    def database(self) -> DatabaseService:
        """Expose the adapter only for controlled migration/debugging."""
        return self._database
