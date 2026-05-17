from __future__ import annotations

import base64
import mimetypes
import wave
from pathlib import Path
from typing import Any
from uuid import uuid4


class GeminiService:
    def __init__(self, app_config: dict[str, Any]):
        self.api_key = app_config.get("GEMINI_API_KEY", "")
        self.llm_model = app_config.get("GEMINI_LLM_MODEL", "gemini-2.5-flash")
        self.reasoning_model = app_config.get("GEMINI_REASONING_MODEL", "gemini-2.5-pro")
        self.transcription_model = app_config.get("GEMINI_TRANSCRIPTION_MODEL", self.llm_model)
        self.tts_model = app_config.get("GEMINI_TTS_MODEL", "gemini-2.5-flash-preview-tts")
        self.image_model = app_config.get("GEMINI_IMAGE_MODEL", "gemini-2.5-flash-image")
        self.voice = app_config.get("GEMINI_TTS_VOICE", "Kore")
        self.generated_folder = Path(app_config["GENERATED_FOLDER"])
        self.client = None
        self.types = None

        if self.api_key:
            try:
                from google import genai
                from google.genai import types

                self.client = genai.Client(api_key=self.api_key)
                self.types = types
            except Exception:
                self.client = None

    @property
    def available(self) -> bool:
        return self.client is not None

    def chat(self, system_prompt: str, user_prompt: str, history: list[dict[str, str]] | None = None) -> str:
        if not self.available:
            return self._offline_reply(user_prompt)

        history_text = self._history_to_text(history or [])
        prompt = f"{system_prompt}\n\nConversation history:\n{history_text}\n\nUser request:\n{user_prompt}"
        try:
            response = self.client.models.generate_content(model=self.llm_model, contents=prompt)
            return getattr(response, "text", "") or self._parts_to_text(response) or "Gemini returned an empty response."
        except Exception as exc:
            return self._friendly_error(exc)

    def vision_text(self, prompt: str, image_path: Path) -> str:
        if not self.available:
            return ""

        try:
            from PIL import Image

            image = Image.open(image_path)
            response = self.client.models.generate_content(model=self.llm_model, contents=[prompt, image])
            return getattr(response, "text", "") or self._parts_to_text(response)
        except Exception:
            return ""

    def transcribe(self, audio_path: Path) -> str:
        if not self.available:
            return ""

        return self._analyze_bytes_file(
            audio_path,
            "Transcribe this audio accurately. Preserve the original language. Return only the transcript.",
            self.transcription_model,
        )

    def analyze_video_file(self, video_path: Path, prompt: str) -> str:
        if not self.available:
            return ""

        return self._analyze_file(video_path, prompt, self.llm_model)

    def synthesize_speech(self, text: str) -> str | None:
        if not self.available or self.types is None:
            return None

        try:
            response = self.client.models.generate_content(
                model=self.tts_model,
                contents=f"Read this response naturally:\n\n{text[:3500]}",
                config=self.types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=self.types.SpeechConfig(
                        voice_config=self.types.VoiceConfig(
                            prebuilt_voice_config=self.types.PrebuiltVoiceConfig(voice_name=self.voice)
                        )
                    ),
                ),
            )
            audio_bytes, mime_type = self._first_inline_bytes(response)
            if not audio_bytes:
                return None

            output_path = self.generated_folder / f"nova_gemini_voice_{uuid4().hex}.wav"
            if "wav" in mime_type.lower():
                output_path.write_bytes(audio_bytes)
            else:
                self._write_pcm_wav(output_path, audio_bytes)
            return f"/static/generated/{output_path.name}"
        except Exception:
            return None

    def edit_image_with_openai(self, image_path: Path, prompt: str) -> str | None:
        return self.edit_image(image_path, prompt)

    def edit_image(self, image_path: Path, prompt: str) -> str | None:
        if not self.available or self.types is None:
            return None

        try:
            from PIL import Image

            image = Image.open(image_path)
            response = self.client.models.generate_content(
                model=self.image_model,
                contents=[prompt, image],
                config=self.types.GenerateContentConfig(response_modalities=["TEXT", "IMAGE"]),
            )
            image_bytes, _ = self._first_inline_bytes(response)
            if not image_bytes:
                return None

            output_path = self.generated_folder / f"nova_gemini_image_{uuid4().hex}.png"
            output_path.write_bytes(image_bytes)
            return f"/static/generated/{output_path.name}"
        except Exception:
            return None

    def _analyze_file(self, path: Path, prompt: str, model: str) -> str:
        try:
            uploaded_file = self.client.files.upload(file=str(path))
            response = self.client.models.generate_content(model=model, contents=[prompt, uploaded_file])
            return getattr(response, "text", "") or self._parts_to_text(response)
        except Exception as exc:
            return self._friendly_error(exc)

    def _analyze_bytes_file(self, path: Path, prompt: str, model: str) -> str:
        if self.types is None:
            return self._analyze_file(path, prompt, model)

        mime_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        try:
            file_part = self.types.Part.from_bytes(data=path.read_bytes(), mime_type=mime_type)
            response = self.client.models.generate_content(model=model, contents=[prompt, file_part])
            return getattr(response, "text", "") or self._parts_to_text(response)
        except Exception:
            return self._analyze_file(path, prompt, model)

    def _first_inline_bytes(self, response: Any) -> tuple[bytes | None, str]:
        candidates = getattr(response, "candidates", []) or []
        for candidate in candidates:
            content = getattr(candidate, "content", None)
            for part in getattr(content, "parts", []) or []:
                inline_data = getattr(part, "inline_data", None)
                if inline_data and getattr(inline_data, "data", None):
                    data = inline_data.data
                    if isinstance(data, str):
                        data = base64.b64decode(data)
                    return data, getattr(inline_data, "mime_type", "") or ""
        return None, ""

    def _parts_to_text(self, response: Any) -> str:
        texts = []
        candidates = getattr(response, "candidates", []) or []
        for candidate in candidates:
            content = getattr(candidate, "content", None)
            for part in getattr(content, "parts", []) or []:
                if getattr(part, "text", None):
                    texts.append(part.text)
        return "\n".join(texts).strip()

    def _history_to_text(self, history: list[dict[str, str]]) -> str:
        if not history:
            return "No previous messages."
        return "\n".join(f"{item.get('role', 'user')}: {item.get('content', '')}" for item in history[-10:])

    def _write_pcm_wav(self, output_path: Path, audio_bytes: bytes, sample_rate: int = 24000) -> None:
        with wave.open(str(output_path), "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(audio_bytes)

    def _offline_reply(self, user_prompt: str) -> str:
        preview = user_prompt.strip().replace("\n", " ")
        if len(preview) > 280:
            preview = f"{preview[:280]}..."
        return (
            "NOVA.ai is running in local/offline mode. Set GEMINI_API_KEY in .env and install "
            f"google-genai to enable Gemini reasoning. Current request preview: {preview}"
        )

    def _friendly_error(self, exc: Exception) -> str:
        error_text = str(exc).lower()
        if "resource_exhausted" in error_text or "quota" in error_text or "429" in error_text:
            return (
                "NOVA.ai is temporarily rate-limited by Gemini. Please wait a little and try again, "
                "or use a Gemini API key/project with more available quota."
            )
        if "api_key" in error_text or "permission" in error_text or "unauthorized" in error_text:
            return "NOVA.ai could not authenticate with Gemini. Please check your GEMINI_API_KEY in the .env file."
        return "NOVA.ai could not reach the Gemini model right now. Please try again shortly."
