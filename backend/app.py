# =============================================================
# ML & Backend Interview Prep App — API Gateway
# =============================================================

import os
import json
import base64
import threading
import time
from pathlib import Path
from flask import Flask, Blueprint, request, jsonify, Response, stream_with_context, send_from_directory

# Config & Services
from config import (
    GEMINI_MODEL,
    GEMINI_EMBEDDING_MODEL,
    PORT,
    DEBUG,
    DEFAULT_SESSION_ID,
    CORS_ORIGINS,
    RAG_DEFAULT_TOP_K,
    RAG_MAX_TOP_K,
    PROJECT_DIR,
    MAX_REQUEST_BYTES,
    RATE_LIMIT_PER_MINUTE,
)
from services.session_service import session_service
from services.question_service import question_service
from services.gemini_service import gemini_service
from services.rag_service import rag_service
from services.evaluation_service import evaluation_service
from services.email_service import email_service, compute_score_rank
from services.voice_service import voice_service
from workflows.interview_workflow import adaptive_interview_workflow

api = Blueprint("api", __name__)

_rate_limit_lock = threading.Lock()
_rate_limit_windows = {}


def _allowed_cors_origins():
    if CORS_ORIGINS.strip() == "*":
        return "*"
    return [origin.strip() for origin in CORS_ORIGINS.split(",") if origin.strip()]

def apply_cors_headers(response):
    request_origin = request.headers.get("Origin")
    allowed = _allowed_cors_origins()
    if allowed == "*" or request_origin in allowed:
        response.headers["Access-Control-Allow-Origin"] = request_origin or "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type,Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET,POST,PUT,DELETE,OPTIONS"
    return response


def _rate_limit_exceeded(client_key: str) -> bool:
    """Simple per-process beta limiter for expensive API requests."""
    now = time.monotonic()
    window_start, count = _rate_limit_windows.get(client_key, (now, 0))
    if now - window_start >= 60:
        window_start, count = now, 0
    count += 1
    _rate_limit_windows[client_key] = (window_start, count)
    return count > RATE_LIMIT_PER_MINUTE


# ── HEALTH & STATUS ──────────────────────────────────────────

@api.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "model": GEMINI_MODEL,
        "embedding_model": GEMINI_EMBEDDING_MODEL,
        "total_questions": len(question_service._questions),
        "total_topics": len(question_service.get_topics()),
        "rag": rag_service.get_stats(),
    })


# ── QUESTION BANK & PRACTICE APIS ─────────────────────────────

@api.route("/api/topics", methods=["GET"])
def get_topics():
    """Return list of distinct topics, subtopics, and difficulty counts, optionally filtered by format_type."""
    format_type = request.args.get("format_type") or request.args.get("type")
    topics = question_service.get_topics(format_type=format_type)
    return jsonify({"topics": topics})


@api.route("/api/questions", methods=["GET"])
def list_questions():
    """
    Filter questions by topic, subtopic, difficulty, tag, or search.
    Query params: topic, subtopic, difficulty, tag, search, include_answers (bool)
    """
    topic = request.args.get("topic")
    subtopic = request.args.get("subtopic")
    difficulty = request.args.get("difficulty")
    tag = request.args.get("tag")
    search = request.args.get("search")
    format_type = request.args.get("format_type") or request.args.get("type")
    include_answers = request.args.get("include_answers", "false").lower() in ("true", "1")

    questions = question_service.get_questions(
        topic=topic,
        subtopic=subtopic,
        difficulty=difficulty,
        tag=tag,
        search=search,
        format_type=format_type,
        include_answers=include_answers
    )
    return jsonify({
        "count": len(questions),
        "questions": questions
    })


@api.route("/api/questions/<question_id>", methods=["GET"])
def get_question(question_id):
    """Retrieve details for a single question."""
    include_answer = request.args.get("include_answer", "true").lower() in ("true", "1")
    q = question_service.get_question_by_id(question_id, include_answer=include_answer)
    if not q:
        return jsonify({"error": f"Question '{question_id}' not found"}), 404
    return jsonify({"question": q})


@api.route("/api/questions/random", methods=["GET"])
def get_random_question():
    """Get a single random question matching optional topic and difficulty filters."""
    topic = request.args.get("topic")
    difficulty = request.args.get("difficulty")
    include_answer = request.args.get("include_answer", "false").lower() in ("true", "1")

    q = question_service.get_random_question(topic=topic, difficulty=difficulty, include_answer=include_answer)
    if not q:
        return jsonify({"error": "No questions match the specified criteria"}), 404
    return jsonify({"question": q})


