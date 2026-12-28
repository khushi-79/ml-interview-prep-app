"""
Central configuration for the ML & Backend Interview Prep App.
"""

import os
from pathlib import Path
# Base paths
BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BACKEND_DIR.parent
DATA_DIR = BACKEND_DIR / "data"
QUESTIONS_DIR = DATA_DIR / "questions"
SESSIONS_DIR = DATA_DIR / "sessions"
KNOWLEDGE_BASE_DIR = DATA_DIR / "knowledge_base"

# Ensure runtime directories exist (skip gracefully on read-only filesystems like Vercel)
for _runtime_dir in (DATA_DIR, QUESTIONS_DIR, SESSIONS_DIR, KNOWLEDGE_BASE_DIR):
    try:
        _runtime_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass

try:
    from dotenv import load_dotenv
    load_dotenv(BACKEND_DIR / ".env")
except ImportError:
    # Graceful standard-library fallback for loading .env
    env_file = BACKEND_DIR / ".env"
    if env_file.exists():
        with open(env_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    k, v = k.strip(), v.strip().strip("'\"")
                    if k not in os.environ:
                        os.environ[k] = v

# LLM & Embedding Settings
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
# Active, supported models: gemini-3-flash-preview, gemini-flash-lite-latest
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3-flash-preview")
GEMINI_FALLBACK_MODELS = [
    GEMINI_MODEL,
    "gemini-3-flash-preview",
    "gemini-flash-lite-latest",
    "gemini-flash-latest",
]
GEMINI_EMBEDDING_MODEL = os.environ.get("GEMINI_EMBEDDING_MODEL", "models/gemini-embedding-001")

# Embedding generation is disabled during normal application startup. It can
# be enabled explicitly for a controlled ingestion run.
RAG_BUILD_EMBEDDINGS_ON_STARTUP = os.environ.get(
    "RAG_BUILD_EMBEDDINGS_ON_STARTUP", "False"
).lower() in ("true", "1", "yes")
RAG_EMBEDDING_CACHE_SCHEMA_VERSION = os.environ.get(
    "RAG_EMBEDDING_CACHE_SCHEMA_VERSION", "1"
)
RAG_DEFAULT_TOP_K = int(os.environ.get("RAG_DEFAULT_TOP_K", "5"))
RAG_MAX_TOP_K = int(os.environ.get("RAG_MAX_TOP_K", "20"))

# Conversation and Session Settings
DEFAULT_SESSION_ID = "default_session"
MAX_HISTORY_PAIRS = int(os.environ.get("MAX_HISTORY_PAIRS", "3"))

# App Settings
PORT = int(os.environ.get("PORT", "5000"))
DEBUG = os.environ.get("FLASK_DEBUG", "False").lower() in ("true", "1", "yes")
CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*")
MAX_REQUEST_BYTES = int(os.environ.get("MAX_REQUEST_BYTES", str(16 * 1024 * 1024)))
RATE_LIMIT_PER_MINUTE = int(os.environ.get("RATE_LIMIT_PER_MINUTE", "60"))
OFFLINE_MODE = os.environ.get("CORECHECK_OFFLINE", "False").lower() in (
    "true", "1", "yes"
)
STORAGE_BACKEND = os.environ.get("STORAGE_BACKEND", "sqlite").lower()
DATABASE_URL = os.environ.get("DATABASE_URL", "")
POSTGRES_POOL_MIN_SIZE = int(os.environ.get("POSTGRES_POOL_MIN_SIZE", "1"))
POSTGRES_POOL_MAX_SIZE = int(os.environ.get("POSTGRES_POOL_MAX_SIZE", "10"))
EMBEDDING_DIMENSION = int(os.environ.get("EMBEDDING_DIMENSION", "3072"))
