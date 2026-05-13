"""Text-to-speech backends.

Three free engines:
  - edge_tts: high-quality neural voices from Microsoft Edge's Read-Aloud.
  - gtts:     Google Translate TTS, very robust but more robotic.
  - xtts:     Coqui XTTS-v2 cross-lingual voice cloning (requires a speaker
              reference WAV; ~1.9GB model; CPML non-commercial license).
"""
from __future__ import annotations

import asyncio
import os
from pathlib import Path

import edge_tts
from gtts import gTTS


# Recommended voices per language for edge-tts.
EDGE_VOICES = {
    "de": "de-DE-KatjaNeural",
    "hu": "hu-HU-NoemiNeural",
    "en": "en-GB-RyanNeural",
    "es": "es-ES-ElviraNeural",
    "fr": "fr-FR-DeniseNeural",
    "it": "it-IT-ElsaNeural",
    "pl": "pl-PL-AgnieszkaNeural",
    "nl": "nl-NL-ColetteNeural",
    "pt": "pt-PT-RaquelNeural",
    "ro": "ro-RO-AlinaNeural",
}


def synth_edge(text: str, lang: str, out: Path, voice: str | None = None, rate: str = "+0%") -> None:
    """Synthesize speech with Microsoft Edge TTS (free, no API key)."""
    voice = voice or EDGE_VOICES.get(lang, "en-GB-RyanNeural")
    asyncio.run(_edge_run(text, voice, rate, out))


async def _edge_run(text: str, voice: str, rate: str, out: Path) -> None:
    communicate = edge_tts.Communicate(text, voice=voice, rate=rate)
    await communicate.save(str(out))


def synth_gtts(text: str, lang: str, out: Path, slow: bool = False) -> None:
    """Synthesize speech with gTTS (free, no API key, output is MP3)."""
    tts = gTTS(text=text, lang=lang, slow=slow)
    tts.save(str(out))


# ---------------------------------------------------------------------------
# XTTS-v2 cross-lingual voice cloning. Heavy: loads ~1.9GB model on first use.
# Kept as a module-level singleton so the model is loaded once per process.
# Output is always WAV (24kHz).
# ---------------------------------------------------------------------------

_XTTS_MODEL = None


def _get_xtts():
    global _XTTS_MODEL
    if _XTTS_MODEL is None:
        os.environ.setdefault("COQUI_TOS_AGREED", "1")
        from TTS.api import TTS as _TTS  # imported lazily — heavy dependency
        import torch

        gpu = torch.cuda.is_available()
        _XTTS_MODEL = _TTS("tts_models/multilingual/multi-dataset/xtts_v2", gpu=gpu)
    return _XTTS_MODEL


def synth_xtts(text: str, lang: str, out: Path, speaker_wav: Path) -> None:
    """Clone the speaker in `speaker_wav` and synthesize `text` in `lang`.

    Supported langs: en, es, fr, de, it, pt, pl, tr, ru, nl, cs, ar, zh-cn,
    hu, ko, ja, hi.
    """
    if not speaker_wav.exists():
        raise FileNotFoundError(f"XTTS needs a speaker reference WAV: {speaker_wav}")
    api = _get_xtts()
    api.tts_to_file(
        text=text,
        speaker_wav=str(speaker_wav),
        language=lang,
        file_path=str(out),
    )


def synth(text: str, lang: str, out: Path, engine: str = "edge",
          speaker_wav: Path | None = None) -> None:
    """Dispatch to the chosen engine."""
    if engine == "edge":
        synth_edge(text, lang, out)
    elif engine == "gtts":
        synth_gtts(text, lang, out)
    elif engine == "xtts":
        if speaker_wav is None:
            raise ValueError("--tts xtts requires --speaker-ref pointing at a WAV")
        synth_xtts(text, lang, out, speaker_wav=speaker_wav)
    else:
        raise ValueError(f"unknown TTS engine: {engine}")
