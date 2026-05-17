from __future__ import annotations

from pathlib import Path
from textwrap import wrap
from uuid import uuid4

from .base import AgentResult
from app.services.openai_service import OpenAIService


class VideoAgent:
    name = "VideoAgent"

    def __init__(self, openai_service: OpenAIService, generated_folder: Path):
        self.openai_service = openai_service
        self.generated_folder = generated_folder

    def analyze(self, path: Path, command: str = "") -> AgentResult:
        metadata = {"filename": path.name}
        warnings = []
        frame_summaries = []

        try:
            from moviepy import VideoFileClip

            clip = VideoFileClip(str(path))
            metadata.update({"duration_seconds": round(float(clip.duration or 0), 2), "fps": clip.fps})
            for second in self._sample_seconds(float(clip.duration or 0)):
                frame_path = self.generated_folder / f"frame_{uuid4().hex}.jpg"
                clip.save_frame(str(frame_path), t=second)
                summary = self.openai_service.vision_text(
                    f"Describe this video frame for a deep video summary. User command: {command}",
                    frame_path,
                )
                if summary:
                    frame_summaries.append(f"Frame at {second:.1f}s: {summary}")
            clip.close()
        except Exception as exc:
            warnings.append(f"Video frame extraction unavailable: {exc}")

        if frame_summaries:
            text = "\n".join(frame_summaries)
        else:
            text = (
                f"Video file {path.name} was received. Deep frame/audio analysis requires moviepy/FFmpeg "
                "and an OpenAI API key."
            )

        summary_video_url = self.create_summary_video(text)
        return AgentResult(text=text, data={"metadata": metadata, "summary_video_url": summary_video_url}, warnings=warnings)

    def create_summary_video(self, summary: str) -> str | None:
        try:
            from PIL import Image, ImageDraw, ImageFont
            from moviepy import ImageClip

            width, height = 1280, 720
            image = Image.new("RGB", (width, height), "#f7f3ea")
            draw = ImageDraw.Draw(image)
            font_title = ImageFont.load_default()
            font_body = ImageFont.load_default()
            draw.text((64, 54), "NOVA.ai Video Summary", fill="#20201d", font=font_title)

            body = " ".join(summary.split())
            lines = []
            for paragraph in wrap(body[:1200], width=92):
                lines.append(paragraph)
            y = 120
            for line in lines[:20]:
                draw.text((64, y), line, fill="#20201d", font=font_body)
                y += 28

            image_path = self.generated_folder / f"summary_card_{uuid4().hex}.png"
            video_path = self.generated_folder / f"summary_video_{uuid4().hex}.mp4"
            image.save(image_path)

            clip = ImageClip(str(image_path))
            if hasattr(clip, "with_duration"):
                clip = clip.with_duration(8).with_fps(24)
            else:
                clip = clip.set_duration(8).set_fps(24)
            clip.write_videofile(str(video_path), codec="libx264", audio=False, logger=None)
            clip.close()
            return f"/static/generated/{video_path.name}"
        except Exception:
            return None

    def _sample_seconds(self, duration: float) -> list[float]:
        if duration <= 0:
            return [0]
        return sorted({max(0, duration * ratio) for ratio in (0.15, 0.5, 0.85)})
