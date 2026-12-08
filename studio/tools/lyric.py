"""🎵 Lirik klip — «Kaset» dizayni.

inputs.src — qo'shiq (audio, video yoki havola)
params: title ("Ijrochi — Nomi", ixtiyoriy), lyrics (matn, ixtiyoriy — bo'lmasa avtomatik taniladi),
        range ("0:45-1:30", ixtiyoriy), season (auto|winter|spring|summer|autumn), aspect (16:9|9:16), lang.

Matn berilsa — Whisper so'zlari bilan harflar darajasida moslashtiriladi (Whisper xato eshitgan so'zlar ham
to'g'ri vaqt oladi); berilmasa — Whisper qatorlari ishlatiladi.
"""
from __future__ import annotations

import datetime as dt
import html
import logging
import re
import unicodedata
from difflib import SequenceMatcher

from .. import kaset, media
from ..job import UserError

log = logging.getLogger(__name__)

MAX_DURATION = 10 * 60
LINE_CHARS = 34


# ---------- matnni tozalash va moslashtirish ----------
_APOS = "'’‘ʻʼ`´"
_SECTION = re.compile(r"\(?\s*(куплет|припев|бридж|chorus|verse|bridge|intro|outro|hook|pre-chorus|naqorat|"
                      r"bayt|kuplet|pripev)\b[^)]*\)?\s*:?", re.I)


def norm_chars(text: str) -> str:
    """Faqat harf va raqamlar, kichik harf (apostroflar olib tashlanadi: o‘/o'/oʻ bir xil)."""
    t = unicodedata.normalize("NFKC", text).lower()
    t = "".join(ch for ch in t if ch not in _APOS)
    return "".join(ch for ch in t if ch.isalnum())


def parse_lyrics(text: str) -> list[list[str]]:
    """Matn → qatorlar (so'zlar). [Chorus], [Куплет 1] kabi belgilar va bo'sh qatorlar tashlanadi."""
    lines = []
    for raw in str(text).replace("\r", "").split("\n"):
        raw = raw.strip()
        if not raw or re.fullmatch(r"\[.*\]", raw) or _SECTION.fullmatch(raw):
            continue
        words = raw.split()
        # juda uzun qator ikkiga bo'linadi
        while sum(len(w) + 1 for w in words) > LINE_CHARS * 1.8 and len(words) > 3:
            cut = len(words) // 2
            lines.append(words[:cut])
            words = words[cut:]
        lines.append(words)
    return lines


def align(lyric_lines: list[list[str]], words: list[dict]) -> list[list[dict]]:
    """Foydalanuvchi matnini Whisper so'zlari vaqtiga moslaydi (harflar bo'yicha SequenceMatcher)."""
    lw = [(li, w) for li, ln in enumerate(lyric_lines) for w in ln]
    if not lw:
        return []
    # Whisper harflari va har birining vaqti
    w_chars, w_times = [], []
    for w in words:
        n = norm_chars(w["text"])
        for j, ch in enumerate(n):
            w_chars.append(ch)
            w_times.append(w["start"] + (w["end"] - w["start"]) * (j + 0.5) / max(1, len(n)))
    l_chars, l_owner = [], []
    for k, (_, w) in enumerate(lw):
        for ch in norm_chars(w):
            l_chars.append(ch)
            l_owner.append(k)
    times: list[list[float]] = [[] for _ in lw]
    if w_chars and l_chars:
        sm = SequenceMatcher(None, "".join(l_chars), "".join(w_chars), autojunk=False)
        for a, b, size in sm.get_matching_blocks():
            if size < 2:                                   # bitta harf — tasodifiy moslik
                continue
            for x in range(size):
                times[l_owner[a + x]].append(w_times[b + x])
    starts = [min(t) if t else None for t in times]
    ends = [max(t) if t else None for t in times]
    known = [i for i, s in enumerate(starts) if s is not None]
    if not known:
        return []
    # topilmagan so'zlar — qo'shnilari orasida teng taqsimlanadi
    for i in range(len(lw)):
        if starts[i] is not None:
            continue
        prev = max((k for k in known if k < i), default=None)
        nxt = min((k for k in known if k > i), default=None)
        if prev is not None and nxt is not None:
            span = nxt - prev
            t0, t1 = ends[prev], starts[nxt]
            starts[i] = t0 + (t1 - t0) * (i - prev) / span
            ends[i] = t0 + (t1 - t0) * (i - prev + 0.8) / span
        elif prev is not None:
            starts[i] = ends[prev] + 0.35 * (i - prev)
            ends[i] = starts[i] + 0.3
        else:
            starts[i] = starts[nxt] - 0.35 * (nxt - i)
            ends[i] = starts[i] + 0.3
    # tartib buzilmasin
    for i in range(1, len(lw)):
        if starts[i] < starts[i - 1]:
            starts[i] = starts[i - 1] + 0.05
        ends[i] = max(ends[i], starts[i] + 0.12)
    # qatorlarga yig'ish; deyarli hech narsasi topilmagan qatorlar (boshqa qism) tashlanadi
    t_first, t_last = starts[known[0]], ends[known[-1]]
    out: list[list[dict]] = []
    by_line: dict[int, list[int]] = {}
    for k, (li, _) in enumerate(lw):
        by_line.setdefault(li, []).append(k)
    for li in sorted(by_line):
        ks = by_line[li]
        matched = sum(1 for k in ks if times[k])
        if matched / len(ks) < 0.3 and (ends[ks[-1]] < t_first - 1 or starts[ks[0]] > t_last + 1):
            continue
        if matched == 0:
            continue
        out.append([{"start": round(starts[k], 3), "end": round(ends[k], 3), "text": lw[k][1]} for k in ks])
    return out


