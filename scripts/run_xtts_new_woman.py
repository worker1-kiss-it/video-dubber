#!/usr/bin/env python3
"""Generate DE + HU XTTS-cloned dubs of the new_woman.mp4 clip."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dubber import pipeline  # noqa: E402


VIDEO = ROOT / "samples" / "new_woman.mp4"
REF = ROOT / "samples" / "new_woman_speaker_reference.wav"


def main() -> None:
    jobs = [
        ("de", ROOT / "output" / "new_woman_de_replace-synced_xtts.mp4"),
        ("hu", ROOT / "output" / "new_woman_hu_replace-synced_xtts.mp4"),
    ]
    for lang, out in jobs:
        print(f"\n=== {lang.upper()} via XTTS voice clone → {out.name} ===")
        pipeline.run(
            video=VIDEO,
            target_lang=lang,
            out_video=out,
            method="replace-synced",
            tts_engine="xtts",
            speaker_ref=REF,
        )
        print(f"[done] {out}")


if __name__ == "__main__":
    main()
