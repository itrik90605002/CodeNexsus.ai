from __future__ import annotations

import mimetypes
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename


IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff", ".gif"}
AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".ogg", ".flac", ".aac", ".webm"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v"}
DOCUMENT_EXTENSIONS = {".txt", ".md", ".pdf", ".docx", ".csv", ".json", ".xml", ".html", ".rtf"}


@dataclass
class SavedUpload:
    original_name: str
    stored_name: str
    path: Path
    mime_type: str
    category: str
    size_bytes: int

    @property
    def public_url(self) -> str:
        return f"/static/uploads/{self.stored_name}"


def classify_file(filename: str, mime_type: str = "") -> str:
    extension = Path(filename).suffix.lower()
    if extension in IMAGE_EXTENSIONS or mime_type.startswith("image/"):
        return "image"
    if extension in AUDIO_EXTENSIONS or mime_type.startswith("audio/"):
        return "audio"
    if extension in VIDEO_EXTENSIONS or mime_type.startswith("video/"):
        return "video"
    if extension in DOCUMENT_EXTENSIONS:
        return "document"
    return "unknown"


def save_upload(file: FileStorage, upload_folder: Path) -> SavedUpload:
    raw_name = file.filename or "upload.bin"
    safe_name = secure_filename(raw_name) or "upload.bin"
    stored_name = f"{uuid4().hex}_{safe_name}"
    destination = upload_folder / stored_name
    file.save(destination)

    mime_type = file.mimetype or mimetypes.guess_type(raw_name)[0] or "application/octet-stream"
    return SavedUpload(
        original_name=raw_name,
        stored_name=stored_name,
        path=destination,
        mime_type=mime_type,
        category=classify_file(raw_name, mime_type),
        size_bytes=destination.stat().st_size,
    )
