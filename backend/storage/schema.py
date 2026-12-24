"""Normalized schema definitions shared by local and future production storage."""

SCHEMA_VERSION = 1


def create_normalized_schema(cursor) -> None:
    """Create the normalized learning/RAG tables if they do not exist."""
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version INTEGER PRIMARY KEY,
            applied_at TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            email TEXT UNIQUE,
            display_name TEXT,
            is_anonymous INTEGER NOT NULL DEFAULT 1 CHECK (is_anonymous IN (0, 1)),
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_sessions (
            user_id TEXT NOT NULL,
            session_id TEXT NOT NULL,
            created_at TEXT NOT NULL,
            PRIMARY KEY (user_id, session_id),
            FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
            FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS questions (
            question_id TEXT PRIMARY KEY,
            topic TEXT NOT NULL,
            subtopic TEXT NOT NULL,
            difficulty TEXT NOT NULL,
            question_type TEXT NOT NULL DEFAULT 'written',
            prompt TEXT NOT NULL,
            source_file TEXT,
            rubric_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS interview_attempts (
            attempt_id TEXT PRIMARY KEY,
            session_id TEXT NOT NULL,
            status TEXT NOT NULL CHECK (status IN ('in_progress', 'completed', 'abandoned')),
            role_target TEXT,
            difficulty TEXT,
            total_questions INTEGER NOT NULL CHECK (total_questions >= 0),
            started_at TEXT NOT NULL,
            completed_at TEXT,
            FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS question_attempts (
            question_attempt_id INTEGER PRIMARY KEY AUTOINCREMENT,
            attempt_id TEXT NOT NULL,
            question_id TEXT NOT NULL,
            attempt_number INTEGER NOT NULL CHECK (attempt_number BETWEEN 1 AND 3),
            answer_text TEXT NOT NULL,
            overall_score REAL,
            evaluation_json TEXT,
            needs_review INTEGER NOT NULL DEFAULT 0 CHECK (needs_review IN (0, 1)),
            submitted_at TEXT NOT NULL,
            FOREIGN KEY (attempt_id) REFERENCES interview_attempts(attempt_id) ON DELETE CASCADE,
            FOREIGN KEY (question_id) REFERENCES questions(question_id) ON DELETE RESTRICT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS hints (
            hint_id INTEGER PRIMARY KEY AUTOINCREMENT,
            question_attempt_id INTEGER,
            session_id TEXT NOT NULL,
            question_id TEXT NOT NULL,
            hint_number INTEGER NOT NULL CHECK (hint_number BETWEEN 1 AND 3),
            hint_text TEXT NOT NULL,
            requested_at TEXT NOT NULL,
            FOREIGN KEY (question_attempt_id) REFERENCES question_attempts(question_attempt_id) ON DELETE SET NULL,
            FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE,
            FOREIGN KEY (question_id) REFERENCES questions(question_id) ON DELETE RESTRICT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS student_progress (
            session_id TEXT NOT NULL,
            question_id TEXT NOT NULL,
            attempts_count INTEGER NOT NULL DEFAULT 0 CHECK (attempts_count >= 0),
            best_score REAL,
            hints_used INTEGER NOT NULL DEFAULT 0 CHECK (hints_used >= 0),
            needs_review INTEGER NOT NULL DEFAULT 0 CHECK (needs_review IN (0, 1)),
            last_attempted_at TEXT,
            PRIMARY KEY (session_id, question_id),
            FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE,
            FOREIGN KEY (question_id) REFERENCES questions(question_id) ON DELETE RESTRICT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            document_id TEXT PRIMARY KEY,
            source_file TEXT NOT NULL,
            source_url TEXT,
            publisher TEXT,
            content_hash TEXT NOT NULL,
            version INTEGER NOT NULL DEFAULT 1,
            status TEXT NOT NULL DEFAULT 'active',
            fetched_at TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS document_chunks (
            chunk_id TEXT PRIMARY KEY,
            document_id TEXT NOT NULL,
            content TEXT NOT NULL,
            section TEXT,
            section_path_json TEXT NOT NULL DEFAULT '[]',
            start_line INTEGER,
            end_line INTEGER,
            content_hash TEXT NOT NULL,
            metadata_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL,
            FOREIGN KEY (document_id) REFERENCES documents(document_id) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chunk_embeddings (
            embedding_id INTEGER PRIMARY KEY AUTOINCREMENT,
            chunk_id TEXT NOT NULL,
            model_name TEXT NOT NULL,
            dimension INTEGER NOT NULL CHECK (dimension > 0),
            vector_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE (chunk_id, model_name),
            FOREIGN KEY (chunk_id) REFERENCES document_chunks(chunk_id) ON DELETE CASCADE
        )
    """)

    indexes = [
        "CREATE INDEX IF NOT EXISTS idx_user_sessions_session ON user_sessions(session_id)",
        "CREATE INDEX IF NOT EXISTS idx_question_attempts_attempt ON question_attempts(attempt_id)",
        "CREATE INDEX IF NOT EXISTS idx_question_attempts_question ON question_attempts(question_id, submitted_at)",
        "CREATE INDEX IF NOT EXISTS idx_hints_session_question ON hints(session_id, question_id, requested_at)",
        "CREATE INDEX IF NOT EXISTS idx_progress_session ON student_progress(session_id)",
        "CREATE INDEX IF NOT EXISTS idx_documents_status ON documents(status, updated_at)",
        "CREATE INDEX IF NOT EXISTS idx_chunks_document ON document_chunks(document_id)",
    ]
    for statement in indexes:
        cursor.execute(statement)
