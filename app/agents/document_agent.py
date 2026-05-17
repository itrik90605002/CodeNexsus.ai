from __future__ import annotations

import json
from pathlib import Path

from .base import AgentResult


class DocumentAgent:
    name = "DocumentAgent"

    def extract(self, path: Path) -> AgentResult:
        extension = path.suffix.lower()
        try:
            if extension in {".txt", ".md", ".csv", ".json", ".xml", ".html", ".rtf"}:
                return AgentResult(text=self._read_text(path))
            if extension == ".pdf":
                return AgentResult(text=self._read_pdf(path))
            if extension == ".docx":
                return AgentResult(text=self._read_docx(path))
        except Exception as exc:
            return AgentResult(text="", warnings=[f"Could not extract {path.name}: {exc}"])

        metadata = {"filename": path.name, "extension": extension, "size_bytes": path.stat().st_size}
        return AgentResult(
            text=f"Received unsupported file type {extension or '[none]'}. Stored safely without executing it.",
            data=metadata,
        )

    def _read_text(self, path: Path) -> str:
        if path.suffix.lower() == ".json":
            data = json.loads(path.read_text(encoding="utf-8", errors="ignore"))
            return json.dumps(data, ensure_ascii=False, indent=2)[:16000]
        return path.read_text(encoding="utf-8", errors="ignore")[:16000]

    def _read_pdf(self, path: Path) -> str:
        from pypdf import PdfReader

        reader = PdfReader(str(path))
        pages = []
        for index, page in enumerate(reader.pages[:20], start=1):
            pages.append(f"[Page {index}]\n{page.extract_text() or ''}")
        return "\n\n".join(pages)[:24000]

    def _read_docx(self, path: Path) -> str:
        from docx import Document

        document = Document(str(path))
        paragraphs = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
        return "\n".join(paragraphs)[:20000]
