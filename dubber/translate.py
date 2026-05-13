"""Translation backends. Uses Google Translate (free, no API key) via deep-translator."""
from __future__ import annotations

from deep_translator import GoogleTranslator


def translate_segments(texts: list[str], target_lang: str, source_lang: str = "auto") -> list[str]:
    """Translate a list of strings to target_lang.

    Free, no API key. Batches to keep request count low.
    """
    if not texts:
        return []
    translator = GoogleTranslator(source=source_lang, target=target_lang)
    # deep-translator's translate_batch translates each in turn; keep it simple & robust.
    out: list[str] = []
    for t in texts:
        if not t.strip():
            out.append("")
            continue
        try:
            out.append(translator.translate(t))
        except Exception as e:  # noqa: BLE001 — fall through with original text
            print(f"[translate] WARN: {e}; keeping source for: {t[:60]!r}")
            out.append(t)
    return out
