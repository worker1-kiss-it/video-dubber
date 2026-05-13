"""High-level orchestration: video → dubbed video."""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Optional

from . import ffmpeg_utils as fu
from . import methods, transcribe, translate, tts


def run(
    video: Path,
    target_lang: str,
    out_video: Path,
    method: str = "replace-synced",
    tts_engine: str = "edge",
    whisper_model: str = "small",
    source_lang: Optional[str] = None,
    workdir: Optional[Path] = None,
    cache: bool = True,
    speaker_ref: Optional[Path] = None,
) -> Path:
    """End-to-end dubbing.

    cache=True reuses transcript/translation JSON between runs (per source video
    + target language) so iterating on methods/engines is fast.
    """
    workdir = workdir or (video.parent.parent / "work" / f"{video.stem}__{target_lang}")
    workdir.mkdir(parents=True, exist_ok=True)

    audio_wav = workdir / "audio_16k.wav"
    transcript_json = workdir / "transcript.json"
    translation_json = workdir / f"translation_{target_lang}.json"

    if not cache or not audio_wav.exists():
        print(f"[pipeline] extracting audio → {audio_wav}")
        fu.extract_audio(video, audio_wav)

    if cache and transcript_json.exists():
        print(f"[pipeline] loading cached transcript {transcript_json}")
        segs = transcribe.load_segments(transcript_json)
        detected_lang = json.loads((workdir / "transcript_meta.json").read_text())["language"]
    else:
        print(f"[pipeline] transcribing with whisper-{whisper_model} ...")
        detected_lang, segs = transcribe.transcribe(audio_wav, model_name=whisper_model, language=source_lang)
        transcribe.save_segments(segs, transcript_json)
        (workdir / "transcript_meta.json").write_text(json.dumps({"language": detected_lang}))

    print(f"[pipeline] source language: {detected_lang}; segments: {len(segs)}")

    if cache and translation_json.exists():
        print(f"[pipeline] loading cached translation {translation_json}")
        translations = json.loads(translation_json.read_text())
    else:
        print(f"[pipeline] translating {len(segs)} segments → {target_lang} ...")
        translations = translate.translate_segments([s.text for s in segs], target_lang=target_lang, source_lang=detected_lang or "auto")
        translation_json.write_text(json.dumps(translations, ensure_ascii=False, indent=2))

    print(f"[pipeline] method={method}, tts={tts_engine}")
    fn = methods.METHODS[method]

    def _synth(text: str, lang: str, out: Path) -> None:
        tts.synth(text, lang, out, engine=tts_engine, speaker_wav=speaker_ref)

    # XTTS outputs WAV; gTTS/Edge produce MP3.
    tts_ext = ".wav" if tts_engine == "xtts" else ".mp3"

    dub_inputs = methods.DubInputs(
        video=video,
        segments=segs,
        translations=translations,
        target_lang=target_lang,
        workdir=workdir,
        tts_synth=_synth,
        tts_ext=tts_ext,
    )
    out_video.parent.mkdir(parents=True, exist_ok=True)
    return fn(dub_inputs, out_video)