# ── EVALUATION & SCORING APIS ─────────────────────────────

@api.route("/api/evaluate", methods=["POST"])
def evaluate_question_answer():
    """
    Grade a candidate's response against the rubric, trade-offs, MCQ choice, or revealed answer state.
    Payload: { question_id: str, user_answer?: str, session_id?: str, revealed_answer?: bool, selected_option?: str }
    """
    data = request.get_json() or {}
    question_id = data.get("question_id")
    user_answer = (data.get("user_answer") or "").strip()
    session_id = data.get("session_id") or DEFAULT_SESSION_ID
    revealed_answer = bool(data.get("revealed_answer", False))
    selected_option = data.get("selected_option")

    if not question_id:
        return jsonify({"error": "Missing 'question_id'"}), 400
    if not user_answer and not revealed_answer and not selected_option:
        return jsonify({"error": "Candidate answer cannot be empty"}), 400

    try:
        scorecard = evaluation_service.evaluate_answer(
            question_id=question_id,
            user_answer=user_answer,
            session_id=session_id,
            revealed_answer=revealed_answer,
            selected_option=selected_option
        )
        session_service.db.save_evaluation(
            session_id=session_id,
            question_id=question_id,
            score=scorecard.get("overall_score"),
            verdict=scorecard.get("verdict"),
            data=scorecard
        )
        return jsonify({"evaluation": scorecard})
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"Evaluation error: {str(e)}"}), 500


# ── MOCK INTERVIEW APIS ───────────────────────────────────────

@api.route("/api/mock/start", methods=["POST"])
def start_mock():
    """
    Initialize a staged mock interview session.
    Payload: { session_id?: str, role_target?: str, num_questions?: int, difficulty?: str }
    """
    data = request.get_json() or {}
    session_id = data.get("session_id") or DEFAULT_SESSION_ID
    role_target = data.get("role_target", "Senior ML / Backend Engineer")
    num_questions = int(data.get("num_questions", 3))
    difficulty = data.get("difficulty")

    playlist = question_service.generate_mock_interview(
        role_target=role_target,
        num_questions=num_questions,
        difficulty=difficulty
    )
    if not playlist:
        return jsonify({"error": "Failed to assemble mock interview playlist"}), 500

    mock_state = session_service.start_mock_interview(
        session_id=session_id,
        questions=playlist,
        role_target=role_target,
        difficulty=difficulty
    )
    return jsonify({"session_id": session_id, "mock_interview": mock_state})


@api.route("/api/mock/history/<session_id>", methods=["GET"])
def get_mock_history(session_id):
    """Retrieve all past mock interview sessions for this session."""
    history = session_service.get_mock_history(session_id)
    return jsonify({"session_id": session_id, "history": history}), 200


@api.route("/api/mock/<session_id>/<interview_id>", methods=["GET"])
def get_mock_by_id(session_id, interview_id):
    """Retrieve a specific mock interview by its interview_id."""
    state = session_service.get_mock_by_id(session_id, interview_id)
    if not state:
        return jsonify({"error": f"Mock interview '{interview_id}' not found"}), 404
    return jsonify({"session_id": session_id, "mock_interview": state}), 200


@api.route("/api/mock/<session_id>/<interview_id>", methods=["DELETE"])
def delete_mock_interview(session_id, interview_id):
    """Delete a specific mock interview record."""
    session_service.delete_mock_interview(session_id, interview_id)
    return jsonify({"session_id": session_id, "deleted": interview_id}), 200


@api.route("/api/mock/<session_id>", methods=["GET"])
def get_mock_state(session_id):
    """Fetch current progress and question in the mock interview."""
    state = session_service.get_mock_state(session_id)
    return jsonify({"session_id": session_id, "mock_interview": state}), 200


