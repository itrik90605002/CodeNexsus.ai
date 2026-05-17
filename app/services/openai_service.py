from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Any
from uuid import uuid4


class OpenAIService:
    def __init__(self, app_config: dict[str, Any]):
        self.api_key = app_config.get("OPENAI_API_KEY", "")
        self.llm_model = app_config.get("OPENAI_LLM_MODEL", "gpt-5.4-mini")
        self.reasoning_model = app_config.get("OPENAI_REASONING_MODEL", "gpt-5.5")
        self.transcription_model = app_config.get("OPENAI_TRANSCRIPTION_MODEL", "gpt-4o-transcribe")
        self.tts_model = app_config.get("OPENAI_TTS_MODEL", "gpt-4o-mini-tts")
        self.image_model = app_config.get("OPENAI_IMAGE_MODEL", "gpt-image-2")
        self.voice = app_config.get("OPENAI_TTS_VOICE", "alloy")
        self.generated_folder = Path(app_config["GENERATED_FOLDER"])
        self.client = None

        if self.api_key:
            try:
                from openai import OpenAI

                self.client = OpenAI(api_key=self.api_key)
            except Exception:
                self.client = None

    @property
    def available(self) -> bool:
        return self.client is not None

    def chat(self, system_prompt: str, user_prompt: str, history: list[dict[str, str]] | None = None) -> str:
        if not self.available:
            return self._offline_reply(user_prompt)

        conversation = []
        for item in history or []:
            role = item.get("role", "user")
            content = item.get("content", "")
            if content:
                conversation.append({"role": role, "content": content})
        conversation.append({"role": "user", "content": user_prompt})

        try:
            response = self.client.responses.create(
                model=self.llm_model,
                instructions=system_prompt,
                input=conversation,
            )
            return getattr(response, "output_text", "") or self._stringify_response(response)
        except Exception as exc:
            return self._friendly_error(exc)

    def vision_text(self, prompt: str, image_path: Path) -> str:
        if not self.available:
            return ""

        data_url = self._to_data_url(image_path)
        try:
            response = self.client.responses.create(
                model=self.llm_model,
                input=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "input_text", "text": prompt},
                            {"type": "input_image", "image_url": data_url},
                        ],
                    }
                ],
            )
            return getattr(response, "output_text", "") or self._stringify_response(response)
        except Exception:
            return ""

    def transcribe(self, audio_path: Path) -> str:
        if not self.available:
            return ""

        try:
            with audio_path.open("rb") as file:
                transcript = self.client.audio.transcriptions.create(
                    model=self.transcription_model,
                    file=file,
                )
            return getattr(transcript, "text", "") or str(transcript)
        except Exception as exc:
            return f"Audio transcription failed: {exc}"

    def synthesize_speech(self, text: str) -> str | None:
        if not self.available:
            return None

        output_path = self.generated_folder / f"nova_voice_{uuid4().hex}.mp3"
        try:
            speech = self.client.audio.speech.create(
                model=self.tts_model,
                voice=self.voice,
                input=text[:3500],
            )
            if hasattr(speech, "write_to_file"):
                speech.write_to_file(output_path)
            else:
                output_path.write_bytes(getattr(speech, "content", bytes(speech)))
            return f"/static/generated/{output_path.name}"
        except Exception:
            return None

    def edit_image_with_openai(self, image_path: Path, prompt: str) -> str | None:
        if not self.available:
            return None

        output_path = self.generated_folder / f"nova_image_{uuid4().hex}.png"
        try:
            with image_path.open("rb") as image_file:
                result = self.client.images.edit(
                    model=self.image_model,
                    image=image_file,
                    prompt=prompt,
                )
            image_b64 = result.data[0].b64_json
            output_path.write_bytes(base64.b64decode(image_b64))
            return f"/static/generated/{output_path.name}"
        except Exception:
            return None

    def _to_data_url(self, image_path: Path) -> str:
        suffix = image_path.suffix.lower().lstrip(".") or "png"
        mime = "jpeg" if suffix == "jpg" else suffix
        encoded = base64.b64encode(image_path.read_bytes()).decode("ascii")
        return f"data:image/{mime};base64,{encoded}"

    def _offline_reply(self, user_prompt: str) -> str:
        preview = user_prompt.strip().replace("\n", " ")
        if len(preview) > 280:
            preview = f"{preview[:280]}..."
        return (
            "NOVA.ai is running in local/offline mode. I captured the input and agent analysis, "
            "but set OPENAI_API_KEY in .env to enable full LLM reasoning, multilingual generation, "
            f"voice output, and vision-backed extraction. Current request preview: {preview}"
        )

    def _friendly_error(self, exc: Exception) -> str:
        error_text = str(exc).lower()
        if "insufficient_quota" in error_text or "quota" in error_text or "429" in error_text:
            return (
                "NOVA.ai is temporarily rate-limited by OpenAI or the API project has no available quota. "
                "Please check billing/usage or try again later."
            )
        if "api_key" in error_text or "unauthorized" in error_text or "permission" in error_text:
            return "NOVA.ai could not authenticate with OpenAI. Please check your OPENAI_API_KEY in the .env file."
        return "NOVA.ai could not reach the OpenAI model right now. Please try again shortly."

    def _stringify_response(self, response: Any) -> str:
        try:
            return json.dumps(response.model_dump(), ensure_ascii=False)[:4000]
        except Exception:
            return str(response)[:4000]
