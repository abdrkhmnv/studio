"""💬 Subtitr: 9 ta dizayn.

phase=preview — nutq tanilib (keshga), 9 ta namuna o'z videongiz kadri ustida + tanlash tugmalari;
phase=render  — tanlangan dizayn (style) bilan butun videoga yoziladi.
Tugmalar: "sd:<sid>:<1..9>" (dizayn), "sp:<sid>:<auto|top|bottom>" (joylashuv) — bot qabul qiladi.
"""
from __future__ import annotations

from .. import ass, media, styles
from ..transcribe import LANG_NAMES

MAX_DURATION = 15 * 60
POS_LABELS = {"auto": "Avto", "top": "⬆️ Tepada", "bottom": "⬇️ Pastda"}   # bot tugmalari bilan bir xil


def design_keyboard(sid: int, pos: str) -> list[list[dict]]:
    """telegram/tgcloud/lib/keyboards.js dagi subtitleKeyboard() bilan bir xil."""
    rows = []
    for i, st in enumerate(styles.STYLES, 1):
        b = {"text": f"{i} · {st.name}", "callback_data": f"sd:{sid}:{i}"}
        if i % 2:
            rows.append([b])
        else:
            rows[-1].append(b)
    rows.append([{"text": ("✅ " if k == pos else "") + label, "callback_data": f"sp:{sid}:{k}"}
                 for k, label in POS_LABELS.items()])
    return rows


def _lang(ctx):
    lang = ctx.p("lang", "auto")
    return None if lang == "auto" else lang


def _source(ctx):
    src = ctx.get("src", max_duration=MAX_DURATION)
    info = media.probe(src)
    if not info["has_video"]:
        raise ValueError("Faylda video topilmadi")
    return src, info


def _words(ctx, src):
    lang = _lang(ctx)
    ctx.tg.status("🧠 Nutq tanilmoqda…" + (" (o‘zbek tili — biroz uzoqroq)" if lang == "uz" else ""))
    return ctx.words(src, lang, tag="sub")


def preview(ctx):
    src, info = _source(ctx)
    words, lang = _words(ctx, src)
    if not words:
        ctx.done("😕 Videoda nutq topilmadi — subtitr qo‘yadigan gap yo‘q.")
        return
    pos = ctx.p("pos", "auto")
    w, h = media.target_size(info["width"], info["height"])
    pivot = len(words) // 3
    t = min(words[pivot]["start"] + 0.05, max(0.0, info["duration"] - 0.1))
    ctx.tg.status("🎨 Dizayn namunalari tayyorlanmoqda…")
    photos = []
    for i, st in enumerate(styles.STYLES, 1):
        st = styles.placed(st, pos)
        chunks = ass.chunk_words(words, st)
        chunk, active = chunks[0], 0
        for c in chunks:
            if c[0]["start"] <= words[pivot]["start"] <= c[-1]["end"]:
                chunk = c
                active = next((k for k, x in enumerate(c) if x == words[pivot]), 0)
                break
        ass_path = ctx.path(f"p{i}.ass")
        with open(ass_path, "w", encoding="utf-8") as f:
            f.write(ass.preview(chunk, st, w, h, active=active))
        out = ctx.path(f"p{i}.jpg")
        media.ffmpeg("-ss", f"{t:.3f}", "-i", src, "-frames:v", "1",
                     "-vf", f"scale={w}:{h}:flags=lanczos,setsar=1,{media.ass_filter(ass_path)}", "-q:v", "3", out)
        photos.append((out, f"{i} · {st.name} — {st.hint}"))
    if not ctx.tg.send_album(photos):
        raise RuntimeError("Namunalarni yuborib bo‘lmadi")
    ctx.tg.send_text("👆 <b>Dizaynni tanlang.</b> Bir nechtasini ketma-ket sinash mumkin — nutq qayta tanilmaydi.\n"
                     "📍 Pastki qatorda subtitrni <b>tepaga</b> yoki <b>pastga</b> qo‘yasiz.",
                     design_keyboard(ctx.sid, pos))
    ctx.done(f"✅ Nutq tanildi: {len(words)} ta so‘z, til — {LANG_NAMES.get(lang, lang or '?')}. Dizaynni tanlang 👇")


def render(ctx):
    src, info = _source(ctx)
    words, _ = _words(ctx, src)
    if not words:
        ctx.done("😕 Videoda nutq topilmadi.")
        return
    pos = ctx.p("pos", "auto")
    style = styles.placed(styles.get(ctx.p("style", 1)), pos)
    w, h = media.target_size(info["width"], info["height"])
    ctx.tg.status(f"🎬 «{style.name}» dizayni bilan subtitr yozilmoqda ({media.fmt(info['duration'])})…")
    ass_path = ctx.path("sub.ass")
    with open(ass_path, "w", encoding="utf-8") as f:
        f.write(ass.build(words, style, w, h))
    out = ctx.path("subtitr.mp4")
    media.ffmpeg("-i", src, "-vf", f"scale={w}:{h}:flags=lanczos,setsar=1,{media.ass_filter(ass_path)}",
                 "-map", "0:v:0", "-map", "0:a:0?", *media.VENC, *media.AENC, *media.MP4, out)
    where = "" if pos == "auto" else " · " + POS_LABELS.get(pos, "")
    ctx.deliver_video(out, f"🎨 <b>{style.name}</b>{where} · {len(words)} so‘z")
    ctx.done("✅ Tayyor! Boshqa dizaynni ham tanlab ko‘rishingiz mumkin 👆")


def run(ctx):
    (preview if ctx.p("phase", "preview") == "preview" else render)(ctx)
