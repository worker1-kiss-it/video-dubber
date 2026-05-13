#!/usr/bin/env python3
"""CLI entry-point for video-dubber.

Example:
    python dub.py samples/clip.mp4 --to de --method replace-synced --tts edge \
        --out output/clip_de.mp4
"""
from __future__ import annotations

import argparse
from pathlib import Path

from dubber import pipeline
from dubber.methods import METHODS


def main() -> None:
    p = argparse.ArgumentParser(description="Dub a video into another language.")
    p.add_argument("video", type=Path, help="Input video file")
    p.add_argument("--to", required=True, dest="target_lang", help="Target language code (e.g. de, hu)")
    p.add_argument("--out", required=True, type=Path, help="Output video path")
    p.add_argument("--method", choices=sorted(METHODS), default="replace-synced",
                   help="Dubbing strategy")
    p.add_argument("--tts", choices=["edge", "gtts", "xtts"], default="edge",
                   help="TTS engine (xtts = Coqui XTTS-v2 voice cloning)")
    p.add_argument("--speaker-ref", type=Path, default=None,
                   help="Speaker reference WAV for --tts xtts (6-30s clean speech)")
    p.add_argument("--whisper", default="small",
                   help="Whisper model: tiny|base|small|medium|large")
    p.add_argument("--source-lang", default=None,
                   help="Force source language (default: auto-detect)")
    p.add_argument("--no-cache", action="store_true",
                   help="Re-transcribe and re-translate even if cached")
    args = p.parse_args()

    pipeline.run(
        video=args.video,
        target_lang=args.target_lang,
        out_video=args.out,
        method=args.method,
        tts_engine=args.tts,
        whisper_model=args.whisper,
        source_lang=args.source_lang,
        cache=not args.no_cache,
        speaker_ref=args.speaker_ref,
    )
    print(f"[dub] wrote {args.out}")


if __name__ == "__main__":
    main()
