"""Text-to-speech backends.

Two free engines:
  - edge_tts: high-quality neural voices from Microsoft Edge's Read-Aloud.
  - gtts:     Google Translate TTS, very robust but more robotic.
"""
from __future__ import annotations

import asyncio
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


def synth(text: str, lang: str, out: Path, engine: str = "edge") -> None:
    """Dispatch to the chosen engine. Output suffix should match (.mp3)."""
    if engine == "edge":
        synth_edge(text, lang, out)
    elif engine == "gtts":
        synth_gtts(text, lang, out)
    else:
        raise ValueError(f"unknown TTS engine: {engine}")
