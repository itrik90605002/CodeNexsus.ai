from __future__ import annotations

from app.services.openai_service import OpenAIService


class AstrologyAgent:
    name = "AstrologyAgent"
    KEYWORDS = {
        "astrology",
        "horoscope",
        "zodiac",
        "kundli",
        "janam",
        "rashifal",
        "rashi",
        "जन्म",
        "कुंडली",
        "राशि",
        "જ્યોતિષ",
    }

    def __init__(self, openai_service: OpenAIService):
        self.openai_service = openai_service

    def should_handle(self, text: str) -> bool:
        lower = text.lower()
        return any(keyword in lower for keyword in self.KEYWORDS)

    def answer(self, text: str, history: list[dict[str, str]] | None = None) -> str:
        prompt = f"""
The user asked an astrology-related question:
{text}

Respond as NOVA.ai with culturally aware astrology guidance. Keep it reflective and entertaining,
not deterministic. If birth date, time, and place are missing, ask for them clearly.
Do not provide medical, legal, financial, or safety-critical decisions as astrology facts.
""".strip()
        return self.openai_service.chat(
            "You are NOVA.ai's astrology specialist. You are careful, respectful, and non-deterministic.",
            prompt,
            history=history,
        )
