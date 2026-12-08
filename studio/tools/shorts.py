"""✂️ Shorts: uzun videodan vertikal kliplar.

Rejimlar (params.mode):
  auto   — eng qiziq lahzalar: YouTube «ko‘p qayta ko‘rilgan» grafigi → (kalit bo'lsa) LLM → ovoz energiyasi;
  manual — siz bergan oraliqlar (params.ranges: "0:30-1:10, 2:05-2:40");
  full   — butun videoni ketma-ket bo'laklarga (params.part soniya) bo'lish.
Har uchala rejimda kesish chegaralari gap o'rtasiga tushmasligi uchun nutq bo'yicha suriladi.
params: count (auto), part (full), fit (crop|blur|orig), subs (0 — yo'q, 1..9 — dizayn), lang.
"""
from __future__ import annotations

import html
import logging

from .. import ass, llm, media, styles
from ..job import UserError
from ..transcribe import sentences

log = logging.getLogger(__name__)

MAX_DURATION = 3 * 3600          # havola uchun
FULL_MAX = 40 * 60               # «to'liq» rejimda butun video tanilishi kerak
LLM_MAX = 60 * 60
CLIP_LEN = 45.0                  # avto rejimdagi klip uzunligi (keyin gap bo'yicha suriladi)
MAX_CLIP = 180.0                 # YouTube Shorts — 3 daqiqagacha


# ---------- lahzalarni tanlash ----------
def _pick_windows(scores: list[tuple[float, float, float]], count: int, gap: float = 8.0):
    """(boshi, oxiri, ball) ro'yxatidan bir-biriga tegmaydigan eng yaxshilari, vaqt tartibida."""
    chosen = []
    for a, b, s in sorted(scores, key=lambda x: -x[2]):
        if all(b + gap <= c[0] or a >= c[1] + gap for c in chosen):
            chosen.append((a, b, s))
        if len(chosen) >= count:
            break
    return sorted(chosen)


def from_heatmap(heatmap: list[dict], duration: float, count: int, L: float = CLIP_LEN):
    if not heatmap:
        return []
    marks = [(float(m["start_time"]), float(m["end_time"]), float(m["value"])) for m in heatmap
             if m.get("value") is not None]
    if not marks:
        return []
    scores = []
    t = 3.0                                   # eng boshidagi bir necha soniya (logo, intro) tashlanadi
    while t + L <= duration:
        vals = [v for a, b, v in marks if b > t and a < t + L]
        if vals:
            scores.append((t, t + L, sum(vals) / len(vals)))
        t += 3.0
    return _pick_windows(scores, count)


def from_energy(path: str, duration: float, count: int, L: float = CLIP_LEN):
    """Ovoz balandligi va o'zgaruvchanligi — kulgi, qichqiriq, hayajonli joylar odatda shunda."""
    import numpy as np

    sr = 4000
    a = media.load_audio(path, sr=sr)
    if a.size < sr * 10:
        return [(0.0, min(duration, L), 1.0)]
    n = a.size // sr
    rms = np.sqrt((a[: n * sr].reshape(n, sr) ** 2).mean(axis=1) + 1e-9)
    db = 20 * np.log10(rms)
    z = (db - db.mean()) / (db.std() + 1e-6)
    W = int(L)
    scores = []
    for t in range(3, max(4, n - W), 3):
        seg = z[t: t + W]
        if seg.size < W // 2:
            break
        scores.append((float(t), float(t + W), float(seg.mean() + 0.6 * seg.std() + 0.4 * np.percentile(seg, 90))))
    return _pick_windows(scores, count)


