"""
Evaluation Service: Grades candidate answers against question rubrics,
incorporates grounded RAG context, and produces structured evaluation scorecards.
"""

import json
import re
from typing import Dict, List, Optional, Any

from config import GEMINI_MODEL
from services.gemini_service import gemini_service
from services.question_service import question_service
from services.rag_service import rag_service


EVALUATION_SYSTEM_PROMPT = """You are a Principal ML & Backend Staff Interviewer evaluating a candidate's response.
You must grade the candidate rigorously against the provided QUESTION, RUBRIC, and GROUNDED REFERENCE MATERIALS.

You MUST respond strictly with a valid JSON object matching the exact schema below, with no markdown formatting or commentary outside the JSON:

{
  "overall_score": 8.5,
  "verdict": "Pass (Senior Level)",
  "breakdown": {
    "technical_accuracy": 9,
    "key_concepts_coverage": 8,
    "tradeoffs_and_edge_cases": 8,
    "communication_clarity": 9
  },
  "strengths": [
    "Specific technical points the candidate got right"
  ],
  "missing_concepts": [
    "Required concepts from the rubric the candidate omitted or explained poorly"
  ],
  "misconceptions_or_errors": [
    "Any factual mistakes, misconceptions, or hand-waving"
  ],
  "follow_up_question": "A challenging technical follow-up probing deeper on their weak points or system trade-offs",
  "model_exemplar_answer": "A concise, high-scoring model answer"
}

Scoring criteria (each 0 to 10):
- technical_accuracy: Factual correctness of equations, mechanisms, and algorithmic behavior.
- key_concepts_coverage: How many core points from the rubric were explicitly explained.
- tradeoffs_and_edge_cases: Did they address scaling, bottlenecks (memory bandwidth, compute, network), failure modes, or hardware constraints?
- communication_clarity: Structured, concise, direct communication suitable for a senior technical interview.

Verdicts:
- 9.0 - 10.0: "Strong Pass (Staff Level)"
- 7.5 - 8.9: "Pass (Senior Level)"
- 6.0 - 7.4: "Borderline Pass (Mid Level)"
- 0.0 - 5.9: "Needs Improvement"
"""


