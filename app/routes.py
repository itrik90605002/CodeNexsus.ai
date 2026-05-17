from __future__ import annotations

from pathlib import Path

from flask import Blueprint, current_app, jsonify, render_template, request

from .agents import MultiAgentOrchestrator
from .extensions import db
from .models import ChatMessage, ChatSession, UploadedAsset
from .services.file_service import save_upload

bp = Blueprint("main", __name__)


@bp.get("/")
def index():
    return render_template("index.html")


@bp.get("/api/health")
def health():
    database_uri = current_app.config["SQLALCHEMY_DATABASE_URI"]
    database = "mysql" if database_uri.startswith("mysql") else "sqlite"
    ai_provider = current_app.config.get("AI_PROVIDER", "openai")
    provider_key = "GEMINI_API_KEY" if ai_provider == "gemini" else "OPENAI_API_KEY"
    return jsonify(
        {
            "status": "ok",
            "app": "NOVA.ai",
            "database": database,
            "ai_provider": ai_provider,
            "ai_configured": bool(current_app.config.get(provider_key)),
            "openai_configured": bool(current_app.config.get("OPENAI_API_KEY")),
            "gemini_configured": bool(current_app.config.get("GEMINI_API_KEY")),
            "supported_languages": current_app.config.get("SUPPORTED_LANGUAGES", []),
        }
    )


@bp.get("/api/sessions")
def sessions():
    rows = ChatSession.query.order_by(ChatSession.updated_at.desc()).limit(40).all()
    return jsonify({"sessions": [row.to_dict() for row in rows]})


@bp.post("/api/sessions")
def create_session():
    session = ChatSession(title="New chat")
    db.session.add(session)
    db.session.commit()
    return jsonify({"session": session.to_dict()}), 201


@bp.get("/api/history/<session_id>")
def history(session_id: str):
    session = ChatSession.query.get_or_404(session_id)
    messages = ChatMessage.query.filter_by(session_id=session.id).order_by(ChatMessage.created_at.asc()).all()
    return jsonify({"session": session.to_dict(), "messages": [message.to_dict() for message in messages]})


@bp.post("/api/chat")
def chat():
    message = request.form.get("message", "").strip()
    session_id = request.form.get("session_id", "").strip()
    language = request.form.get("language", "Auto").strip() or "Auto"
    output_mode = request.form.get("output_mode", "auto").strip().lower() or "auto"
    files = [file for file in request.files.getlist("files") if file and file.filename]

    session = ChatSession.query.get(session_id) if session_id else None
    if session is None:
        session = ChatSession(title=_title_from_message(message), language=language)
        db.session.add(session)
        db.session.flush()
    else:
        session.language = language

    upload_folder = Path(current_app.config["UPLOAD_FOLDER"])
    saved_uploads = [save_upload(file, upload_folder) for file in files]

    input_type = _input_type(saved_uploads)
    user_message = ChatMessage(
        session_id=session.id,
        role="user",
        content=message or _file_only_content(saved_uploads),
        input_type=input_type,
        output_type="text",
        metadata_json={"uploads": [upload.original_name for upload in saved_uploads]},
    )
    db.session.add(user_message)
    db.session.flush()

    for upload in saved_uploads:
        db.session.add(
            UploadedAsset(
                session_id=session.id,
                message_id=user_message.id,
                original_name=upload.original_name,
                stored_name=upload.stored_name,
                file_path=str(upload.path),
                mime_type=upload.mime_type,
                category=upload.category,
                size_bytes=upload.size_bytes,
            )
        )

    history_items = _history_for_session(session.id)
    orchestrator = MultiAgentOrchestrator(current_app.config)
    result = orchestrator.handle(message, saved_uploads, history_items, output_mode=output_mode)

    assistant_message = ChatMessage(
        session_id=session.id,
        role="assistant",
        content=result["reply"],
        input_type=result["input_type"],
        output_type=result["output_type"],
        audio_url=result.get("audio_url"),
        video_url=result.get("video_url"),
        media_url=result.get("media_url"),
        metadata_json={
            "corrected_message": result["corrected_message"],
            "sentiment": result["sentiment"],
            "agent_trace": result["agent_trace"],
            "openai_enabled": result["openai_enabled"],
        },
    )
    db.session.add(assistant_message)

    if session.title == "New chat":
        session.title = _title_from_message(message or result["reply"])

    db.session.commit()

    return jsonify(
        {
            "session": session.to_dict(),
            "user_message": user_message.to_dict(),
            "assistant_message": assistant_message.to_dict(),
            "result": result,
        }
    )


def _history_for_session(session_id: str) -> list[dict[str, str]]:
    rows = (
        ChatMessage.query.filter_by(session_id=session_id)
        .order_by(ChatMessage.created_at.desc())
        .limit(12)
        .all()
    )
    return [{"role": row.role, "content": row.content} for row in reversed(rows)]


def _title_from_message(message: str) -> str:
    cleaned = " ".join((message or "New chat").split())
    return cleaned[:60] if cleaned else "New chat"


def _input_type(saved_uploads) -> str:
    if not saved_uploads:
        return "text"
    categories = {upload.category for upload in saved_uploads}
    return categories.pop() if len(categories) == 1 else "mixed"


def _file_only_content(saved_uploads) -> str:
    if not saved_uploads:
        return "[Empty message]"
    names = ", ".join(upload.original_name for upload in saved_uploads)
    return f"Uploaded: {names}"