def from_llm(words: list[dict], count: int, duration: float):
    sents = sentences(words)
    if not sents:
        return []
    lines, total = [], 0
    for s in sents:
        line = f"[{s['start']:.0f}-{s['end']:.0f}] {s['text']}"
        total += len(line)
        if total > 90000:
            break
        lines.append(line)
    prompt = (
        f"Below is a timestamped transcript (seconds) of a {media.fmt(duration)} video. Pick the {count} best moments "
        "to cut into standalone YouTube Shorts: strong hook in the first seconds, complete thought, funny/surprising/"
        "emotional peak, understandable without context. Each clip 20–60 seconds, must start at the beginning of a "
        "sentence and end at the end of one, no overlaps.\n"
        'Return JSON: {"clips": [{"start": <sec>, "end": <sec>, "title": "<short catchy title in the video\'s language>"}]}'
        "\n\nTRANSCRIPT:\n" + "\n".join(lines))
    data = llm.ask_json(prompt, "You are an expert short-form video editor.")
    clips = (data or {}).get("clips") if isinstance(data, dict) else None
    out = []
    for c in clips or []:
        try:
            a, b = float(c["start"]), float(c["end"])
        except (KeyError, TypeError, ValueError):
            continue
        if 0 <= a < b <= duration + 1 and 8 <= b - a <= MAX_CLIP:
            out.append((a, b, str(c.get("title") or "")[:100]))
    return sorted(out)[:count]


# ---------- chegaralarni gap bo'yicha surish ----------
def snap(a: float, b: float, sents: list[dict], duration: float) -> tuple[float, float]:
    starts = [s["start"] for s in sents]
    ends = [s["end"] for s in sents]
    # boshi: agar gap o'rtasiga tushsa — o'sha gap boshiga (6 s gacha orqaga), aks holda keyingi gap boshiga
    back = [x for x in starts if a - 6.0 <= x <= a + 0.6]
    fwd = [x for x in starts if a < x <= a + 3.0]
    if back:
        a2 = max(back)
    elif fwd:
        a2 = min(fwd)
    else:
        a2 = a
    # oxiri: gap tugaguncha (6 s gacha oldinga), bo'lmasa oldingi gap oxiri
    fwd_e = [x for x in ends if b - 0.8 <= x <= b + 6.0]
    back_e = [x for x in ends if a2 + 5 < x < b - 0.8]
    if fwd_e:
        b2 = min(fwd_e)
    elif back_e:
        b2 = max(back_e)
    else:
        b2 = b
    a2 = max(0.0, a2 - 0.15)
    b2 = min(duration, b2 + 0.35)
    if b2 - a2 > MAX_CLIP:
        b2 = a2 + MAX_CLIP
    return round(a2, 2), round(b2, 2)


def split_full(sents: list[dict], duration: float, part: float) -> list[tuple[float, float]]:
    out, a = [], 0.0
    if not sents:
        t = 0.0
        while t < duration - 1:
            out.append((t, min(duration, t + part)))
            t += part
        return out
    prev = None                                   # oldingi gap oxiri — kesish uchun nomzod
    for s in sents:
        e = s["end"]
        if e - a < part * 0.8:
            prev = e
            continue
        # bu gap bilan juda uzun bo'lib ketsa — oldingi gap oxirida kesamiz
        cut = prev if (e - a > part * 1.3 and prev is not None and prev - a >= part * 0.4) else e
        out.append((a, cut + 0.3))
        a = cut + 0.3
        prev = e if cut != e else None
    if duration - a > 3 and not (out and duration - a < part * 0.35):
        out.append((a, duration))
    elif out:                                       # kalta qoldiq oldingi qismga qo'shiladi
        out[-1] = (out[-1][0], duration)
    return [(round(x, 2), round(min(y, duration), 2)) for x, y in out]


# ---------- render ----------
def render_clip(ctx, src: str, info: dict, a: float, b: float, words: list[dict], fit: str, subs: int, out: str):
    if fit == "orig":
        W, H = media.target_size(info["width"], info["height"])
        chain = f"scale={W}:{H}:flags=lanczos,setsar=1"
    else:
        W, H = media.RATIOS["9:16"]
        chain = media.fit_filter(W, H, fit)
    if subs and words:
        clip_words = [dict(w, start=round(w["start"] - a, 3), end=round(w["end"] - a, 3))
                      for w in words if w["start"] >= a - 0.05 and w["end"] <= b + 0.3]
        if clip_words:
            ass_path = out + ".ass"
            with open(ass_path, "w", encoding="utf-8") as f:
                f.write(ass.build(clip_words, styles.get(subs), W, H))
            chain += "," + media.ass_filter(ass_path)
    media.ffmpeg("-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", src,
                 "-filter_complex", f"[0:v]{chain}[v]", "-map", "[v]", "-map", "0:a:0?",
                 *media.VENC, *media.AENC, *media.MP4, out)