def lines_from_words(words: list[dict]) -> list[list[dict]]:
    out, cur = [], []
    for w in words:
        if cur and (w["start"] - cur[-1]["end"] > 0.75 or sum(len(x["text"]) + 1 for x in cur) + len(w["text"]) > LINE_CHARS):
            out.append(cur)
            cur = []
        cur.append({"start": w["start"], "end": w["end"], "text": w["text"]})
        if w.get("seg_end") and sum(len(x["text"]) + 1 for x in cur) > LINE_CHARS * 0.45:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def split_title(raw: str) -> tuple[str, str]:
    raw = (raw or "").strip()
    m = re.split(r"\s+[—–-]\s+", raw, maxsplit=1)
    if len(m) == 2:
        return m[1].strip(), m[0].strip()           # "Ijrochi — Nomi" → (nomi, ijrochi)
    return raw, ""


def run(ctx):
    src = ctx.get("src", audio_only=True, max_duration=MAX_DURATION)
    info = media.probe(src)
    if not info["has_audio"]:
        raise UserError("Faylda ovoz topilmadi.")
    dur = info["duration"]
    a, b = 0.0, dur
    if ctx.p("range"):
        try:
            a, b = media.parse_ranges(ctx.p("range"))[0]
        except (ValueError, IndexError) as e:
            raise UserError(f"Oraliq noto‘g‘ri: <code>{html.escape(ctx.p('range'))}</code>") from e
        b = min(b, dur)
        if a >= dur:
            raise UserError("Oraliq qo‘shiqdan tashqarida.")
    song = ctx.path("song.m4a")
    media.ffmpeg("-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", src, "-vn", "-c:a", "aac", "-b:a", "256k", song)

    # nom va ijrochi
    title, artist = split_title(ctx.p("title", ""))
    if not title:
        meta = ctx.meta.get("src", {})
        title = meta.get("track") or meta.get("title") or ""
        artist = artist or meta.get("artist") or ""
        if not meta.get("track") and " - " in title:
            artist, title = [x.strip() for x in title.split(" - ", 1)]
        title = re.sub(r"\s*[\[(](official|music|lyric|audio|video|клип|премьера)[^\])]*[\])]", "", title, flags=re.I)

    # vokal — Whisper musiqasiz ovozni ancha yaxshi taniydi
    ctx.tg.status("🎚 1/3 · Vokal musiqadan ajratilmoqda…")
    voice_src = song
    try:
        from ..stems import split
        voice_src, _ = split(song, ctx.path("vocals.wav"), ctx.path("music.wav"))
    except Exception as e:  # noqa: BLE001 — Demucs ishlamasa to'liq qo'shiq bilan davom etamiz
        log.warning("Demucs ishlamadi: %s", e)
    lang = None if ctx.p("lang", "auto") == "auto" else ctx.p("lang")
    ctx.tg.status("🧠 2/3 · Qo‘shiq so‘zlari tanilmoqda…")
    words, _ = ctx.words(voice_src, lang, music=True, model="medium", tag="lyric")

    user_lyrics = str(ctx.p("lyrics", "")).strip()
    if user_lyrics:
        lines = align(parse_lyrics(user_lyrics), words)
        if not lines and words:
            log.warning("Matn moslashmadi — Whisper qatorlari ishlatiladi")
            lines = lines_from_words(words)
    else:
        lines = lines_from_words(words)
    if not lines:
        ctx.tg.send_text("ℹ️ Qo‘shiqda so‘z topilmadi — klip matnsiz tayyorlanadi.")

    season = ctx.p("season", "auto")
    if season not in kaset.PALETTES:
        season = kaset.season_now(dt.datetime.now(dt.timezone(dt.timedelta(hours=5))).month)
    aspect = ctx.p("aspect", "16:9")
    clip_len = b - a

    def progress(k: float):
        ctx.tg.status(f"🎬 3/3 · Klip chizilmoqda… {int(k * 100)}%")

    ctx.tg.status("🎬 3/3 · Klip chizilmoqda… 0%")
    out = ctx.path("kaset.mp4")
    kaset.render(song, lines, out, title=title, artist=artist, season=season, aspect=aspect,
                 duration=clip_len, progress=progress)
    pal = kaset.PALETTES[season]
    cap = (f"🎵 <b>{html.escape(title or 'Lirik klip')}</b>" + (f" — {html.escape(artist)}" if artist else "")
           + f"\n📼 Kaset · {pal.name} · {aspect} · {len(lines)} qator")
    ctx.deliver_video(out, cap)
    ctx.done()
