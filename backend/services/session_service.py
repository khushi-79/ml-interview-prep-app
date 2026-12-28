"""
Session management service: scopes chat conversation history
and mock interview states by session_id using SQLite database storage.
"""

import json
import os
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path

from config import SESSIONS_DIR, DEFAULT_SESSION_ID, MAX_HISTORY_PAIRS
from services.db_service import DatabaseService
from storage.protocols import SessionStore
from storage.factory import create_session_repository


class SessionService:
    def __init__(
        self,
        sessions_dir: Optional[Path] = None,
        repository: Optional[SessionStore] = None,
    ):
        self.sessions_dir = Path(sessions_dir) if sessions_dir else SESSIONS_DIR
        try:
            self.sessions_dir.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        db_path = self.sessions_dir / "corecheck.db"
        self.repository = repository or create_session_repository(db_path=db_path)
        # Backward-compatible alias for existing routes and integrations. New
        # code should depend on `repository` instead of this SQLite-era name.
        self.db = self.repository
        # In-memory fast cache
        self._cache: Dict[str, Dict[str, Any]] = {}

    def _get_legacy_session_path(self, session_id: str) -> Path:
        safe_id = "".join(c for c in session_id if c.isalnum() or c in ("-", "_"))
        if not safe_id:
            safe_id = DEFAULT_SESSION_ID
        return self.sessions_dir / f"{safe_id}.json"

    def get_or_create_session(self, session_id: Optional[str] = None) -> Dict[str, Any]:
        """Fetch an existing session by ID or create a new session state in SQLite."""
        if not session_id:
            session_id = str(uuid.uuid4())

        if session_id in self._cache:
            return self._cache[session_id]

        # 1. Try SQLite DB
        db_session = self.db.get_session(session_id)
        if db_session:
            self._cache[session_id] = db_session
            return db_session

        # 2. Check for legacy JSON file and migrate to DB
        legacy_path = self._get_legacy_session_path(session_id)
        if legacy_path.exists():
            try:
                with open(legacy_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.db.upsert_session(session_id, metadata=data.get("metadata", {}))
                    for msg in data.get("history", []):
                        self.db.add_message(
                            session_id=session_id,
                            role=msg.get("role", "user"),
                            content=msg.get("content", ""),
                            timestamp=msg.get("timestamp")
                        )
                    if data.get("mock_interview"):
                        self.db.save_mock_state(session_id, data["mock_interview"])
                    migrated = self.db.get_session(session_id)
                    if migrated:
                        self._cache[session_id] = migrated
                        return migrated
            except Exception:
                pass

        # 3. Create fresh session in DB
        self.db.upsert_session(session_id)
        fresh = self.db.get_session(session_id) or {
            "session_id": session_id,
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
            "history": [],
            "mock_interview": None,
        }
        self._cache[session_id] = fresh
        return fresh

    def save_session(self, session_data: Dict[str, Any]) -> None:
        """Persist session data to SQLite database and cache."""
        session_id = session_data.get("session_id", DEFAULT_SESSION_ID)
        session_data["updated_at"] = datetime.now().isoformat()
        self._cache[session_id] = session_data

        self.db.upsert_session(session_id, metadata=session_data.get("metadata", {}))
        if "mock_interview" in session_data and session_data["mock_interview"] is not None:
            self.db.save_mock_state(session_id, session_data["mock_interview"])

        # Also maintain legacy JSON sync for filesystem backups if needed
        legacy_path = self._get_legacy_session_path(session_id)
        try:
            with open(legacy_path, "w", encoding="utf-8") as f:
                json.dump(session_data, f, indent=2)
        except Exception as e:
            pass

    # ── CONVERSATION HISTORY & THREAD METHODS ───────────────────

    def get_threads(self, session_id: str) -> List[Dict[str, Any]]:
        """Retrieve all chat threads for the session."""
        return self.db.get_threads(session_id)

    def create_thread(self, session_id: str, title: Optional[str] = None) -> Dict[str, Any]:
        """Create a new chat thread under the session."""
        return self.db.create_thread(session_id, title)

    def delete_thread(self, session_id: str, thread_id: str) -> None:
        """Delete a chat thread and its messages."""
        self.db.delete_thread(session_id, thread_id)

    def add_turn(
        self,
        session_id: str,
        user_content: str,
        assistant_content: str,
        audio_transcription: Optional[str] = None,
        thread_id: Optional[str] = None
    ) -> None:
        """Add a completed (user, assistant) turn to the SQLite session history."""
        now = datetime.now().isoformat()
        self.db.add_message(
            session_id=session_id,
            role="user",
            content=user_content,
            audio_transcription=audio_transcription,
            timestamp=now,
            thread_id=thread_id
        )
        self.db.add_message(
            session_id=session_id,
            role="assistant",
            content=assistant_content,
            timestamp=now,
            thread_id=thread_id
        )

        # Refresh cache
        refreshed = self.db.get_session(session_id)
        if refreshed:
            self._cache[session_id] = refreshed

    def get_history(self, session_id: str, thread_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Retrieve conversation history for the session (and optional thread) from SQLite."""
        return self.db.get_history(session_id, thread_id=thread_id)

    def get_trimmed_history_for_llm(self, session_id: str, thread_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Return history formatted and trimmed for the LLM.
        Enforces user/model alternation and trims to last MAX_HISTORY_PAIRS.
        """
        history = self.get_history(session_id, thread_id=thread_id)
        raw = []
        for msg in history:
            role = "model" if msg["role"] == "assistant" else msg["role"]
            raw.append({"role": role, "parts": [{"text": msg["content"]}]})

        sanitized = []
        for msg in raw:
            if not sanitized:
                if msg["role"] == "user":
                    sanitized.append(msg)
            else:
                if msg["role"] != sanitized[-1]["role"]:
                    sanitized.append(msg)
                else:
                    sanitized[-1] = msg

        if sanitized and sanitized[-1]["role"] == "user":
            sanitized.pop()

        max_items = MAX_HISTORY_PAIRS * 2
        trimmed = sanitized[-max_items:] if len(sanitized) > max_items else sanitized

        while trimmed and trimmed[0]["role"] != "user":
            trimmed.pop(0)

        return trimmed

    def clear_history(self, session_id: str, thread_id: Optional[str] = None) -> None:
        """Clear conversation history for this specific session/thread in SQLite."""
        self.db.clear_history(session_id, thread_id=thread_id)
        if session_id in self._cache and not thread_id:
            self._cache[session_id]["history"] = []
        legacy_path = self._get_legacy_session_path(session_id)
        if legacy_path.exists():
            try:
                session = self.get_or_create_session(session_id)
                session["history"] = []
                with open(legacy_path, "w", encoding="utf-8") as f:
                    json.dump(session, f, indent=2)
            except Exception:
                pass

    # ── MOCK INTERVIEW SESSION STATE METHODS ────────────────────

    def start_mock_interview(
        self,
        session_id: str,
        questions: List[Dict[str, Any]],
        role_target: str = "Senior ML Engineer",
        difficulty: Optional[str] = None
    ) -> Dict[str, Any]:
        """Initialize a structured mock interview session in SQLite."""
        mock_state = {
            "interview_id": str(uuid.uuid4())[:8],
            "role_target": role_target,
            "difficulty": difficulty or "Mixed",
            "status": "in_progress",  # "in_progress" | "completed"
            "current_index": 0,
            "total_questions": len(questions),
            "questions": questions,
            "submissions": [],
            "attempts_by_question": {},
            "hint_counts": {},
            "needs_review_questions": [],
            "started_at": datetime.now().isoformat(),
            "completed_at": None,
        }
        self.db.save_mock_state(session_id, mock_state)
        self.db.save_interview_attempt(session_id, mock_state)
        session = self.get_or_create_session(session_id)
        session["mock_interview"] = mock_state
        self.save_session(session)
        return mock_state

    def get_mock_state(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get the active mock interview state for a session from SQLite."""
        mock = self.db.get_mock_state(session_id)
        if mock:
            return mock
        session = self.get_or_create_session(session_id)
        return session.get("mock_interview")

    def get_mock_history(self, session_id: str) -> List[Dict[str, Any]]:
        """Get all past mock interviews taken in this session."""
        return self.db.get_mock_records(session_id)

    def get_mock_by_id(self, session_id: str, interview_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific past mock interview by interview_id."""
        return self.db.get_mock_record_by_id(session_id, interview_id)

    def delete_mock_interview(self, session_id: str, interview_id: str) -> None:
        """Delete a past mock interview record."""
        self.db.delete_mock_record(session_id, interview_id)

    def record_mock_answer(
        self,
        session_id: str,
        question_id: str,
        user_answer: str,
        evaluation: Optional[Dict[str, Any]] = None,
        stay_on_question: bool = False,
        needs_review: bool = False,
    ) -> Dict[str, Any]:
        """Record an answer and optional evaluation for the current mock question."""
        session = self.get_or_create_session(session_id)
        mock = self.get_mock_state(session_id)
        if not mock or mock.get("status") != "in_progress":
            mock = self.start_mock_interview(session_id=session_id, questions=[])

        curr_idx = mock["current_index"]
        questions = mock.get("questions", [])
        attempts = mock.setdefault("attempts_by_question", {})
        attempt_number = int(attempts.get(question_id, 0)) + 1
        attempts[question_id] = attempt_number
        if not stay_on_question:
            submitted_index = next(
                (index for index, question in enumerate(questions)
                 if question.get("id") == question_id),
                curr_idx,
            )
            curr_idx = max(curr_idx, submitted_index)
            mock["current_index"] = curr_idx

        submission = {
            "question_index": curr_idx,
            "question_id": question_id,
            "user_answer": user_answer,
            "evaluation": evaluation,
            "attempt_number": attempt_number,
            "hints_used": mock.setdefault("hint_counts", {}).get(question_id, 0),
            "needs_review": needs_review,
            "submitted_at": datetime.now().isoformat(),
        }
        mock["submissions"].append(submission)
        self.db.upsert_question(next(
            (question for question in questions if question.get("id") == question_id),
            {"id": question_id, "question": question_id},
        ))
        submitted_at = submission["submitted_at"]
        self.db.save_interview_attempt(session_id, mock)
        self.db.save_question_attempt(
            attempt_id=mock["interview_id"],
            question_id=question_id,
            attempt_number=attempt_number,
            answer_text=user_answer,
            evaluation=evaluation,
            needs_review=needs_review,
            submitted_at=submitted_at,
        )
        score = evaluation.get("overall_score") if evaluation else None
        self.db.upsert_student_progress(
            session_id=session_id,
            question_id=question_id,
            attempts_count=attempt_number,
            best_score=score,
            hints_used=mock.setdefault("hint_counts", {}).get(question_id, 0),
            needs_review=needs_review,
            last_attempted_at=submitted_at,
        )
        if needs_review and question_id not in mock.setdefault("needs_review_questions", []):
            mock["needs_review_questions"].append(question_id)

        if stay_on_question and curr_idx < len(questions):
            mock["current_index"] = curr_idx
        elif curr_idx + 1 < len(questions):
            mock["current_index"] += 1
        else:
            mock["status"] = "completed"
            mock["completed_at"] = datetime.now().isoformat()

            # Compute session summary report
            evals = [s.get("evaluation") for s in mock["submissions"] if s.get("evaluation")]
            if evals:
                scores = [e.get("overall_score", 0.0) for e in evals]
                avg_score = round(sum(scores) / len(scores), 1)

                tech_accs = [e.get("breakdown", {}).get("technical_accuracy", 0.0) for e in evals]
                key_covs = [e.get("breakdown", {}).get("key_concepts_coverage", 0.0) for e in evals]
                tradeoffs = [e.get("breakdown", {}).get("tradeoffs_and_edge_cases", 0.0) for e in evals]
                clarities = [e.get("breakdown", {}).get("communication_clarity", 0.0) for e in evals]

                if avg_score >= 9.0:
                    verdict = "Strong Pass (Staff Level)"
                    score_rank = "Production-Ready (Staff Level)"
                    rank_tier = "Staff"
                elif avg_score >= 7.5:
                    verdict = "Pass (Senior Level)"
                    score_rank = "Production-Ready (Senior Level)"
                    rank_tier = "Senior"
                elif avg_score >= 6.0:
                    verdict = "Borderline Pass (Mid Level)"
                    score_rank = "Applied (Mid Level)"
                    rank_tier = "Mid"
                else:
                    verdict = "Needs Improvement"
                    score_rank = "Foundation (Developing)"
                    rank_tier = "Foundation"

                mock["summary"] = {
                    "average_score": avg_score,
                    "verdict": verdict,
                    "score_rank": score_rank,
                    "rank_tier": rank_tier,
                    "total_answered": len(mock["submissions"]),
                    "passed_count": sum(1 for sc in scores if sc >= 7.0),
                    "breakdown_averages": {
                        "technical_accuracy": round(sum(tech_accs) / max(len(tech_accs), 1), 1),
                        "key_concepts_coverage": round(sum(key_covs) / max(len(key_covs), 1), 1),
                        "tradeoffs_and_edge_cases": round(sum(tradeoffs) / max(len(tradeoffs), 1), 1),
                        "communication_clarity": round(sum(clarities) / max(len(clarities), 1), 1),
                    }
                }

        self.db.save_mock_state(session_id, mock)
        self.db.save_interview_attempt(session_id, mock)
        session["mock_interview"] = mock
        self.save_session(session)
        return mock

    def record_mock_hint(self, session_id: str, question_id: str) -> Dict[str, Any]:
        """Record and return the next deterministic hint for the current question."""
        mock = self.get_mock_state(session_id)
        if not mock or mock.get("status") != "in_progress":
            raise ValueError("No active mock interview found")

        questions = mock.get("questions", [])
        question = next((q for q in questions if q.get("id") == question_id), None)
        if not question:
            raise ValueError(f"Question '{question_id}' is not part of this interview")

        hints = mock.setdefault("hint_counts", {})
        hint_number = int(hints.get(question_id, 0)) + 1
        if hint_number > 3:
            raise ValueError("You have used all three hints for this question")
        hints[question_id] = hint_number

        concepts = question.get("rubric", {}).get("key_concepts", [])
        concept_text = " ".join(str(item) for item in concepts[:hint_number])
        hint = (
            "Start by explaining the main purpose of this concept."
            if not concept_text else
            f"Focus on this idea: {concept_text}"
        )
        self.db.upsert_question(question)
        self.db.save_hint(
            session_id=session_id,
            question_id=question_id,
            hint_number=hint_number,
            hint_text=hint,
            requested_at=datetime.now().isoformat(),
        )
        self.db.save_mock_state(session_id, mock)
        session = self.get_or_create_session(session_id)
        session["mock_interview"] = mock
        self.save_session(session)
        return {
            "hint": hint,
            "hint_number": hint_number,
            "hints_remaining": 3 - hint_number,
        }


# Global singleton service instance
session_service = SessionService()
