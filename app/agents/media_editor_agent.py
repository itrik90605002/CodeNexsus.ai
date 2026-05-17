from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from .base import AgentResult
from app.services.openai_service import OpenAIService


class MediaEditorAgent:
    name = "MediaEditorAgent"

    def __init__(self, generated_folder: Path, openai_service: OpenAIService):
        self.generated_folder = generated_folder
        self.openai_service = openai_service

    def edit_image(self, path: Path, command: str) -> AgentResult:
        openai_url = None
        if any(word in command.lower() for word in ["generate", "remove", "replace", "background", "realistic"]):
            openai_url = self.openai_service.edit_image_with_openai(path, command)
        if openai_url:
            return AgentResult(text="Image edited with OpenAI image editing.", data={"media_url": openai_url})

        try:
            from PIL import Image, ImageEnhance, ImageFilter

            image = Image.open(path).convert("RGB")
            lower = command.lower()
            if "black and white" in lower or "grayscale" in lower:
                image = image.convert("L").convert("RGB")
            if "sharpen" in lower:
                image = image.filter(ImageFilter.SHARPEN)
            if "blur" in lower:
                image = image.filter(ImageFilter.GaussianBlur(radius=2))
            if "bright" in lower:
                image = ImageEnhance.Brightness(image).enhance(1.25)
            if "contrast" in lower:
                image = ImageEnhance.Contrast(image).enhance(1.25)
            if "rotate left" in lower:
                image = image.rotate(90, expand=True)
            if "rotate right" in lower:
                image = image.rotate(-90, expand=True)

            output = self.generated_folder / f"edited_image_{uuid4().hex}.png"
            image.save(output)
            return AgentResult(text="Image edit completed locally.", data={"media_url": f"/static/generated/{output.name}"})
        except Exception as exc:
            return AgentResult(text="", warnings=[f"Image editing failed: {exc}"])

    def edit_video(self, path: Path, command: str) -> AgentResult:
        try:
            from moviepy import VideoFileClip

            lower = command.lower()
            clip = VideoFileClip(str(path))
            if "mute" in lower and clip.audio:
                clip = clip.without_audio()
            if "short" in lower or "trim" in lower:
                end = min(float(clip.duration or 0), 12)
                if hasattr(clip, "subclipped"):
                    clip = clip.subclipped(0, end)
                else:
                    clip = clip.subclip(0, end)
            output = self.generated_folder / f"edited_video_{uuid4().hex}.mp4"
            clip.write_videofile(str(output), codec="libx264", audio_codec="aac", logger=None)
            clip.close()
            return AgentResult(text="Video edit completed locally.", data={"media_url": f"/static/generated/{output.name}"})
        except Exception as exc:
            return AgentResult(text="", warnings=[f"Video editing failed: {exc}"])
