"""Nutqni tanish: faster-whisper (audio ffmpeg orqali beriladi — PyAV muammosisiz).

So'z: {start, end, text, seg_end} — seg_end=True bo'lsa so'z gap/bo'lak oxiri.
"""
from __future__ import annotations

import logging

from .media import load_audio

log = logging.getLogger(__name__)
_models: dict = {}

MODELS = {"uz": "medium"}          # o'zbekcha uchun kattaroq model aniqroq
DEFAULT_MODEL = "small"
LANG_NAMES = {"uz": "o‘zbek", "ru": "rus", "en": "ingliz", "tr": "turk", "kk": "qozoq", "ky": "qirg‘iz",
              "tg": "tojik", "ar": "arab", "ko": "koreys", "es": "ispan", "de": "nemis", "fr": "fransuz"}


def _model(name: str):
    from faster_whisper import WhisperModel

    if name not in _models:
        _models[name] = WhisperModel(name, device="cpu", compute_type="int8")
    return _models[name]


def transcribe(path: str, lang: str | None, start: float = 0.0, end: float | None = None,
               music: bool = False, model: str | None = None) -> tuple[list[dict], str]:
    """(so'zlar, aniqlangan_til). start/end berilsa faqat shu qism tanilib, vaqtlar asl videoga nisbatan qaytadi.
    music=True — qo'shiq (VAD o'chiriladi, aks holda kuylangan qismlar tashlab yuboriladi)."""
    name = model or MODELS.get(lang or "", DEFAULT_MODEL)
    audio = load_audio(path, start=start, end=end)
    if audio.size < 8000:
        return [], lang or ""
    segments, info = _model(name).transcribe(
        audio, language=lang or None, word_timestamps=True, vad_filter=not music,
        condition_on_previous_text=not music)
    words = []
    for seg in segments:
        ws = [w for w in (seg.words or []) if w.word.strip()]
        for k, w in enumerate(ws):
            words.append({"start": round(float(w.start) + start, 3), "end": round(float(w.end) + start, 3),
                          "text": w.word.strip(), "seg_end": k == len(ws) - 1})
    log.info("Whisper: model=%s til=%s (%.0f%%) so'zlar=%d [%s..%s]", name, info.language,
             100 * (info.language_probability or 0), len(words), start, end)
    return words, info.language


def sentences(words: list[dict]) -> list[dict]:
    """So'zlarni gaplarga yig'adi: [{start, end, text, words}]."""
    out, cur = [], []
    for w in words:
        cur.append(w)
        if w.get("seg_end") or w["text"].rstrip().endswith((".", "?", "!", "…")):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return [{"start": c[0]["start"], "end": c[-1]["end"], "text": " ".join(x["text"] for x in c).strip(), "words": c}
            for c in out]


def srt(words: list[dict], max_chars: int = 42) -> str:
    """Oddiy .srt subtitr (gap bo'yicha, uzun gaplar bo'linadi)."""
    def ts(t: float) -> str:
        ms = int(round(max(0.0, t) * 1000))
        h, ms = divmod(ms, 3600000)
        m, ms = divmod(ms, 60000)
        s, ms = divmod(ms, 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

    cues, cur = [], []
    for w in words:
        cur.append(w)
        text_len = sum(len(x["text"]) + 1 for x in cur)
        if w.get("seg_end") or text_len >= max_chars * 2 or w["text"].endswith((".", "?", "!", "…")):
            cues.append(cur)
            cur = []
    if cur:
        cues.append(cur)
    lines = []
    for i, c in enumerate(cues, 1):
        text = " ".join(x["text"] for x in c)
        if len(text) > max_chars:  # ikki qatorga bo'lish
            mid = len(c) // 2
            text = " ".join(x["text"] for x in c[:mid]) + "\n" + " ".join(x["text"] for x in c[mid:])
        lines.append(f"{i}\n{ts(c[0]['start'])} --> {ts(c[-1]['end'])}\n{text}\n")
    return "\n".join(lines)
