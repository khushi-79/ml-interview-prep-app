"""
Session management service: scopes chat conversation history
and mock interview states by session_id.
"""

import json
import os
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path

from config import SESSIONS_DIR, DEFAULT_SESSION_ID, MAX_HISTORY_PAIRS


class SessionService:
    def __init__(self, sessions_dir: Optional[Path] = None):
        self.sessions_dir = Path(sessions_dir) if sessions_dir else SESSIONS_DIR
        self.sessions_dir.mkdir(parents=True, exist_ok=True)
        # In-memory fast cache
        self._cache: Dict[str, Dict[str, Any]] = {}

    def _get_session_path(self, session_id: str) -> Path:
        safe_id = "".join(c for c in session_id if c.isalnum() or c in ("-", "_"))
        if not safe_id:
            safe_id = DEFAULT_SESSION_ID
        return self.sessions_dir / f"{safe_id}.json"

    def get_or_create_session(self, session_id: Optional[str] = None) -> Dict[str, Any]:
        """Fetch an existing session by ID or create a new session state."""
        if not session_id:
            session_id = str(uuid.uuid4())

        if session_id in self._cache:
            return self._cache[session_id]

        file_path = self._get_session_path(session_id)
        if file_path.exists():
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self._cache[session_id] = data
                    return data
            except Exception:
                pass

        new_session = {
            "session_id": session_id,
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
            "history": [],
            "mock_interview": None,
        }
        self.save_session(new_session)
        return new_session

    def save_session(self, session_data: Dict[str, Any]) -> None:
        """Persist session data to disk and cache."""
        session_id = session_data.get("session_id", DEFAULT_SESSION_ID)
        session_data["updated_at"] = datetime.now().isoformat()
        self._cache[session_id] = session_data

        file_path = self._get_session_path(session_id)
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(session_data, f, indent=2)
        except Exception as e:
            print(f"Warning: Failed to persist session {session_id} to file: {e}")

    # ── CONVERSATION HISTORY METHODS ────────────────────────────

    def add_turn(self, session_id: str, user_content: str, assistant_content: str) -> None:
        """Add a completed (user, assistant) turn to the session history."""
        session = self.get_or_create_session(session_id)
        now = datetime.now().isoformat()

        session["history"].append({
            "role": "user",
            "content": user_content,
            "timestamp": now
        })
        session["history"].append({
            "role": "assistant",
            "content": assistant_content,
            "timestamp": now
        })
        self.save_session(session)

    def get_history(self, session_id: str) -> List[Dict[str, str]]:
        """Retrieve full conversation history for the session."""
        session = self.get_or_create_session(session_id)
        return session.get("history", [])

    def get_trimmed_history_for_llm(self, session_id: str) -> List[Dict[str, Any]]:
        """
        Return history formatted and trimmed for the LLM.
        Enforces user/model alternation and trims to last MAX_HISTORY_PAIRS.
        """
        history = self.get_history(session_id)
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

    def clear_history(self, session_id: str) -> None:
        """Clear conversation history for this specific session."""
        session = self.get_or_create_session(session_id)
        session["history"] = []
        self.save_session(session)

    # ── MOCK INTERVIEW SESSION STATE METHODS ────────────────────

    def start_mock_interview(
        self,
        session_id: str,
        questions: List[Dict[str, Any]],
        role_target: str = "Senior ML Engineer"
    ) -> Dict[str, Any]:
        """Initialize a structured mock interview session."""
        session = self.get_or_create_session(session_id)

        mock_state = {
            "interview_id": str(uuid.uuid4())[:8],
            "role_target": role_target,
            "status": "in_progress",  # "in_progress" | "completed"
            "current_index": 0,
            "total_questions": len(questions),
            "questions": questions,
            "submissions": [],
            "started_at": datetime.now().isoformat(),
            "completed_at": None,
        }
        session["mock_interview"] = mock_state
        self.save_session(session)
        return mock_state

    def get_mock_state(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get the active mock interview state for a session."""
        session = self.get_or_create_session(session_id)
        return session.get("mock_interview")

    def record_mock_answer(
        self,
        session_id: str,
        question_id: str,
        user_answer: str,
        evaluation: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Record an answer and optional evaluation for the current mock question."""
        session = self.get_or_create_session(session_id)
        mock = session.get("mock_interview")
        if not mock or mock.get("status") != "in_progress":
            # Auto-initialize staged mock interview if not active (e.g. server restarted)
            mock = self.start_mock_interview(session_id=session_id)

        curr_idx = mock["current_index"]
        questions = mock.get("questions", [])

        submission = {
            "question_index": curr_idx,
            "question_id": question_id,
            "user_answer": user_answer,
            "evaluation": evaluation,
            "submitted_at": datetime.now().isoformat(),
        }
        mock["submissions"].append(submission)

        # Advance to next question or complete
        if curr_idx + 1 < len(questions):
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

        session["mock_interview"] = mock
        self.save_session(session)
        return mock


# Global singleton service instance
session_service = SessionService()