class EvaluationService:
    def __init__(self, gemini=None, questions=None, rag=None):
        """Create an evaluator with injectable provider dependencies."""
        self._gemini = gemini or gemini_service
        self._questions = questions or question_service
        self._rag = rag or rag_service

    def evaluate_answer(
        self,
        question_id: str,
        user_answer: str = "",
        session_id: Optional[str] = None,
        revealed_answer: bool = False,
        selected_option: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Evaluate candidate's answer against question rubric, MCQ choice, or revealed answer state.
        Returns a structured evaluation dict.
        """
        user_answer = (user_answer or "").strip()
        q_obj = self._questions.get_question_by_id(question_id, include_answer=True)
        if not q_obj:
            raise ValueError(f"Question '{question_id}' not found")

        # 1. Handle Revealed Answer / Study Mode (when user peeked at model answer before submitting)
        if revealed_answer and not user_answer and not selected_option:
            return {
                "overall_score": 0.0,
                "verdict": "Answer Revealed (Study Mode)",
                "breakdown": {
                    "technical_accuracy": 0.0,
                    "key_concepts_coverage": 0.0,
                    "tradeoffs_and_edge_cases": 0.0,
                    "communication_clarity": 0.0
                },
                "strengths": ["Model solution and official rubric guidelines reviewed."],
                "missing_concepts": ["Answer was revealed without submitting an independent answer."],
                "errors_identified": ["Revealed solution before submitting. Practice writing it in your own words next time!"],
                "follow_up_question": "Try explaining the concept without looking at the model answer, or move to the next question!",
                "question_id": question_id,
                "question_title": q_obj.get("question", ""),
                "topic": q_obj.get("topic", ""),
                "difficulty": q_obj.get("difficulty", "Mid"),
                "grounded_references": [],
                "is_revealed": True
            }

        # 2. Handle MCQ Evaluation
        if q_obj.get("type") == "mcq" or selected_option:
            correct_opt = (q_obj.get("correct_answer") or "").strip().upper()
            user_opt = (selected_option or "").strip().upper()

            user_opt_letter = user_opt[0] if (user_opt and user_opt[0].isalpha()) else user_opt
            correct_opt_letter = correct_opt[0] if (correct_opt and correct_opt[0].isalpha()) else correct_opt

            is_correct = bool(user_opt_letter and user_opt_letter == correct_opt_letter)
            score = 10.0 if is_correct else 0.0
            verdict = "Correct Option!" if is_correct else "Incorrect Option"
            explanation = q_obj.get("explanation") or q_obj.get("ideal_answer") or f"Correct answer is {correct_opt}."

            eval_res = {
                "overall_score": score,
                "verdict": verdict,
                "is_correct": is_correct,
                "selected_option": selected_option,
                "correct_answer": q_obj.get("correct_answer"),
                "explanation": explanation,
                "breakdown": {
                    "technical_accuracy": 10.0 if is_correct else 0.0,
                    "key_concepts_coverage": 10.0 if is_correct else 0.0,
                    "tradeoffs_and_edge_cases": 10.0 if is_correct else 0.0,
                    "communication_clarity": 10.0 if is_correct else 0.0
                },
                "strengths": [f"Selected correct choice: {q_obj.get('correct_answer')}."] if is_correct else [],
                "missing_concepts": [] if is_correct else [f"Correct answer is {q_obj.get('correct_answer')}: {explanation}"],
                "errors_identified": [] if is_correct else [f"Option '{selected_option}' was incorrect."],
                "follow_up_question": "How does this algorithm scale under high-concurrency production workloads?",
                "question_id": question_id,
                "question_title": q_obj.get("question", ""),
                "topic": q_obj.get("topic", ""),
                "difficulty": q_obj.get("difficulty", "Mid"),
                "grounded_references": [],
                "is_mcq": True
            }

            # Optional written reasoning feedback
            if user_answer:
                try:
                    written_eval = self._heuristic_evaluation(q_obj, user_answer)
                    eval_res["written_reasoning"] = user_answer
                    if is_correct:
                        eval_res["strengths"].append("Provided detailed written reasoning supporting the choice.")
                except Exception:
                    pass

            return eval_res

        # 3. Standard Written Answer Validation
        if not user_answer:
            raise ValueError("Candidate answer cannot be empty")

        # 1. Retrieve grounded context from RAG
        grounded = self._rag.get_grounded_context(
            f"{q_obj['question']} {' '.join(q_obj.get('tags', []))}",
            top_k=3
        )
        citations = grounded.get("citations", [])

        # 2. Try LLM evaluation via Gemini
        evaluation = self._try_llm_evaluation(q_obj, user_answer, grounded.get("context", ""))

        # 3. Fallback to deterministic heuristic evaluation if LLM fails or is offline
        if not evaluation:
            evaluation = self._heuristic_evaluation(q_obj, user_answer)

        # 4. Attach citations and question metadata
        evaluation["question_id"] = question_id
        evaluation["question_title"] = q_obj.get("question", "")
        evaluation["topic"] = q_obj.get("topic", "")
        evaluation["difficulty"] = q_obj.get("difficulty", "Mid")
        evaluation["grounded_references"] = citations

        return evaluation

    def _try_llm_evaluation(
        self,
        q_obj: Dict[str, Any],
        user_answer: str,
        grounded_context: str
    ) -> Optional[Dict[str, Any]]:
        """Call Gemini to generate a structured JSON evaluation."""
        if not self._gemini.api_key:
            return None

        prompt = f"""EVALUATE THIS CANDIDATE RESPONSE:

QUESTION:
{q_obj.get('question')}

DIFFICULTY LEVEL: {q_obj.get('difficulty')}
TOPIC: {q_obj.get('topic')} / {q_obj.get('subtopic')}

OFFICIAL RUBRIC:
- Key Concepts: {json.dumps(q_obj.get('rubric', {}).get('key_concepts', []))}
- Trade-offs & Edge Cases: {json.dumps(q_obj.get('rubric', {}).get('trade_offs_and_edge_cases', []))}
- Minimum Passing Score: {q_obj.get('rubric', {}).get('minimum_passing_score', 7)}

OFFICIAL IDEAL ANSWER:
{q_obj.get('ideal_answer', 'None provided')}

GROUNDED REFERENCE MATERIALS:
{grounded_context if grounded_context else 'None'}

CANDIDATE'S SUBMITTED ANSWER:
\"\"\"
{user_answer}
\"\"\"

Produce the evaluation JSON now:"""

        try:
            # We call gemini_service stream or direct REST
            events = list(self._gemini.stream_chat(
                user_message=prompt,
                history=[],
                system_prompt=EVALUATION_SYSTEM_PROMPT
            ))

            full_text = "".join(e.get("chunk", "") for e in events if "chunk" in e).strip()
            if not full_text:
                return None

            return self._parse_json_response(full_text)
        except Exception as e:
            print(f"LLM evaluation failed, using fallback: {e}")
            return None

    def _parse_json_response(self, text: str) -> Optional[Dict[str, Any]]:
        """Extract and validate JSON from model output."""
        cleaned = text.strip()
        # Remove markdown code block if present
        if "```" in cleaned:
            match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned)
            if match:
                cleaned = match.group(1).strip()

        try:
            data = json.loads(cleaned)
            return self._validate_and_normalize_schema(data)
        except Exception:
            # Try finding outermost { ... }
            start = cleaned.find("{")
            end = cleaned.rfind("}")
            if start != -1 and end != -1:
                try:
                    data = json.loads(cleaned[start:end+1])
                    return self._validate_and_normalize_schema(data)
                except Exception:
                    pass
        return None

    def _validate_and_normalize_schema(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Ensure all required fields exist and numbers are within bounds."""
        breakdown = data.get("breakdown", {})
        tech_acc = min(10.0, max(0.0, float(breakdown.get("technical_accuracy", 7.0))))
        key_cov = min(10.0, max(0.0, float(breakdown.get("key_concepts_coverage", 7.0))))
        tradeoffs = min(10.0, max(0.0, float(breakdown.get("tradeoffs_and_edge_cases", 6.0))))
        clarity = min(10.0, max(0.0, float(breakdown.get("communication_clarity", 8.0))))

        overall = data.get("overall_score")
        if overall is None:
            overall = round(tech_acc * 0.35 + key_cov * 0.35 + tradeoffs * 0.15 + clarity * 0.15, 1)
        else:
            overall = round(min(10.0, max(0.0, float(overall))), 1)

        verdict = data.get("verdict")
        if not verdict:
            if overall >= 9.0:
                verdict = "Strong Pass (Staff Level)"
            elif overall >= 7.5:
                verdict = "Pass (Senior Level)"
            elif overall >= 6.0:
                verdict = "Borderline Pass (Mid Level)"
            else:
                verdict = "Needs Improvement"

        if overall >= 9.0:
            score_rank = "Production-Ready (Staff Level)"
            rank_tier = "Staff"
        elif overall >= 7.5:
            score_rank = "Production-Ready (Senior Level)"
            rank_tier = "Senior"
        elif overall >= 6.0:
            score_rank = "Applied (Mid Level)"
            rank_tier = "Mid"
        else:
            score_rank = "Foundation (Developing)"
            rank_tier = "Foundation"

        return {
            "overall_score": overall,
            "verdict": verdict,
            "score_rank": score_rank,
            "rank_tier": rank_tier,
            "score_rank": score_rank,
            "rank_tier": rank_tier,
            "breakdown": {
                "technical_accuracy": round(tech_acc, 1),
                "key_concepts_coverage": round(key_cov, 1),
                "tradeoffs_and_edge_cases": round(tradeoffs, 1),
                "communication_clarity": round(clarity, 1),
            },
            "strengths": data.get("strengths", ["Addressed core technical question"]),
            "missing_concepts": data.get("missing_concepts", []),
            "misconceptions_or_errors": data.get("misconceptions_or_errors", []),
            "follow_up_question": data.get("follow_up_question", "How would you monitor and benchmark this in production?"),
            "model_exemplar_answer": data.get("model_exemplar_answer", "")
        }

    def _heuristic_evaluation(
        self,
        q_obj: Dict[str, Any],
        user_answer: str
    ) -> Dict[str, Any]:
        """
        Deterministic, robust evaluation used when LLM is offline or during testing.
        Compares candidate answer against rubric key concepts, tags, and trade-offs.
        """
        answer_lower = user_answer.lower()
        words = answer_lower.split()
        word_count = len(words)

        rubric = q_obj.get("rubric", {})
        key_concepts = rubric.get("key_concepts", [])
        tradeoffs = rubric.get("trade_offs_and_edge_cases", [])
        tags = q_obj.get("tags", [])

        # Check coverage of key concept phrases and keywords
        matched_concepts = []
        missing_concepts = []
        for kc in key_concepts:
            # Extract key terms (>3 letters) from concept
            kc_terms = [t for t in re.findall(r"\b[a-zA-Z0-9_\-]{4,}\b", kc.lower()) if t not in ("which", "where", "because", "these", "their", "under")]
            hits = sum(1 for term in kc_terms if term in answer_lower)
            match_ratio = hits / max(len(kc_terms), 1)
            if match_ratio >= 0.35 or any(kc[:25].lower() in answer_lower for _ in [0]):
                matched_concepts.append(kc)
            else:
                missing_concepts.append(kc)

        # Check trade-off keywords
        matched_tradeoffs = []
        missing_tradeoffs = []
        for to in tradeoffs:
            to_terms = [t for t in re.findall(r"\b[a-zA-Z0-9_\-]{4,}\b", to.lower()) if t not in ("which", "where", "because", "these")]
            hits = sum(1 for term in to_terms if term in answer_lower)
            if hits >= 2:
                matched_tradeoffs.append(to)
            else:
                missing_tradeoffs.append(to)

        # Tag coverage
        tag_hits = sum(1 for t in tags if t.lower().replace("-", " ") in answer_lower or t.lower() in answer_lower)

        # Scoring heuristics
        concept_ratio = len(matched_concepts) / max(len(key_concepts), 1)
        tradeoff_ratio = len(matched_tradeoffs) / max(len(tradeoffs), 1) if tradeoffs else 0.7

        # Base scores
        key_cov = min(10.0, round(concept_ratio * 8.5 + (1.5 if word_count > 60 else 0.5), 1))
        tech_acc = min(10.0, round(6.0 + concept_ratio * 3.5 + (0.5 if tag_hits > 1 else 0.0), 1))
        to_score = min(10.0, round(tradeoff_ratio * 8.0 + (2.0 if "tradeoff" in answer_lower or "latency" in answer_lower or "memory" in answer_lower else 0.0), 1))
        
        # Clarity depends on length and structure
        has_structure = "\n" in user_answer or "-" in user_answer or "1." in user_answer
        clarity = 8.5 if (word_count >= 50 and has_structure) else (7.0 if word_count >= 30 else 5.5)

        overall = round(tech_acc * 0.35 + key_cov * 0.35 + to_score * 0.15 + clarity * 0.15, 1)
        
        # Min passing score check
        min_passing = rubric.get("minimum_passing_score", 7.0)
        if overall >= 9.0:
            verdict = "Strong Pass (Staff Level)"
            score_rank = "Production-Ready (Staff Level)"
            rank_tier = "Staff"
        elif overall >= min_passing:
            verdict = "Pass (Senior Level)"
            score_rank = "Production-Ready (Senior Level)"
            rank_tier = "Senior"
        elif overall >= 6.0:
            verdict = "Borderline Pass (Mid Level)"
            score_rank = "Applied (Mid Level)"
            rank_tier = "Mid"
        else:
            verdict = "Needs Improvement"
            score_rank = "Foundation (Developing)"
            rank_tier = "Foundation"

        # Build strengths
        strengths = []
        if matched_concepts:
            strengths.append(f"Demonstrated clear understanding of {matched_concepts[0][:80]}...")
        if len(matched_concepts) > 1:
            strengths.append(f"Accurately covered {len(matched_concepts)} essential rubric requirements.")
        if matched_tradeoffs:
            strengths.append(f"Addressed production trade-offs: {matched_tradeoffs[0][:75]}...")
        if not strengths:
            strengths.append("Submitted a structured response that touched on core domain concepts.")

        # Default missing points
        if not missing_concepts and missing_tradeoffs:
            missing_concepts = missing_tradeoffs

        # Follow-up question generator based on topic
        follow_up = self._generate_follow_up(q_obj)

        return {
            "overall_score": overall,
            "verdict": verdict,
            "score_rank": score_rank,
            "rank_tier": rank_tier,
            "breakdown": {
                "technical_accuracy": tech_acc,
                "key_concepts_coverage": key_cov,
                "tradeoffs_and_edge_cases": to_score,
                "communication_clarity": clarity,
            },
            "strengths": strengths,
            "missing_concepts": missing_concepts if missing_concepts else ["Include more concrete architectural formulas or memory bounds."],
            "misconceptions_or_errors": [],
            "follow_up_question": follow_up,
            "model_exemplar_answer": q_obj.get("ideal_answer", "")
        }

    def _generate_follow_up(self, q_obj: Dict[str, Any]) -> str:
        """Construct a contextual interview follow-up question."""
        tags = q_obj.get("tags", [])
        if "kv-cache" in tags or "inference" in tags:
            return "How would you calculate the GPU VRAM requirements for a 70B parameter model with 32 concurrent requests and a 4k context window?"
        elif "adamw" in tags or "optimizers" in tags:
            return "How would you tune the learning rate schedule and weight decay when fine-tuning a pretrained Transformer with LoRA vs full fine-tuning?"
        elif "flash-attention" in tags or "transformers" in tags:
            return "How does FlashAttention-2 modify the work partitioning across GPU thread warps to reduce non-matmul operations?"
        elif "kafka" in tags or "idempotency" in tags:
            return "What happens if the consumer crashes between executing the database transaction and acknowledging the Kafka offset?"
        elif "recommendations" in tags or "system-design" in tags:
            return "How would you detect and mitigate feedback loops where the ranking model repeatedly promotes already popular items?"
        return "What metrics would you monitor in production, and how would you handle a sudden 10x traffic spike?"


# Global singleton instance
evaluation_service = EvaluationService()
