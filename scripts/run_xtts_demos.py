#!/usr/bin/env python3
"""Generate both DE and HU XTTS-cloned dubs in a single process.

The XTTS-v2 model is ~1.9GB to load — sharing one Python process saves a
multi-minute reload between languages.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dubber import pipeline  # noqa: E402
VIDEO = ROOT / "samples" / "ricky_gervais_parkinson_2002.mp4"
REF = ROOT / "samples" / "ricky_speaker_reference.wav"


def main() -> None:
    jobs = [
        ("de", "replace-synced", ROOT / "output" / "ricky_de_replace-synced_xtts.mp4"),
        ("hu", "replace-synced", ROOT / "output" / "ricky_hu_replace-synced_xtts.mp4"),
    ]
    for lang, method, out in jobs:
        print(f"\n=== {lang.upper()} via XTTS voice clone → {out.name} ===")
        pipeline.run(
            video=VIDEO,
            target_lang=lang,
            out_video=out,
            method=method,
            tts_engine="xtts",
            speaker_ref=REF,
        )
        print(f"[done] {out}")


if __name__ == "__main__":
    main()
