"""
Gemini service wrapper for text generation, streaming, and embeddings.
Supports automatic multi-model fallback, fast-path greetings, and robust error handling.
"""

import os
import json
from typing import Generator, List, Dict, Any, Optional
import requests

from config import GEMINI_API_KEY, GEMINI_MODEL, GEMINI_EMBEDDING_MODEL, OFFLINE_MODE

# Try importing google.generativeai
try:
    import google.generativeai as genai
    HAS_GENAI_LIB = True
except ImportError:
    HAS_GENAI_LIB = False
    genai = None

GREETING_WORDS = {"hi", "hello", "hey", "hii", "hiii", "yo", "hola", "sup"}

DEFAULT_SYSTEM_PROMPT = """You are a friendly, encouraging ML & Backend interview coach helping an engineer understand concepts easily and prepare for tech interviews.

Core principles:
1. SIMPLE FIRST: Explain the core intuition first using simple everyday language and plain analogies. Assume the user may not know all advanced technical terms yet. Avoid overwhelming academic jargon in your first response.
2. PROGRESSIVE DEPTH: Keep your initial answer focused on the big picture. At the end, ask if they would like to explore deeper (e.g. deep mathematical derivations, code implementations, or system trade-offs). Go deep only when the user asks for more detail.
3. CONCISE RESPONSE SIZE: Keep your initial response strictly between 100 to 150 words (typically 2-3 short, easy-to-read bullet points). Avoid walls of text.
4. NO REFERENCE NUMBERS: NEVER mention reference numbers, citation codes (e.g. [Ref 1], [Ref 2]), or document names to the user. Explain concepts seamlessly as your own direct knowledge.
5. CLEAN FORMULAS: When using a formula, format it cleanly with standard LaTeX using $...$ for inline or $$...$$ for block formulas so it renders nicely for the user.
"""


class GeminiService:
    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
        embedding_model: Optional[str] = None,
        offline: Optional[bool] = None,
    ):
        self.api_key = api_key or GEMINI_API_KEY
        self.model_name = model_name or GEMINI_MODEL
        self.embedding_model = embedding_model or GEMINI_EMBEDDING_MODEL
        self.offline = OFFLINE_MODE if offline is None else offline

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
        system_prompt: str = DEFAULT_SYSTEM_PROMPT,
        attachments: Optional[List[Dict[str, Any]]] = None,
    ) -> Generator[Dict[str, Any], None, None]:
        """
        Stream chat completion with automatic model fallback.
        Yields dictionaries: {"chunk": str} or {"error": str}
        """
        attachments = attachments or []
        # Fast path greeting (only when no attachments are included)
        if not attachments and self.is_greeting(user_message):
            greeting = self.get_greeting_response()
            yield {"chunk": greeting}
            return

        if self.offline:
            yield {"error": "AI provider is disabled in offline mode."}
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
        user_parts: List[Dict[str, Any]] = [{"text": user_message}]
        for att in attachments:
            name = att.get("name", "attachment")
            text_content = att.get("text_content")
            data_base64 = att.get("data_base64")
            mime_type = att.get("mime_type")
            if text_content is not None:
                user_parts.append({"text": f"\n\n--- Attached file: {name} ---\n{str(text_content)[:30000]}"})
            elif data_base64 and mime_type:
                user_parts.append({"inlineData": {"mimeType": mime_type, "data": data_base64}})
        rest_contents.append({
            "role": "user",
            "parts": user_parts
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
        if self.offline:
            raise RuntimeError("Embedding provider is disabled in offline mode")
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
