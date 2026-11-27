"""
Question bank service: loads, indexes, filters, and assembles
practice drills and structured mock interviews.
"""

import json
import random
from pathlib import Path
from typing import Dict, List, Optional, Any

from config import QUESTIONS_DIR


class QuestionService:
    def __init__(self, questions_dir: Optional[Path] = None):
        self.questions_dir = Path(questions_dir) if questions_dir else QUESTIONS_DIR
        self._questions: List[Dict[str, Any]] = []
        self._questions_by_id: Dict[str, Dict[str, Any]] = {}
        self.load_questions()

    def load_questions(self) -> None:
        """Load all question JSON files from the questions directory."""
        self._questions = []
        self._questions_by_id = {}

        if not self.questions_dir.exists():
            print(f"Warning: Questions directory does not exist: {self.questions_dir}")
            return

        json_files = sorted(self.questions_dir.glob("*.json"))
        for file_path in json_files:
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        for q in data:
                            self._validate_and_index_question(q, file_path.name)
            except Exception as e:
                print(f"Error loading questions from {file_path}: {e}")

        print(f"Loaded {len(self._questions)} questions across {len(self.get_topics())} topics.")

    def _validate_and_index_question(self, q: Dict[str, Any], source_file: str) -> None:
        """Validate required fields and index question."""
        required = ["id", "topic", "subtopic", "difficulty", "question", "rubric"]
        for field in required:
            if field not in q:
                print(f"Warning: Skipping malformed question in {source_file}: missing '{field}'")
                return

        # Ensure rubric has key_concepts
        if not isinstance(q.get("rubric"), dict) or "key_concepts" not in q["rubric"]:
            q["rubric"] = {
                "key_concepts": q.get("rubric", {}).get("key_concepts", []),
                "trade_offs_and_edge_cases": q.get("rubric", {}).get("trade_offs_and_edge_cases", []),
                "minimum_passing_score": q.get("rubric", {}).get("minimum_passing_score", 7)
            }

        q["source_file"] = source_file
        self._questions.append(q)
        self._questions_by_id[q["id"]] = q

    def get_topics(self) -> List[Dict[str, Any]]:
        """Return distinct topics with subtopics and counts."""
        topic_map: Dict[str, Dict[str, Any]] = {}
        for q in self._questions:
            topic = q.get("topic", "General")
            subtopic = q.get("subtopic", "General")

            if topic not in topic_map:
                topic_map[topic] = {
                    "topic": topic,
                    "subtopics": set(),
                    "question_count": 0,
                    "difficulties": set()
                }

            topic_map[topic]["subtopics"].add(subtopic)
            topic_map[topic]["difficulties"].add(q.get("difficulty", "Mid"))
            topic_map[topic]["question_count"] += 1

        result = []
        for t, data in topic_map.items():
            result.append({
                "topic": t,
                "subtopics": sorted(list(data["subtopics"])),
                "difficulties": sorted(list(data["difficulties"])),
                "question_count": data["question_count"]
            })
        return sorted(result, key=lambda x: x["topic"])

    def get_questions(
        self,
        topic: Optional[str] = None,
        subtopic: Optional[str] = None,
        difficulty: Optional[str] = None,
        tag: Optional[str] = None,
        search: Optional[str] = None,
        include_answers: bool = False
    ) -> List[Dict[str, Any]]:
        """Filter questions based on query parameters."""
        results = []
        search_lower = search.lower().strip() if search else None

        for q in self._questions:
            if topic and q.get("topic", "").lower() != topic.lower():
                continue
            if subtopic and q.get("subtopic", "").lower() != subtopic.lower():
                continue
            if difficulty and q.get("difficulty", "").lower() != difficulty.lower():
                continue
            if tag and tag.lower() not in [t.lower() for t in q.get("tags", [])]:
                continue
            if search_lower:
                text_to_search = f"{q.get('question', '')} {q.get('subtopic', '')} {' '.join(q.get('tags', []))}".lower()
                if search_lower not in text_to_search:
                    continue

            # Clone and optionally sanitize ideal answer/rubric for practice mode
            sanitized = dict(q)
            if not include_answers:
                # Still provide rubric criteria names/topics but omit full ideal solution
                sanitized.pop("ideal_answer", None)

            results.append(sanitized)

        return results

    def get_question_by_id(self, question_id: str, include_answer: bool = True) -> Optional[Dict[str, Any]]:
        """Fetch a single question by ID."""
        q = self._questions_by_id.get(question_id)
        if not q:
            return None
        res = dict(q)
        if not include_answer:
            res.pop("ideal_answer", None)
        return res

    def get_random_question(
        self,
        topic: Optional[str] = None,
        difficulty: Optional[str] = None,
        include_answer: bool = False
    ) -> Optional[Dict[str, Any]]:
        """Fetch a single random question matching criteria."""
        candidates = self.get_questions(topic=topic, difficulty=difficulty, include_answers=include_answer)
        if not candidates:
            return None
        return random.choice(candidates)

    def generate_mock_interview(
        self,
        role_target: str = "Senior ML Engineer",
        num_questions: int = 3,
        difficulty: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Assemble a structured interview question sequence.
        Stage 1: Warmup & Core ML/DL Fundamentals
        Stage 2: Deep Dive / Architecture (Transformers, LLMs, Attention)
        Stage 3: Backend / Distributed Systems / ML System Design
        Optionally filtered by difficulty (Basic, Mid, Senior, Staff).
        """
        if len(self._questions) == 0:
            return []

        base_pool = self._questions
        if difficulty and difficulty.strip().lower() not in ("all", ""):
            diff_filtered = [q for q in self._questions if q.get("difficulty", "").strip().lower() == difficulty.strip().lower()]
            if len(diff_filtered) >= num_questions:
                base_pool = diff_filtered

        selected: List[Dict[str, Any]] = []

        # Categorize candidates
        fund_pool = [q for q in base_pool if q.get("topic") in ("ML Fundamentals", "Deep Learning / CV / NLP")]
        llm_pool = [q for q in base_pool if q.get("topic") == "LLMs / RAG / Agents"]
        sys_pool = [q for q in base_pool if q.get("topic") in ("Backend, APIs & Data Systems", "System Design & MLOps")]

        # Stage 1: Fundamentals / Theory
        if fund_pool:
            selected.append(random.choice(fund_pool))

        # Stage 2: LLMs / RAG / Architecture
        if llm_pool:
            candidates = [q for q in llm_pool if q not in selected]
            if candidates:
                selected.append(random.choice(candidates))

        # Stage 3: Backend / System Design
        if sys_pool:
            candidates = [q for q in sys_pool if q not in selected]
            if candidates:
                selected.append(random.choice(candidates))

        # Fill remaining if needed
        all_pool = [q for q in base_pool if q not in selected]
        random.shuffle(all_pool)
        while len(selected) < num_questions and all_pool:
            selected.append(all_pool.pop())

        # If base_pool didn't have enough, fill from global pool
        if len(selected) < num_questions:
            fallback_pool = [q for q in self._questions if q not in selected]
            random.shuffle(fallback_pool)
            while len(selected) < num_questions and fallback_pool:
                selected.append(fallback_pool.pop())

        # Clean sanitized copy for the interview (keep rubric for server evaluation, but don't expose ideal_answer initially)
        return selected[:num_questions]


# Global singleton instance
question_service = QuestionService()
