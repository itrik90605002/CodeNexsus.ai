from __future__ import annotations

from pathlib import Path

from .base import AgentResult


class AudioAgent:
    name = "AudioAgent"

    def __init__(self, ai_service):
        self.ai_service = ai_service

    def transcribe(self, path: Path) -> AgentResult:
        transcript = self.ai_service.transcribe(path)
        if transcript:
            if self._is_provider_problem(transcript):
                return AgentResult(text="", warnings=[transcript])
            return AgentResult(text=transcript)
        return AgentResult(
            text="",
            warnings=["Audio was received, but transcription needs a working AI provider key, quota, and audio-capable model."],
        )

    def _is_provider_problem(self, text: str) -> bool:
        lower = text.lower()
        markers = [
            "rate-limited",
            "quota",
            "could not reach",
            "could not authenticate",
            "try again shortly",
            "unavailable",
            "failed",
        ]
        return any(marker in lower for marker in markers)
