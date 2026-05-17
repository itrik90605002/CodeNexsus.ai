import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _truthy(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def build_database_uri() -> str:
    explicit_url = os.getenv("DATABASE_URL")
    if explicit_url:
        return explicit_url

    mysql_database = os.getenv("MYSQL_DATABASE")
    mysql_user = os.getenv("MYSQL_USER")
    mysql_password = os.getenv("MYSQL_PASSWORD")
    mysql_host = os.getenv("MYSQL_HOST")
    if mysql_database and mysql_user and mysql_host and os.getenv("USE_MYSQL", "").lower() == "true":
        port = os.getenv("MYSQL_PORT", "3306")
        return f"mysql+pymysql://{mysql_user}:{mysql_password}@{mysql_host}:{port}/{mysql_database}?charset=utf8mb4"

    sqlite_path = BASE_DIR / "instance" / "nova.sqlite3"
    return f"sqlite:///{sqlite_path.as_posix()}"


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-nova-secret")
    SQLALCHEMY_DATABASE_URI = build_database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH_MB", "120")) * 1024 * 1024

    UPLOAD_FOLDER = BASE_DIR / "app" / "static" / "uploads"
    GENERATED_FOLDER = BASE_DIR / "app" / "static" / "generated"

    AI_PROVIDER = os.getenv("AI_PROVIDER", "openai").strip().lower()

    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    OPENAI_LLM_MODEL = os.getenv("OPENAI_LLM_MODEL", "gpt-5.4-mini")
    OPENAI_REASONING_MODEL = os.getenv("OPENAI_REASONING_MODEL", "gpt-5.5")
    OPENAI_TRANSCRIPTION_MODEL = os.getenv("OPENAI_TRANSCRIPTION_MODEL", "gpt-4o-transcribe")
    OPENAI_TTS_MODEL = os.getenv("OPENAI_TTS_MODEL", "gpt-4o-mini-tts")
    OPENAI_IMAGE_MODEL = os.getenv("OPENAI_IMAGE_MODEL", "gpt-image-2")
    OPENAI_TTS_VOICE = os.getenv("OPENAI_TTS_VOICE", "alloy")

    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_LLM_MODEL = os.getenv("GEMINI_LLM_MODEL", "gemini-2.5-flash")
    GEMINI_REASONING_MODEL = os.getenv("GEMINI_REASONING_MODEL", "gemini-2.5-pro")
    GEMINI_TRANSCRIPTION_MODEL = os.getenv("GEMINI_TRANSCRIPTION_MODEL", "gemini-2.5-flash")
    GEMINI_TTS_MODEL = os.getenv("GEMINI_TTS_MODEL", "gemini-2.5-flash-preview-tts")
    GEMINI_IMAGE_MODEL = os.getenv("GEMINI_IMAGE_MODEL", "gemini-2.5-flash-image")
    GEMINI_TTS_VOICE = os.getenv("GEMINI_TTS_VOICE", "Kore")

    AUTO_CORRECT_ENABLED = _truthy(os.getenv("AUTO_CORRECT_ENABLED"), True)

    SUPPORTED_LANGUAGES = ["English", "Hindi", "Marwari", "Sanskrit", "Gujarati"]
    TRUSTED_SOURCE_DOMAINS = [
        "openai.com",
        "developers.openai.com",
        "platform.openai.com",
        "huggingface.co",
        "kaggle.com",
        "ai4bharat.org",
        "indicnlp.ai4bharat.org",
        "wikipedia.org",
        "who.int",
        "un.org",
        "gov.in",
        "ac.in",
        "edu",
    ]
