"""Whisper-based transcription with segment timestamps."""
from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional

import whisper


@dataclass
class Segment:
    start: float
    end: float
    text: str

    @property
    def duration(self) -> float:
        return max(0.01, self.end - self.start)


def transcribe(audio: Path, model_name: str = "small", language: Optional[str] = None) -> tuple[str, list[Segment]]:
    """Transcribe an audio file, returning (detected_language, segments)."""
    model = whisper.load_model(model_name)
    result = model.transcribe(
        str(audio),
        language=language,
        verbose=False,
        fp16=False,
    )
    lang = result.get("language") or language or "en"
    segs = [
        Segment(start=float(s["start"]), end=float(s["end"]), text=s["text"].strip())
        for s in result.get("segments", [])
        if s.get("text", "").strip()
    ]
    return lang, segs


def save_segments(segments: list[Segment], path: Path) -> None:
    path.write_text(json.dumps([asdict(s) for s in segments], ensure_ascii=False, indent=2))


def load_segments(path: Path) -> list[Segment]:
    data = json.loads(path.read_text())
    return [Segment(**d) for d in data]
