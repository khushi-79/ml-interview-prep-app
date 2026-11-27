"""
Gemini service wrapper for text generation, streaming, and embeddings.
Supports automatic multi-model fallback, fast-path greetings, and robust error handling.
"""

import os
import json
from typing import Generator, List, Dict, Any, Optional
import requests

from config import GEMINI_API_KEY, GEMINI_MODEL, GEMINI_EMBEDDING_MODEL

# Try importing google.generativeai
try:
    import google.generativeai as genai
    HAS_GENAI_LIB = True
except ImportError:
    HAS_GENAI_LIB = False
    genai = None

GREETING_WORDS = {"hi", "hello", "hey", "hii", "hiii", "yo", "hola", "sup"}

DEFAULT_SYSTEM_PROMPT = """You are an expert ML & Backend interview coach helping an engineer
prepare for tech interviews across Machine Learning, Deep Learning/Transformers, LLMs/RAG, 
and Backend/Data Systems.

Your job:
1. EXPLAIN — Clear, technically rigorous explanations with equations, algorithmic intuition, and trade-offs.
2. QUIZ — Present interview-style questions and evaluate answers against clear technical rubrics.
3. GUIDE — Point out gaps, missing edge cases, and high-impact study recommendations.

Style rules:
- Concise, bulleted technical breakdown.
- Emphasize real-world system bottlenecks (memory bandwidth, compute, latency, throughput).
- Direct and professional.
"""


class GeminiService:
    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
        embedding_model: Optional[str] = None
    ):
        self.api_key = api_key or GEMINI_API_KEY
        self.model_name = model_name or GEMINI_MODEL
        self.embedding_model = embedding_model or GEMINI_EMBEDDING_MODEL

        # Models tried in order: primary model followed by fast, reliable fallbacks
        self.candidate_models = []
        for m in [self.model_name, "gemini-3-flash-preview", "gemini-flash-lite-latest", "gemini-flash-latest"]:
            if m and m not in self.candidate_models:
                self.candidate_models.append(m)

        if HAS_GENAI_LIB and self.api_key:
            try:
                genai.configure(api_key=self.api_key)
            except Exception as e:
                print(f"Warning: Failed to configure genai: {e}")

    def is_greeting(self, text: str) -> bool:
        clean = text.lower().strip().rstrip("!.? ")
        return clean in GREETING_WORDS

    def get_greeting_response(self) -> str:
        return (
            "Hey! Ready for your ML & Backend interview prep.\n\n"
            "What would you like to work on?\n"
            "- **Practice Drills**: Switch to *Practice Drill* to tackle curated questions with rubrics.\n"
            "- **Mock Interview**: Switch to *Mock Interview* for a staged interview session.\n"
            "- **Explain Concept**: Ask me to break down any algorithm (e.g. *'Explain FlashAttention vs standard Attention'* or *'How does KV cache scaling work?'*)\n"
            "- **Study Plan**: Ask *'What should I study next?'*"
        )

    def stream_chat(
        self,
        user_message: str,
        history: List[Dict[str, Any]],
        system_prompt: str = DEFAULT_SYSTEM_PROMPT
    ) -> Generator[Dict[str, Any], None, None]:
        """
        Stream chat completion with automatic model fallback.
        Yields dictionaries: {"chunk": str} or {"error": str}
        """
        # Fast path greeting
        if self.is_greeting(user_message):
            greeting = self.get_greeting_response()
            yield {"chunk": greeting}
            return

        if not self.api_key:
            yield {"error": "GEMINI_API_KEY is not set. Check your backend/.env file."}
            return

        # Prepare REST contents payload
        rest_contents = []
        for item in history:
            rest_contents.append({
                "role": item.get("role", "user"),
                "parts": [{"text": p.get("text", "")} for p in item.get("parts", [])]
            })
        rest_contents.append({
            "role": "user",
            "parts": [{"text": user_message}]
        })

        payload = {
            "contents": rest_contents,
            "systemInstruction": {
                "parts": [{"text": system_prompt}]
            },
            "generationConfig": {
                "temperature": 0.7,
                "maxOutputTokens": 4096
            }
        }

        last_error = None
        succeeded = False

        # Attempt models in priority order with graceful fallback
        for model in self.candidate_models:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:streamGenerateContent?alt=sse&key={self.api_key}"
            try:
                resp = requests.post(url, json=payload, stream=True, timeout=(5, 30))
                if resp.status_code != 200:
                    err_msg = resp.text[:120]
                    print(f"Model {model} returned status {resp.status_code} ({err_msg}), trying next fallback...")
                    last_error = f"Model {model} returned HTTP {resp.status_code}"
                    continue

                for line in resp.iter_lines():
                    if not line:
                        continue
                    line_str = line.decode("utf-8")
                    if line_str.startswith("data: "):
                        data_json = line_str[6:].strip()
                        if data_json:
                            try:
                                parsed = json.loads(data_json)
                                candidates = parsed.get("candidates", [])
                                if candidates:
                                    parts = candidates[0].get("content", {}).get("parts", [])
                                    for part in parts:
                                        if "text" in part:
                                            yield {"chunk": part["text"]}
                                            succeeded = True
                            except Exception:
                                continue

                if succeeded:
                    return

            except Exception as e:
                err_text = str(e)
                print(f"Model {model} attempt failed ({type(e).__name__}): {err_text[:100]}, trying next fallback...")
                last_error = err_text
                continue

        # If all candidates fail, return actionable message
        if not succeeded:
            if last_error and ("api key" in last_error.lower() or "API_KEY" in last_error):
                yield {"error": "Invalid API key. Check your backend/.env file."}
            elif last_error and ("quota" in last_error.lower() or "429" in last_error):
                yield {"error": "Rate limit hit. Wait a moment and try again."}
            else:
                yield {"error": f"AI service temporarily unavailable. ({last_error[:100] if last_error else 'Timeout'})"}

    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding vector using gemini-embedding-001.
        Returns a float list representing the dense vector.
        """
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY is not configured")

        # Normalize model identifier
        model = self.embedding_model
        if not model.startswith("models/"):
            model = f"models/{model}"

        # Direct REST for embedding with fast timeout
        url = f"https://generativelanguage.googleapis.com/v1beta/{model}:embedContent?key={self.api_key}"
        payload = {
            "model": model,
            "content": {"parts": [{"text": text}]}
        }
        try:
            resp = requests.post(url, json=payload, timeout=8)
            if resp.status_code == 200:
                return resp.json().get("embedding", {}).get("values", [])
            raise RuntimeError(f"Embedding API error ({resp.status_code}): {resp.text[:150]}")
        except Exception as e:
            raise RuntimeError(f"Embedding request failed: {e}")


# Global singleton instance
gemini_service = GeminiService()
