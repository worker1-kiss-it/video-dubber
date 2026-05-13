# video-dubber

A small Python pipeline that dubs a video into another language using only free,
no-API-key building blocks:

| stage             | tool                                            | cost                          |
|-------------------|-------------------------------------------------|-------------------------------|
| download          | `yt-dlp`                                        | free                          |
| transcribe        | OpenAI Whisper (local)                          | free                          |
| translate         | Google Translate via `deep-translator`          | free                          |
| TTS               | Microsoft Edge TTS *or* gTTS                    | free                          |
| TTS (voice clone) | Coqui **XTTS-v2** (local)                       | free, CPML non-commercial     |
| mux / mix         | `ffmpeg`                                        | free                          |

Three dubbing methods and three TTS engines, mix-and-match as you like.

## Methods

| `--method`         | what it does                                                                                  | when to use                                            |
|--------------------|-----------------------------------------------------------------------------------------------|--------------------------------------------------------|
| `replace-concat`   | Translate everything, synthesize one long TTS file, swap the audio track.                     | Fastest; rough sync only.                              |
| `replace-synced`   | Per-segment TTS placed at each segment's original timestamp; each clip time-stretched to fit. | Best lip-sync without altering original speakers.      |
| `overlay`          | Same per-segment placement, but original audio is kept and ducked underneath.                 | Documentary / news voice-over style.                   |

## TTS engines

| `--tts` | engine                  | quality                    | needs                                              | license              |
|---------|-------------------------|----------------------------|----------------------------------------------------|----------------------|
| `edge`  | Microsoft Edge TTS      | very natural, generic voice | nothing                                            | free, commercial OK  |
| `gtts`  | Google Translate TTS    | robotic but reliable        | nothing                                            | free, commercial OK  |
| `xtts`  | **Coqui XTTS-v2 voice clone** | natural + matches the original speaker | `--speaker-ref REF.wav` (6–30s of clean speech)    | **CPML non-commercial** |

`xtts` is the "keep the original voice, change the language" mode. It loads a
~1.9 GB model on first use, runs entirely on your machine (GPU optional), and
clones the speaker timbre from a short reference clip. The model itself is
distributed under Coqui's Public Model License — fine for personal/research,
not commercial — by setting `COQUI_TOS_AGREED=1` or accepting the prompt you
agree to those terms.

## Quick start

```bash
python3 -m venv venv
. venv/bin/activate
pip install -r requirements.txt

# Download a sample (already shipped at samples/ricky_gervais_parkinson_2002.mp4)
# yt-dlp https://archive.org/details/twitter-1276055024326586374

# Dub to German with synced per-segment replacement
python dub.py samples/ricky_gervais_parkinson_2002.mp4 \
    --to de --method replace-synced --tts edge \
    --out output/clip_de.mp4

# Dub to Hungarian as voiceover (original audio ducked)
python dub.py samples/ricky_gervais_parkinson_2002.mp4 \
    --to hu --method overlay --tts edge \
    --out output/clip_hu.mp4

# Voice-clone the original speaker into German (keeps Ricky's voice)
COQUI_TOS_AGREED=1 python dub.py samples/ricky_gervais_parkinson_2002.mp4 \
    --to de --method replace-synced --tts xtts \
    --speaker-ref samples/ricky_speaker_reference.wav \
    --out output/clip_de_cloned.mp4
```

## CLI

```
python dub.py VIDEO --to LANG --out OUT [options]

  --method   replace-concat | replace-synced | overlay   (default: replace-synced)
  --tts      edge | gtts | xtts                          (default: edge)
  --speaker-ref REF.wav    speaker reference for --tts xtts (6-30s clean speech)
  --whisper  tiny | base | small | medium | large        (default: small)
  --source-lang LANG   force source language (default: auto-detect)
  --no-cache           re-transcribe and re-translate from scratch
```

The first run for a given `(video, target_lang)` pair caches the transcript and
translation under `work/<stem>__<lang>/`, so swapping `--method` or `--tts` is
nearly instant on the second invocation.

## Sample outputs

Six variants generated from the same 2:40 BBC archive clip of Ricky Gervais on
*Parkinson* (2002):

```
output/ricky_de_replace-concat_edge.mp4    # method 1, German,    Edge TTS
output/ricky_de_replace-synced_edge.mp4    # method 2, German,    Edge TTS
output/ricky_de_replace-synced_gtts.mp4    # method 2, German,    gTTS
output/ricky_de_replace-synced_xtts.mp4    # method 2, German,    XTTS-v2 voice clone
output/ricky_de_overlay_edge.mp4           # method 3, German,    Edge TTS
output/ricky_hu_replace-synced_edge.mp4    # method 2, Hungarian, Edge TTS
output/ricky_hu_replace-synced_xtts.mp4    # method 2, Hungarian, XTTS-v2 voice clone
output/ricky_hu_overlay_edge.mp4           # method 3, Hungarian, Edge TTS
```

The XTTS variants are the interesting comparison: same Ricky Gervais voice,
just speaking German / Hungarian. The reference clip used for cloning is
`samples/ricky_speaker_reference.wav` (12s carved out of the source at
00:38-00:50).

The source clip lives at `samples/ricky_gervais_parkinson_2002.mp4` and is
mirrored from [archive.org](https://archive.org/details/twitter-1276055024326586374)
(BBC Archive upload — © BBC, used here only as test material).

## How it works

```
            ┌──────────────┐    ┌──────────────┐    ┌─────────────────┐
 video ───▶│ ffmpeg extract│──▶│ Whisper STT  │──▶│ Google Translate│
            └──────────────┘    └──────────────┘    └─────────────────┘
                                                              │
                              ┌───────────────────────────────┘
                              ▼
                     ┌──────────────┐    ┌─────────────────────────────┐
                     │ Edge / gTTS  │──▶│ ffmpeg place + atempo + mux │──▶ dubbed.mp4
                     └──────────────┘    └─────────────────────────────┘
```

Per-segment time-stretching uses `atempo` (pitch-preserving) and is clamped to
0.5×–1.8× so quality doesn't fall off a cliff when translations are much longer
or shorter than the source.

## Project layout

```
dubber/
  ffmpeg_utils.py  # extract / replace / mix / time-stretch / place
  transcribe.py    # Whisper wrapper + segment dataclass + JSON cache
  translate.py     # deep-translator (Google) — batched, fault-tolerant
  tts.py           # edge-tts + gTTS engine dispatch + voice map
  methods.py       # the three dubbing strategies
  pipeline.py      # orchestration with on-disk caching
dub.py             # CLI entry point
scripts/           # one-off runner scripts (e.g. XTTS batch demo)
samples/           # input video(s) and speaker reference WAV
output/            # generated dubs
work/              # per-(video, lang) cache: audio, transcript, translation
```

## Adding a language

`dubber/tts.py` already maps a handful of European languages to Edge voices.
Add an entry to `EDGE_VOICES` (or pass `--tts gtts`, which works for any
language Google Translate accepts) and you're done — the rest of the pipeline
is language-agnostic. XTTS-v2 supports en/es/fr/de/it/pt/pl/tr/ru/nl/cs/ar/
zh-cn/hu/ko/ja/hi out of the box.

## License

Code: MIT. Sample clip: © BBC, included here only as test material.
XTTS-v2 model weights (used by `--tts xtts`) are distributed under Coqui's
Public Model License (CPML) — research / personal use only.
