"""Thin wrappers around ffmpeg/ffprobe."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path


def run(cmd: list[str]) -> None:
    """Run a subprocess, raising on non-zero exit."""
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def probe_duration(path: Path) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "json", str(path),
    ])
    return float(json.loads(out)["format"]["duration"])


def extract_audio(video: Path, out_wav: Path, sample_rate: int = 16000) -> None:
    """Extract mono PCM wav suitable for Whisper."""
    run([
        "ffmpeg", "-y", "-i", str(video),
        "-vn", "-ac", "1", "-ar", str(sample_rate), "-acodec", "pcm_s16le",
        str(out_wav),
    ])


def replace_audio(video: Path, audio: Path, out: Path) -> None:
    """Mux a new audio track into the video, dropping the original."""
    run([
        "ffmpeg", "-y", "-i", str(video), "-i", str(audio),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-shortest", str(out),
    ])


def mix_audio(video: Path, dub: Path, out: Path, original_gain_db: float = -12.0) -> None:
    """Mix original audio (ducked) with a dub track and mux back into video."""
    filt = (
        f"[0:a]volume={original_gain_db}dB[a0];"
        f"[a0][1:a]amix=inputs=2:duration=longest:dropout_transition=0[aout]"
    )
    run([
        "ffmpeg", "-y", "-i", str(video), "-i", str(dub),
        "-filter_complex", filt,
        "-map", "0:v:0", "-map", "[aout]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-shortest", str(out),
    ])


def atempo_chain(speed: float) -> str:
    """Build an ffmpeg atempo filter chain (atempo per-step is limited to 0.5..2.0)."""
    if speed <= 0:
        raise ValueError("speed must be > 0")
    parts = []
    s = speed
    while s > 2.0:
        parts.append("atempo=2.0")
        s /= 2.0
    while s < 0.5:
        parts.append("atempo=0.5")
        s /= 0.5
    parts.append(f"atempo={s:.6f}")
    return ",".join(parts)


def timestretch(audio_in: Path, audio_out: Path, target_seconds: float) -> None:
    """Time-stretch an audio file to a target duration (pitch-preserving)."""
    src = probe_duration(audio_in)
    if target_seconds <= 0 or src <= 0:
        # Just copy
        run(["ffmpeg", "-y", "-i", str(audio_in), "-c", "copy", str(audio_out)])
        return
    speed = src / target_seconds
    # Cap extreme stretches so quality doesn't fall off a cliff.
    speed = max(0.5, min(speed, 1.8))
    chain = atempo_chain(speed)
    run([
        "ffmpeg", "-y", "-i", str(audio_in),
        "-filter:a", chain, str(audio_out),
    ])


def place_segments(segments: list[tuple[float, Path]], total_duration: float, out_wav: Path) -> None:
    """Render a single track with each segment placed at its start time.

    segments: list of (start_seconds, audio_path).
    Silence fills the gaps; final track length = total_duration.
    """
    if not segments:
        run([
            "ffmpeg", "-y", "-f", "lavfi", "-t", f"{total_duration}",
            "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
            str(out_wav),
        ])
        return

    inputs: list[str] = []
    filter_parts: list[str] = []
    for i, (start, p) in enumerate(segments):
        inputs += ["-i", str(p)]
        delay_ms = int(round(start * 1000))
        filter_parts.append(
            f"[{i}:a]aresample=44100,aformat=channel_layouts=stereo,"
            f"adelay={delay_ms}|{delay_ms}[s{i}]"
        )
    mix_inputs = "".join(f"[s{i}]" for i in range(len(segments)))
    filter_parts.append(
        f"{mix_inputs}amix=inputs={len(segments)}:duration=longest:dropout_transition=0,"
        f"apad,atrim=duration={total_duration}[aout]"
    )
    filt = ";".join(filter_parts)
    run([
        "ffmpeg", "-y", *inputs,
        "-filter_complex", filt,
        "-map", "[aout]",
        "-ar", "44100", "-ac", "2",
        str(out_wav),
    ])
