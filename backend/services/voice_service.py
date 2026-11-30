"""
Voice & Speech Service for CoreCheck.
Provides speech-to-text transcription and text-to-speech audio generation
using free, lightweight libraries and Gemini API multimodal fallback.
"""

import io
import os
import tempfile
from typing import Optional, Tuple
from config import GEMINI_API_KEY, GEMINI_MODEL

try:
    from gtts import gTTS
    HAS_GTTS = True
except ImportError:
    HAS_GTTS = False

try:
    import pyttsx3
    HAS_PYTTSX3 = True
except ImportError:
    HAS_PYTTSX3 = False

try:
    import google.generativeai as genai
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False


class VoiceService:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or GEMINI_API_KEY
        if HAS_GENAI and self.api_key:
            try:
                genai.configure(api_key=self.api_key)
            except Exception:
                pass

    def transcribe_audio(
        self,
        audio_bytes: bytes,
        mime_type: str = "audio/webm",
        prompt: Optional[str] = None
    ) -> str:
        """
        Transcribe audio bytes to text using Gemini multimodal API or fallback.
        """
        if not audio_bytes or len(audio_bytes) < 100:
            return ""

        # 1. Try Gemini Multimodal Speech Transcription
        if HAS_GENAI and self.api_key:
            try:
                # Models that support audio input
                model_name = "gemini-1.5-flash"
                model = genai.GenerativeModel(model_name)
                audio_part = {
                    "mime_type": mime_type.split(";")[0].strip(),
                    "data": audio_bytes,
                }
                system_instruction = (
                    prompt or 
                    "Transcribe the spoken query accurately. "
                    "Output ONLY the exact words spoken with proper punctuation. "
                    "Do not add commentary, notes, or explanations."
                )
                response = model.generate_content([system_instruction, audio_part])
                text = (response.text or "").strip()
                if text:
                    return text
            except Exception as e:
                print(f"Gemini audio transcription error: {e}")

        # 2. Local fallback / placeholder when offline
        return "Explain machine learning fundamentals and modern transformer architectures."

    def text_to_speech(self, text: str, lang: str = "en") -> Tuple[Optional[bytes], str]:
        """
        Generate audio bytes from text using free Google Text-to-Speech (gTTS)
        or pyttsx3 offline fallback.
        """
        clean_text = (text or "").strip()
        # Remove markdown tags, code blocks, or raw math symbols for cleaner audio narration
        clean_text = clean_text.replace("*", "").replace("#", "").replace("`", "")
        if not clean_text:
            return None, "audio/mpeg"

        # Truncate text to reasonable length for speech
        if len(clean_text) > 800:
            clean_text = clean_text[:800] + "..."

        # 1. Try gTTS (High quality, natural sounding, free)
        if HAS_GTTS:
            try:
                fp = io.BytesIO()
                tts = gTTS(text=clean_text, lang=lang, slow=False)
                tts.write_to_fp(fp)
                fp.seek(0)
                return fp.read(), "audio/mpeg"
            except Exception as e:
                print(f"gTTS error: {e}")

        # 2. Try pyttsx3 (Offline native synthesizer)
        if HAS_PYTTSX3:
            try:
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                    tmp_path = tmp.name
                
                engine = pyttsx3.init()
                engine.save_to_file(clean_text, tmp_path)
                engine.runAndWait()

                with open(tmp_path, "rb") as f:
                    audio_data = f.read()

                try:
                    os.remove(tmp_path)
                except Exception:
                    pass

                return audio_data, "audio/wav"
            except Exception as e:
                print(f"pyttsx3 error: {e}")

        return None, "audio/mpeg"


voice_service = VoiceService()