@api.route("/api/mock/answer", methods=["POST"])
@api.route("/api/mock/submit", methods=["POST"])
def submit_mock_answer():
    """
    Record an answer for the current mock question, evaluate against rubric, and advance progress.
    Payload: { session_id: str, question_id: str, user_answer: str, skip_evaluation?: bool }
    """
    data = request.get_json() or {}
    session_id = data.get("session_id") or DEFAULT_SESSION_ID
    question_id = data.get("question_id")
    user_answer = (data.get("user_answer") or "").strip()
    skip_eval = data.get("skip_evaluation", False)

    if not question_id:
        # Fall back to current mock question's id if available, auto-initializing if needed
        mock = session_service.get_mock_state(session_id)
        if not mock or mock.get("status") != "in_progress":
            mock = session_service.start_mock_interview(session_id=session_id)
        if mock and mock.get("questions"):
            curr_idx = mock.get("current_index", 0)
            if curr_idx < len(mock["questions"]):
                question_id = mock["questions"][curr_idx].get("id")

    if not question_id:
        all_q = question_service.get_questions()
        if all_q:
            question_id = all_q[0]["id"]
        else:
            return jsonify({"error": "No interview questions are loaded in the question bank."}), 400

    if not user_answer:
        return jsonify({"error": "Please write your answer before continuing."}), 400

    try:
        evaluation = None
        stay_on_question = False
        next_action = "advance"
        follow_up_reason = ""
        needs_review = False
        if not skip_eval:
            try:
                current_mock = session_service.get_mock_state(session_id) or {}
                attempt_number = int(
                    current_mock.get("attempts_by_question", {}).get(question_id, 0)
                ) + 1
                workflow_result = adaptive_interview_workflow.process_answer({
                    "session_id": session_id,
                    "question_id": question_id,
                    "user_answer": user_answer,
                    "questions": current_mock.get("questions", []),
                    "current_index": current_mock.get("current_index", 0),
                    "total_questions": current_mock.get(
                        "total_questions", len(current_mock.get("questions", []))
                    ),
                    "attempt_number": attempt_number,
                })
                evaluation = workflow_result.get("evaluation")
                next_action = workflow_result.get("next_action", "advance")
                follow_up_reason = workflow_result.get("follow_up_reason", "")
                needs_review = workflow_result.get("needs_review", False)
                current_index = current_mock.get("current_index", 0)
                current_question = current_mock.get("questions", [])[current_index] \
                    if current_index < len(current_mock.get("questions", [])) else {}
                stay_on_question = (
                    workflow_result.get("next_action") == "follow_up"
                    and question_id == current_question.get("id")
                )
            except Exception:
                q = question_service.get_question_by_id(question_id) or {}
                evaluation = evaluation_service._heuristic_evaluation(q, user_answer)

        updated_state = session_service.record_mock_answer(
            session_id=session_id,
            question_id=question_id,
            user_answer=user_answer,
            evaluation=evaluation,
            stay_on_question=stay_on_question,
            needs_review=needs_review,
        )
        return jsonify({
            "session_id": session_id,
            "evaluation": evaluation,
            "mock_interview": updated_state,
            "next_action": next_action,
            "follow_up_reason": follow_up_reason,
        })
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"Submission error: {str(e)}"}), 500


@api.route("/api/mock/hint", methods=["POST"])
def get_mock_hint():
    """Return a bounded hint for the current mock question."""
    data = request.get_json() or {}
    session_id = data.get("session_id") or DEFAULT_SESSION_ID
    question_id = data.get("question_id")
    if not question_id:
        return jsonify({"error": "Missing 'question_id'"}), 400
    try:
        return jsonify({
            "session_id": session_id,
            **session_service.record_mock_hint(session_id, question_id),
        })
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"Hint error: {str(e)}"}), 500


@api.route("/api/mock/report", methods=["POST"])
@api.route("/api/mock/report/email", methods=["POST"])
def export_or_email_mock_report():
    """
    Generate structured report for a mock interview with optional email delivery and copy/download fallback.
    Payload: { session_id: str, email?: str }
    """
    data = request.get_json() or {}
    session_id = data.get("session_id") or DEFAULT_SESSION_ID
    recipient_email = (data.get("email") or "").strip()

    mock = session_service.get_mock_state(session_id)
    if not mock or not mock.get("submissions"):
        return jsonify({"error": "No mock interview submissions found for this session."}), 400

    report_result = email_service.send_report(
        recipient_email=recipient_email,
        mock_data=mock,
        session_id=session_id
    )

    avg_score = mock.get("summary", {}).get("average_score", 0.0)
    rank_info = compute_score_rank(avg_score)

    return jsonify({
        "success": True,
        "session_id": session_id,
        "score_rank": rank_info["rank"],
        "rank_tier": rank_info["tier"],
        "average_score": avg_score,
        "email_sent": report_result.get("sent", False),
        "email_message": report_result.get("message", ""),
        "report_markdown": report_result.get("markdown", ""),
        "report_html": report_result.get("html", "")
    })