def run(ctx):
    mode = ctx.p("mode", "auto")
    fit = ctx.p("fit", "crop")
    subs = ctx.pint("subs", 0)
    lang = None if ctx.p("lang", "auto") == "auto" else ctx.p("lang")
    src = ctx.get("src", max_duration=MAX_DURATION)
    info = media.probe(src)
    if not info["has_video"]:
        raise UserError("Faylda video topilmadi.")
    dur = info["duration"]
    titles: dict[int, str] = {}
    full_words: list[dict] | None = None

    if mode == "manual":
        try:
            windows = [(a, min(b, dur)) for a, b in media.parse_ranges(ctx.p("ranges", "")) if a < dur]
        except ValueError as e:
            raise UserError(f"Oraliqlar noto‘g‘ri: {html.escape(str(e))}") from e
        if not windows:
            raise UserError("Oraliqlar videodan tashqarida.")
        windows = windows[:10]
    elif mode == "full":
        if dur > FULL_MAX:
            raise UserError(f"«To‘liq» rejim {FULL_MAX // 60} daqiqagacha videolar uchun. Bu video {media.fmt(dur)}.")
        ctx.tg.status("🧠 Nutq tanilmoqda (gaplar chegarasini topish uchun)…")
        full_words, _ = ctx.words(src, lang)
        part = max(15, min(180, ctx.pint("part", 60)))
        windows = split_full(sentences(full_words), dur, part)
        if len(windows) > 30:
            raise UserError(f"{len(windows)} ta bo‘lak chiqadi — uzunroq bo‘lak tanlang.")
    else:
        count = max(1, min(6, ctx.pint("count", 3)))
        ctx.tg.status("🔎 Eng qiziq lahzalar qidirilmoqda…")
        found, how = [], ""
        heat = ctx.meta.get("src", {}).get("heatmap") or []
        if heat:
            found, how = from_heatmap(heat, dur, count), "YouTube’dagi «eng ko‘p qayta ko‘rilgan» grafigi"
        if not found and llm.provider() and dur <= LLM_MAX:
            ctx.tg.status("🧠 Nutq tanilmoqda (AI lahzalarni tanlashi uchun)…")
            full_words, _ = ctx.words(src, lang)
            ctx.tg.status("🤖 AI eng qiziq lahzalarni tanlamoqda…")
            picked = from_llm(full_words, count, dur)
            found = [(a, b, 1.0) for a, b, _ in picked]
            titles = {i: t for i, (_, _, t) in enumerate(picked)}
            how = "AI tahlili"
        if not found:
            found, how = from_energy(src, dur, count), "ovoz energiyasi"
        windows = [(a, b) for a, b, _ in found]
        log.info("Avto (%s): %s", how, windows)
        ctx.tg.status(f"🎯 {len(windows)} ta lahza topildi ({how}). Tayyorlanmoqda…")

    sent_ok = 0
    for i, (a, b) in enumerate(windows):
        n = f"{i + 1}/{len(windows)}"
        if full_words is not None:
            words = [w for w in full_words if a - 10 <= w["start"] <= b + 10]
        else:
            ctx.tg.status(f"🧠 {n}: nutq tanilmoqda…")
            words, _ = ctx.words(src, lang, start=max(0.0, a - 10), end=min(dur, b + 10), tag=f"w{i}")
        a2, b2 = snap(a, b, sentences(words), dur) if mode != "full" else (a, b)
        ctx.tg.status(f"🎬 {n}: {media.fmt(a2)}–{media.fmt(b2)} tayyorlanmoqda…")
        out = ctx.path(f"short{i + 1}.mp4")
        render_clip(ctx, src, info, a2, b2, words, fit, subs, out)
        title = titles.get(i, "")
        cap = (f"✂️ <b>{n}</b> · {media.fmt(a2)}–{media.fmt(b2)} ({int(round(b2 - a2))} s)"
               + (f"\n💡 {html.escape(title)}" if title else ""))
        try:
            ctx.deliver_video(out, cap)
            sent_ok += 1
        except UserError as e:
            ctx.tg.send_text(f"⚠️ {n}: {e}")
    ctx.done(f"✅ Tayyor: {sent_ok} ta klip.")
