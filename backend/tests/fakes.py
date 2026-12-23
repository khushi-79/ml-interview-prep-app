"""Small deterministic providers used by tests instead of external services."""

import json


class FakeGeminiService:
    api_key = "fake-test-key"

    def __init__(self, response=None):
        self.response = response or {
            "overall_score": 8.0,
            "verdict": "Pass (Senior Level)",
            "breakdown": {
                "technical_accuracy": 8.0,
                "key_concepts_coverage": 8.0,
                "tradeoffs_and_edge_cases": 8.0,
                "communication_clarity": 8.0,
            },
            "strengths": ["Clear explanation"],
            "missing_concepts": [],
            "misconceptions_or_errors": [],
            "follow_up_question": "What is the main production trade-off?",
            "model_exemplar_answer": "A strong answer explains the mechanism and trade-offs.",
        }
        self.calls = []

    def stream_chat(self, user_message, history, system_prompt):
        self.calls.append({
            "user_message": user_message,
            "history": history,
            "system_prompt": system_prompt,
        })
        yield {"chunk": json.dumps(self.response)}
