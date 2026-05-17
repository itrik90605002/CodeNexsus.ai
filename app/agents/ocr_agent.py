from __future__ import annotations

from pathlib import Path

from .base import AgentResult
from app.services.openai_service import OpenAIService


class OCRAgent:
    name = "OCRAgent"

    def __init__(self, openai_service: OpenAIService):
        self.openai_service = openai_service

    def extract(self, path: Path) -> AgentResult:
        warnings = []
        try:
            from PIL import Image
            import pytesseract

            text = pytesseract.image_to_string(Image.open(path))
            if text.strip():
                return AgentResult(text=text.strip())
            warnings.append("Tesseract returned no text.")
        except Exception as exc:
            warnings.append(f"Local OCR unavailable: {exc}")

        vision_text = self.openai_service.vision_text(
            "Extract all readable typed or handwritten text from this image. Preserve language and line breaks.",
            path,
        )
        if vision_text.strip():
            return AgentResult(text=vision_text.strip(), warnings=warnings)

        return AgentResult(text="", warnings=warnings + ["No OCR text could be extracted."])