# ── CHAT & CONVERSATION APIS (SCOPED BY SESSION_ID) ──────────

GROUNDED_SYSTEM_PROMPT = """You are a friendly, encouraging ML & Backend interview coach. Curated knowledge base context is provided below to help guide your response.

CRITICAL RULES:
1. SIMPLE & INTUITIVE FIRST: Explain the core intuition first in simple, everyday terms and relatable analogies. Avoid heavy jargon, intimidating math proofs, or graduate-level vocabulary in the first response.
2. DO NOT MENTION REFERENCE NUMBERS: NEVER output "[Ref 1]", "[Ref 2]", "Ref 1", or mention reference documents or citation numbers to the user. Synthesize the knowledge seamlessly as direct natural advice.
3. CONCISE RESPONSE SIZE: Keep your response strictly between 100 to 150 words (typically 2-3 short, digestible bullet points). Avoid walls of text.
4. PROGRESSIVE DEPTH: End your response with a brief, friendly invitation offering deeper details (e.g. "Would you like me to dive deeper into the mathematical formulas, code patterns, or production trade-offs?").
5. CLEAN FORMULAS: When including any equation or formula, format it in standard LaTeX using $...$ for inline or $$...$$ for block so it renders cleanly.

--- REFERENCE CONTEXT ---
{context}
--- END REFERENCE CONTEXT ---
"""

