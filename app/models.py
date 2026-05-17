from datetime import datetime, timezone
from uuid import uuid4

from .extensions import db


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ChatSession(db.Model):
    __tablename__ = "chat_sessions"

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid4()))
    title = db.Column(db.String(180), nullable=False, default="New chat")
    language = db.Column(db.String(40), nullable=False, default="Auto")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    messages = db.relationship("ChatMessage", backref="session", lazy=True, cascade="all, delete-orphan")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "language": self.language,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }


class ChatMessage(db.Model):
    __tablename__ = "chat_messages"

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.String(36), db.ForeignKey("chat_sessions.id"), nullable=False, index=True)
    role = db.Column(db.String(20), nullable=False)
    content = db.Column(db.Text, nullable=False)
    input_type = db.Column(db.String(40), nullable=False, default="text")
    output_type = db.Column(db.String(40), nullable=False, default="text")
    audio_url = db.Column(db.String(400), nullable=True)
    video_url = db.Column(db.String(400), nullable=True)
    media_url = db.Column(db.String(400), nullable=True)
    metadata_json = db.Column(db.JSON, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "session_id": self.session_id,
            "role": self.role,
            "content": self.content,
            "input_type": self.input_type,
            "output_type": self.output_type,
            "audio_url": self.audio_url,
            "video_url": self.video_url,
            "media_url": self.media_url,
            "metadata": self.metadata_json or {},
            "created_at": self.created_at.isoformat(),
        }


class UploadedAsset(db.Model):
    __tablename__ = "uploaded_assets"

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.String(36), db.ForeignKey("chat_sessions.id"), nullable=False, index=True)
    message_id = db.Column(db.Integer, db.ForeignKey("chat_messages.id"), nullable=True, index=True)
    original_name = db.Column(db.String(260), nullable=False)
    stored_name = db.Column(db.String(320), nullable=False)
    file_path = db.Column(db.String(600), nullable=False)
    mime_type = db.Column(db.String(140), nullable=True)
    category = db.Column(db.String(40), nullable=False, default="unknown")
    size_bytes = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "session_id": self.session_id,
            "original_name": self.original_name,
            "stored_name": self.stored_name,
            "mime_type": self.mime_type,
            "category": self.category,
            "size_bytes": self.size_bytes,
            "created_at": self.created_at.isoformat(),
        }


class AgentRun(db.Model):
    __tablename__ = "agent_runs"

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.String(36), db.ForeignKey("chat_sessions.id"), nullable=False, index=True)
    agent_name = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(30), nullable=False, default="completed")
    detail = db.Column(db.Text, nullable=True)
    metadata_json = db.Column(db.JSON, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "session_id": self.session_id,
            "agent_name": self.agent_name,
            "status": self.status,
            "detail": self.detail,
            "metadata": self.metadata_json or {},
            "created_at": self.created_at.isoformat(),
        }
