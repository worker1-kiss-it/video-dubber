"""Three end-to-end dubbing methods.

method 1 — `replace_concat`:  Synthesize translated text as one blob, swap the
                              video's audio for it. Fast & robust; lip-sync
                              drifts because total length rarely matches.

method 2 — `replace_synced`:  Per-segment TTS placed at original timestamps,
                              each clip time-stretched to fit its slot. Keeps
                              rough sync; original speech is dropped entirely.

method 3 — `overlay_voiceover`: Same per-segment placement as method 2, but
                              the original audio is kept and ducked underneath
                              (documentary-style voiceover).
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from . import ffmpeg_utils as fu
from .transcribe import Segment


@dataclass
class DubInputs:
    video: Path
    segments: list[Segment]
    translations: list[str]  # parallel to segments
    target_lang: str
    workdir: Path
    tts_synth: Callable[[str, str, Path], None]  # (text, lang, out_path) -> None
    tts_ext: str = ".mp3"


def _synth_per_segment(inputs: DubInputs) -> list[tuple[float, Path, float]]:
    """Synthesize each segment; return [(start, audio_path, segment_duration)]."""
    out: list[tuple[float, Path, float]] = []
    seg_dir = inputs.workdir / "segments"
    seg_dir.mkdir(parents=True, exist_ok=True)
    for i, (seg, text) in enumerate(zip(inputs.segments, inputs.translations)):
        text = (text or "").strip()
        if not text:
            continue
        raw = seg_dir / f"seg_{i:03d}_raw{inputs.tts_ext}"
        inputs.tts_synth(text, inputs.target_lang, raw)
        # Fit into the original segment's time slot via time-stretch.
        fitted = seg_dir / f"seg_{i:03d}_fit{inputs.tts_ext}"
        fu.timestretch(raw, fitted, seg.duration)
        out.append((seg.start, fitted, seg.duration))
    return out


def replace_concat(inputs: DubInputs, out_video: Path) -> Path:
    """Method 1: concatenate full translated text → one TTS file → mux."""
    full_text = " ".join(t for t in inputs.translations if t).strip()
    if not full_text:
        raise RuntimeError("no translated text to synthesize")
    audio = inputs.workdir / f"dub_full{inputs.tts_ext}"
    inputs.tts_synth(full_text, inputs.target_lang, audio)
    fu.replace_audio(inputs.video, audio, out_video)
    return out_video


def replace_synced(inputs: DubInputs, out_video: Path) -> Path:
    """Method 2: per-segment synthesis, time-stretched, placed at timestamps."""
    placed = _synth_per_segment(inputs)
    total = fu.probe_duration(inputs.video)
    track = inputs.workdir / "dub_synced.wav"
    fu.place_segments([(s, p) for s, p, _ in placed], total, track)
    fu.replace_audio(inputs.video, track, out_video)
    return out_video


def overlay_voiceover(inputs: DubInputs, out_video: Path, original_gain_db: float = -14.0) -> Path:
    """Method 3: synced dub overlaid on a ducked original."""
    placed = _synth_per_segment(inputs)
    total = fu.probe_duration(inputs.video)
    track = inputs.workdir / "dub_overlay.wav"
    fu.place_segments([(s, p) for s, p, _ in placed], total, track)
    fu.mix_audio(inputs.video, track, out_video, original_gain_db=original_gain_db)
    return out_video


METHODS = {
    "replace-concat": replace_concat,
    "replace-synced": replace_synced,
    "overlay": overlay_voiceover,
}