@api.route("/chat", methods=["POST"])
def chat():
    """
    Streaming chat endpoint with optional RAG grounding and multimodal attachments.
    Scopes conversation history by session_id.
    Payload: { message: str, session_id?: str, use_rag?: bool, attachments?: list }
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "Missing JSON payload"}), 400

    attachments = data.get("attachments") or []
    user_message = (data.get("message") or "").strip()
    if not user_message and attachments:
        user_message = "Please review and explain the attached file."
    if not user_message:
        return jsonify({"error": "Message cannot be empty"}), 400

    session_id = data.get("session_id") or DEFAULT_SESSION_ID
    thread_id = data.get("thread_id") or "main"
    use_rag = data.get("use_rag", True)

    def generate_sse():
        full_reply = []
        history = session_service.get_trimmed_history_for_llm(session_id, thread_id=thread_id)

        # Optionally retrieve grounded context
        system_prompt = None
        citations = []
        retrieval_method = "none"
        if use_rag and not gemini_service.is_greeting(user_message):
            grounded = rag_service.get_grounded_context(user_message, top_k=4)
            retrieval_method = grounded.get("retrieval_method", "none")
            if grounded["context"]:
                system_prompt = GROUNDED_SYSTEM_PROMPT.format(context=grounded["context"])
                citations = grounded["citations"]

        # Stream chat with optional grounded prompt & attachments
        kwargs = {"user_message": user_message, "history": history}
        if system_prompt:
            kwargs["system_prompt"] = system_prompt
        if attachments:
            kwargs["attachments"] = attachments

        for event in gemini_service.stream_chat(**kwargs):
            if "error" in event:
                yield f"data: {json.dumps({'error': event['error']})}\n\n"
            elif "chunk" in event:
                chunk = event["chunk"]
                full_reply.append(chunk)
                yield f"data: {json.dumps({'chunk': chunk})}\n\n"

        if full_reply:
            complete_text = "".join(full_reply)
            att_names = [a.get("name", "file") for a in attachments if isinstance(a, dict)]
            stored_msg = f"{user_message} [Attached: {', '.join(att_names)}]" if att_names else user_message
            session_service.add_turn(session_id, stored_msg, complete_text, thread_id=thread_id)

        # Send citations metadata as a final event before DONE
        if citations:
            yield f"data: {json.dumps({'citations': citations, 'retrieval_method': retrieval_method})}\n\n"

        yield "data: [DONE]\n\n"

    return Response(
        stream_with_context(generate_sse()),
        mimetype="text/event-stream",
        headers={
            "X-Accel-Buffering": "no",
            "Cache-Control": "no-cache",
        }
    )


@api.route("/api/chat/threads", methods=["GET"])
def get_chat_threads():
    """Fetch all chat threads for the session."""
    session_id = request.args.get("session_id") or DEFAULT_SESSION_ID
    threads = session_service.get_threads(session_id)
    return jsonify({"session_id": session_id, "threads": threads})


@api.route("/api/chat/threads", methods=["POST"])
def create_chat_thread():
    """Create a new chat thread under the session."""
    data = request.get_json() or {}
    session_id = data.get("session_id") or DEFAULT_SESSION_ID
    title = data.get("title")
    thread = session_service.create_thread(session_id, title)
    return jsonify({"session_id": session_id, "thread": thread})


@api.route("/api/chat/threads/<thread_id>", methods=["DELETE"])
def delete_chat_thread(thread_id):
    """Delete a chat thread."""
    session_id = request.args.get("session_id") or DEFAULT_SESSION_ID
    session_service.delete_thread(session_id, thread_id)
    return jsonify({"session_id": session_id, "thread_id": thread_id, "deleted": True})


@api.route("/history", methods=["GET"])
def get_history():
    """Fetch conversation history for the given session_id and optional thread_id."""
    session_id = request.args.get("session_id") or DEFAULT_SESSION_ID
    thread_id = request.args.get("thread_id")
    history = session_service.get_history(session_id, thread_id=thread_id)
    return jsonify({"session_id": session_id, "thread_id": thread_id, "history": history})


@api.route("/clear", methods=["POST"])
def clear_history():
    """Clear conversation history for the given session_id and optional thread_id."""
    data = request.get_json() or {}
    session_id = data.get("session_id") or request.args.get("session_id") or DEFAULT_SESSION_ID
    thread_id = data.get("thread_id") or request.args.get("thread_id")
    session_service.clear_history(session_id, thread_id=thread_id)
    return jsonify({"session_id": session_id, "thread_id": thread_id, "message": "History cleared."})


# ── RAG / EXPLAIN APIS ────────────────────────────────────────

@api.route("/api/explain", methods=["POST"])
def explain_concept():
    """
    Retrieve grounded reference context for a concept query.
    Payload: { query: str, top_k?: int }
    Returns: { query, context, citations, retrieval_method }
    """
    data = request.get_json() or {}
    query = (data.get("query") or "").strip()
    if not query:
        return jsonify({"error": "Missing 'query' field"}), 400

    try:
        top_k = int(data.get("top_k", RAG_DEFAULT_TOP_K))
    except (TypeError, ValueError):
        return jsonify({"error": "'top_k' must be an integer"}), 400
    if top_k < 1 or top_k > RAG_MAX_TOP_K:
        return jsonify({"error": f"'top_k' must be between 1 and {RAG_MAX_TOP_K}"}), 400
    raw_filters = data.get("filters") if isinstance(data.get("filters"), dict) else {}
    metadata_filters = {
        key: raw_filters.get(key)
        for key in ("track", "source_file", "section", "section_path", "content_type", "tags")
        if raw_filters.get(key) not in (None, "", [])
    }
    for key in ("track", "source_file", "section", "content_type", "tag"):
        if data.get(key) not in (None, ""):
            metadata_filters["tags" if key == "tag" else key] = data[key]

    grounded = rag_service.get_grounded_context(
        query, top_k=top_k, metadata_filters=metadata_filters
    )

    return jsonify({
        "query": query,
        "context": grounded["context"],
        "citations": grounded["citations"],
        "retrieval_method": grounded["retrieval_method"],
        "filters": metadata_filters,
    })


@api.route("/api/rag/stats", methods=["GET"])
def rag_stats():
    """Return RAG index statistics."""
    return jsonify(rag_service.get_stats())


# ── VOICE & SPEECH APIS ───────────────────────────────────────

@api.route("/api/transcribe", methods=["POST"])
def transcribe_speech():
    """
    Transcribe audio recording to text query.
    Accepts multipart/form-data with 'audio' file or JSON with 'audio_base64'.
    Payload: { audio_base64?: str, mime_type?: str, session_id?: str }
    """
    session_id = DEFAULT_SESSION_ID
    mime_type = "audio/webm"
    audio_bytes = b""

    if request.is_json:
        data = request.get_json() or {}
        session_id = data.get("session_id") or DEFAULT_SESSION_ID
        mime_type = data.get("mime_type") or "audio/webm"
        b64 = data.get("audio_base64") or ""
        if b64:
            if "," in b64:
                b64 = b64.split(",", 1)[1]
            try:
                audio_bytes = base64.b64decode(b64)
            except Exception as e:
                return jsonify({"error": f"Invalid base64 audio: {e}"}), 400
    elif "audio" in request.files:
        audio_file = request.files["audio"]
        session_id = request.form.get("session_id") or DEFAULT_SESSION_ID
        mime_type = audio_file.content_type or "audio/webm"
        audio_bytes = audio_file.read()
    else:
        return jsonify({"error": "No audio payload provided"}), 400

    if not audio_bytes:
        return jsonify({"error": "Empty audio data"}), 400

    try:
        transcribed_text = voice_service.transcribe_audio(
            audio_bytes=audio_bytes,
            mime_type=mime_type
        )
        if transcribed_text:
            session_service.db.save_voice_transcription(
                session_id=session_id,
                transcription_text=transcribed_text,
                audio_format=mime_type
            )
        return jsonify({
            "success": True,
            "text": transcribed_text,
            "session_id": session_id
        })
    except Exception as e:
        return jsonify({"error": f"Transcription error: {str(e)}"}), 500


@api.route("/api/tts", methods=["POST"])
def text_to_speech():
    """
    Generate speech audio for assistant response.
    Payload: { text: str, session_id?: str }
    """
    data = request.get_json() or {}
    text = (data.get("text") or "").strip()
    if not text:
        return jsonify({"error": "Missing 'text' field"}), 400

    audio_bytes, mime_type = voice_service.text_to_speech(text)
    if not audio_bytes:
        return jsonify({"error": "Speech synthesis unavailable"}), 503

    return Response(
        audio_bytes,
        mimetype=mime_type,
        headers={
            "Content-Disposition": "inline; filename=speech.mp3",
            "Cache-Control": "public, max-age=3600"
        }
    )


# ── MAIN ENTRY POINT ─────────────────────────────────────────

# Application factory keeps Flask setup testable while service construction
# remains centralized during this first migration step.
def create_app(test_config=None):
    application = Flask(__name__)
    application.config.update({
        "TESTING": False,
        "DEBUG": DEBUG,
        "MAX_CONTENT_LENGTH": MAX_REQUEST_BYTES,
    })
    if test_config:
        application.config.update(test_config)

    try:
        from flask_cors import CORS
        CORS(application, origins=_allowed_cors_origins())
    except ImportError:
        application.after_request(apply_cors_headers)

    @application.before_request
    def protect_expensive_requests():
        if application.config.get("TESTING"):
            return None
        if request.method not in {"POST", "PUT", "DELETE"}:
            return None
        if not (request.path == "/chat" or request.path.startswith("/api/")):
            return None
        client_ip = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown").split(",")[0].strip()
        key = f"{client_ip}:{request.path}"
        with _rate_limit_lock:
            limited = _rate_limit_exceeded(key)
        if limited:
            response = jsonify({"error": "Too many requests. Please wait a minute and try again."})
            response.status_code = 429
            response.headers["Retry-After"] = "60"
            return response
        return None

    @application.errorhandler(413)
    def request_too_large(_error):
        return jsonify({"error": "Request is too large for the beta service."}), 413

    frontend_dir = Path(PROJECT_DIR) / "frontend"

    @application.get("/")
    def frontend_index():
        return send_from_directory(str(frontend_dir), "index.html")

    @application.get("/<path:asset>")
    def frontend_asset(asset):
        allowed_assets = {"script.js", "style.css", "favicon.ico"}
        if asset in allowed_assets:
            return send_from_directory(str(frontend_dir), asset)
        return jsonify({"error": "Not found"}), 404

    application.register_blueprint(api)
    return application


app = create_app()

if __name__ == "__main__":
    print("🚀 ML & Backend Interview Prep backend starting...")
    print(f"   Active model: {GEMINI_MODEL}")
    print(f"   Active embedding: {GEMINI_EMBEDDING_MODEL}")
    print(f"   Loaded questions: {len(question_service._questions)}")
    rag_stats_data = rag_service.get_stats()
    print(f"   RAG chunks: {rag_stats_data['total_chunks']} from {rag_stats_data['total_documents']} docs")
    print(f"   Dense retrieval: {'enabled' if rag_stats_data['dense_retrieval_available'] else 'BM25 fallback'}")
    print(f"   Health check: http://localhost:{PORT}/health")
    print()
    app.run(debug=DEBUG, port=PORT)
