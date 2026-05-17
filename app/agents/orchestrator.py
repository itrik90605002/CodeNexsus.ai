from __future__ import annotations

from pathlib import Path
from typing import Any

from app.agents.astrology_agent import AstrologyAgent
from app.agents.audio_agent import AudioAgent
from app.agents.autocorrect_agent import AutoCorrectAgent
from app.agents.document_agent import DocumentAgent
from app.agents.media_editor_agent import MediaEditorAgent
from app.agents.ocr_agent import OCRAgent
from app.agents.research_guard import ResearchGuard
from app.agents.sentiment_agent import SentimentAgent
from app.agents.video_agent import VideoAgent
from app.services.file_service import SavedUpload
from app.services.gemini_service import GeminiService
from app.services.openai_service import OpenAIService
from app.services.prompt_builder import build_system_prompt, build_user_prompt


class MultiAgentOrchestrator:
    def __init__(self, app_config: dict[str, Any]):
        self.config = app_config
        self.ai_provider = app_config.get("AI_PROVIDER", "openai")
        self.ai = GeminiService(app_config) if self.ai_provider == "gemini" else OpenAIService(app_config)
        self.openai = self.ai
        self.autocorrect = AutoCorrectAgent(app_config.get("AUTO_CORRECT_ENABLED", True))
        self.sentiment = SentimentAgent()
        self.document = DocumentAgent()
        self.ocr = OCRAgent(self.ai)
        self.audio = AudioAgent(self.ai)
        self.video = VideoAgent(self.ai, Path(app_config["GENERATED_FOLDER"]))
        self.media_editor = MediaEditorAgent(Path(app_config["GENERATED_FOLDER"]), self.ai)
        self.astrology = AstrologyAgent(self.ai)
        self.research_guard = ResearchGuard(app_config.get("TRUSTED_SOURCE_DOMAINS", []))

    def handle(
        self,
        message: str,
        uploads: list[SavedUpload],
        history: list[dict[str, str]],
        output_mode: str = "auto",
    ) -> dict[str, Any]:
        corrected = self.autocorrect.correct(message or "")
        extracted_context: list[str] = []
        agent_trace: list[dict[str, Any]] = []
        audio_transcripts: list[str] = []
        primary_input_type = "text"
        summary_video_url = None
        edited_media_url = None

        for upload in uploads:
            primary_input_type = upload.category if primary_input_type == "text" else "mixed"
            result = self._extract_upload(upload, corrected)
            if result.text:
                extracted_context.append(f"[{upload.category.upper()} {upload.original_name}]\n{result.text}")
                if upload.category == "audio" and self._looks_like_transcript(result.text):
                    audio_transcripts.append(result.text)
            if result.data.get("summary_video_url"):
                summary_video_url = result.data["summary_video_url"]
            agent_trace.append(
                {
                    "agent": self._agent_for_category(upload.category),
                    "file": upload.original_name,
                    "warnings": result.warnings,
                    "data": result.data,
                }
            )

        if audio_transcripts:
            voice_command = "\n".join(audio_transcripts).strip()
            corrected = self.autocorrect.correct(f"{corrected}\n\n{voice_command}".strip())
            agent_trace.append(
                {
                    "agent": self.audio.name,
                    "file": "voice command",
                    "warnings": [],
                    "data": {"transcript_promoted_to_command": True},
                }
            )

        sentiment = self.sentiment.analyze(" ".join([corrected, *(upload.original_name for upload in uploads)]))

        if self._is_edit_command(corrected):
            for upload in uploads:
                if upload.category not in {"image", "video"}:
                    continue
                edit_result = self._edit_upload(upload, corrected)
                if edit_result.data.get("media_url"):
                    edited_media_url = edit_result.data["media_url"]
                agent_trace.append(
                    {
                        "agent": self.media_editor.name,
                        "file": upload.original_name,
                        "warnings": edit_result.warnings,
                        "data": edit_result.data,
                    }
                )

        agent_notes = [
            f"Autocorrect: {'changed input' if corrected != (message or '') else 'no change'}",
            f"Sentiment: {sentiment['label']} ({sentiment['score']})",
            self.research_guard.instruction(),
        ]

        if self.astrology.should_handle(corrected):
            reply = self.astrology.answer(corrected, history=history)
            agent_trace.append({"agent": self.astrology.name, "warnings": [], "data": {"handled": True}})
        else:
            system_prompt = build_system_prompt(
                self.config.get("SUPPORTED_LANGUAGES", []),
                self.config.get("TRUSTED_SOURCE_DOMAINS", []),
            )
            user_prompt = build_user_prompt(message or "", corrected, extracted_context, sentiment, agent_notes)
            reply = self.ai.chat(system_prompt, user_prompt, history=history)

        wants_audio = (
            output_mode == "audio"
            or (output_mode == "auto" and primary_input_type == "audio")
            or self._requests_audio_output(corrected)
        )
        audio_url = self.ai.synthesize_speech(reply) if wants_audio else None
        if wants_audio:
            agent_trace.append(
                {
                    "agent": "VoiceOutputAgent",
                    "file": None,
                    "warnings": [] if audio_url else ["Voice output could not be generated. Check provider quota, TTS model access, and API key."],
                    "data": {"requested": True, "generated": bool(audio_url)},
                }
            )
            if audio_url is None:
                reply = (
                    f"{reply}\n\n"
                    "Voice output could not be generated right now. Please check your AI provider quota, "
                    "TTS model access, and API key, then try again."
                )

        if "summar" in corrected.lower() and any(upload.category == "video" for upload in uploads) and not summary_video_url:
            summary_video_url = self.video.create_summary_video(reply)

        return {
            "reply": reply,
            "corrected_message": corrected,
            "input_type": primary_input_type,
            "output_type": "audio+text" if audio_url else "text",
            "audio_url": audio_url,
            "video_url": summary_video_url,
            "media_url": edited_media_url,
            "sentiment": sentiment,
            "agent_trace": agent_trace,
            "ai_provider": self.ai_provider,
            "ai_enabled": self.ai.available,
            "openai_enabled": self.ai.available,
        }

    def _extract_upload(self, upload: SavedUpload, command: str):
        if upload.category == "image":
            return self.ocr.extract(upload.path)
        if upload.category == "audio":
            return self.audio.transcribe(upload.path)
        if upload.category == "video":
            return self.video.analyze(upload.path, command)
        return self.document.extract(upload.path)

    def _edit_upload(self, upload: SavedUpload, command: str):
        if upload.category == "image":
            return self.media_editor.edit_image(upload.path, command)
        if upload.category == "video":
            return self.media_editor.edit_video(upload.path, command)
        return self.document.extract(upload.path)

    def _agent_for_category(self, category: str) -> str:
        return {
            "image": self.ocr.name,
            "audio": self.audio.name,
            "video": self.video.name,
            "document": self.document.name,
        }.get(category, self.document.name)

    def _is_edit_command(self, message: str) -> bool:
        lower = message.lower()
        return any(
            keyword in lower
            for keyword in [
                "edit",
                "photo",
                "image",
                "video edit",
                "trim",
                "mute",
                "blur",
                "sharpen",
                "bright",
                "contrast",
                "rotate",
            "remove background",
            ]
        )

    def _looks_like_transcript(self, text: str) -> bool:
        lower = text.lower()
        failure_markers = [
            "failed",
            "unavailable",
            "requires openai_api_key",
            "could not",
            "error:",
            "rate-limited",
            "quota",
            "could not authenticate",
            "try again shortly",
        ]
        return bool(text.strip()) and not any(marker in lower for marker in failure_markers)

    def _requests_audio_output(self, message: str) -> bool:
        lower = message.lower()
        phrases = [
            "audio output",
            "voice output",
            "reply in audio",
            "reply back in audio",
            "reply in voice",
            "speak the answer",
            "speak this",
            "text and audio",
            "audio and text",
            "both textual and audio",
            "both text and audio",
            "voice format",
        ]
        return any(phrase in lower for phrase in phrases)
