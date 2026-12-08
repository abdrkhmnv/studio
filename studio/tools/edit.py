"""🎞 Montaj asboblari (ffmpeg). JOB_OP:

trim     — kesish (params.range "15-45")
merge    — birlashtirish (inputs.src — 2..10 ta video; params.transition: none|fade)
aspect   — format (params.ratio 9:16|16:9|1:1|4:5, params.fit crop|blur|pad)
speed    — tezlik (params.factor 0.5..3)
music    — musiqa qo'shish (inputs.music; params.mode mix|replace, params.vol 0.15|0.3|0.6)
mute     — ovozni o'chirish
audio    — ovozni MP3 qilib ajratish
compress — siqish (params.size 720|480|tg)
logo     — logo qo'yish (inputs.logo — rasm; params.corner tl|tr|bl|br)
text     — matn yozish (params.text, params.place top|center|bottom)
gif      — GIF (params.range, bo'lmasa birinchi 6 s)
reverse  — teskari (60 s gacha)
"""
from __future__ import annotations

import html
import os

from .. import media
from ..job import UserError

MAX_DURATION = 30 * 60


def _src(ctx, need_video=True, max_duration=MAX_DURATION):
    path = ctx.get("src", max_duration=max_duration)
    info = media.probe(path)
    if need_video and not info["has_video"]:
        raise UserError("Faylda video topilmadi.")
    return path, info


def _range(ctx, dur: float, default: tuple[float, float] | None = None) -> tuple[float, float]:
    raw = ctx.p("range", "")
    if not raw:
        if default:
            return default
        raise UserError("Oraliq berilmagan.")
    try:
        a, b = media.parse_ranges(raw)[0]
    except (ValueError, IndexError) as e:
        raise UserError(f"Oraliq noto‘g‘ri: <code>{html.escape(raw)}</code>") from e
    if a >= dur:
        raise UserError(f"Boshlanish ({media.fmt(a)}) video uzunligidan ({media.fmt(dur)}) katta.")
    return a, min(b, dur)


def _atempo(f: float) -> str:
    """atempo 0.5..2 oralig'ida ishlaydi — kattaroq/kichikroq qiymat zanjir bo'ladi."""
    parts = []
    while f > 2.0:
        parts.append("atempo=2.0")
        f /= 2.0
    while f < 0.5:
        parts.append("atempo=0.5")
        f /= 0.5
    parts.append(f"atempo={f:.4f}")
    return ",".join(parts)


# ---------- amallar ----------
def trim(ctx):
    src, info = _src(ctx, need_video=False)
    a, b = _range(ctx, info["duration"])
    ctx.tg.status(f"✂️ {media.fmt(a)}–{media.fmt(b)} kesilmoqda…")
    if info["has_video"]:
        out = ctx.path("trim.mp4")
        media.ffmpeg("-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", src, "-map", "0:v:0", "-map", "0:a:0?",
                     *media.VENC, *media.AENC, *media.MP4, out)
        ctx.deliver_video(out, f"✂️ {media.fmt(a)}–{media.fmt(b)}")
    else:
        out = ctx.path("trim.mp3")
        media.ffmpeg("-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", src, "-vn", "-c:a", "libmp3lame", "-b:a", "192k", out)
        ctx.deliver_audio(out, f"✂️ {media.fmt(a)}–{media.fmt(b)}")


def merge(ctx):
    paths = ctx.get_all("src", max_duration=MAX_DURATION)
    if len(paths) < 2:
        raise UserError("Kamida 2 ta video kerak.")
    infos = [media.probe(p) for p in paths]
    if not all(i["has_video"] for i in infos):
        raise UserError("Hamma fayl video bo‘lishi kerak.")
    W, H = media.target_size(infos[0]["width"], infos[0]["height"])
    fade = ctx.p("transition", "none") == "fade"
    ctx.tg.status(f"🔗 {len(paths)} ta video birlashtirilmoqda…")
    args, parts = [], []
    for p in paths:
        args += ["-i", p]
    for i, inf in enumerate(infos):
        parts.append(f"[{i}:v]{media.fit_filter(W, H, 'blur', tag=str(i))},fps=30,format=yuv420p[v{i}]")
        if inf["has_audio"]:
            parts.append(f"[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo,"
                         f"apad,atrim=0:{inf['duration']:.3f}[a{i}]")
        else:
            parts.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{inf['duration']:.3f}[a{i}]")
    n = len(paths)
    if fade:
        D = 0.5
        v_prev, a_prev, offset = "[v0]", "[a0]", 0.0
        for i in range(1, n):
            offset += infos[i - 1]["duration"] - D
            parts.append(f"{v_prev}[v{i}]xfade=transition=fade:duration={D}:offset={offset:.3f}[vx{i}]")
            parts.append(f"{a_prev}[a{i}]acrossfade=d={D}[ax{i}]")
            v_prev, a_prev = f"[vx{i}]", f"[ax{i}]"
        vout, aout = v_prev, a_prev
    else:
        parts.append("".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[vc][ac]")
        vout, aout = "[vc]", "[ac]"
    out = ctx.path("merge.mp4")
    media.ffmpeg(*args, "-filter_complex", ";".join(parts), "-map", vout, "-map", aout,
                 *media.VENC, *media.AENC, *media.MP4, out)
    ctx.deliver_video(out, f"🔗 {n} ta video birlashtirildi")


def aspect(ctx):
    src, info = _src(ctx)
    ratio = ctx.p("ratio", "9:16")
    W, H = media.RATIOS.get(ratio, media.RATIOS["9:16"])
    fit = ctx.p("fit", "blur")
    ctx.tg.status(f"📐 {ratio} formatga o‘tkazilmoqda…")
    out = ctx.path("aspect.mp4")
    media.ffmpeg("-i", src, "-filter_complex", f"[0:v]{media.fit_filter(W, H, fit)}[v]",
                 "-map", "[v]", "-map", "0:a:0?", *media.VENC, *media.AENC, *media.MP4, out)
    ctx.deliver_video(out, f"📐 {ratio}")


def speed(ctx):
    src, info = _src(ctx, need_video=False)
    f = max(0.25, min(4.0, ctx.pfloat("factor", 1.5)))
    ctx.tg.status(f"⏩ Tezlik ×{f:g}…")
    if info["has_video"]:
        out = ctx.path("speed.mp4")
        args = ["-i", src, "-filter_complex", f"[0:v]setpts=PTS/{f}[v]" + (
            f";[0:a]{_atempo(f)}[a]" if info["has_audio"] else ""), "-map", "[v]"]
        if info["has_audio"]:
            args += ["-map", "[a]"]
        media.ffmpeg(*args, *media.VENC, *media.AENC, *media.MP4, out)
        ctx.deliver_video(out, f"⏩ ×{f:g}")
    else:
        out = ctx.path("speed.mp3")
        media.ffmpeg("-i", src, "-af", _atempo(f), "-c:a", "libmp3lame", "-b:a", "192k", out)
        ctx.deliver_audio(out, f"⏩ ×{f:g}")


def music(ctx):
    src, info = _src(ctx)
    track = ctx.get("music", audio_only=True)
    mode = ctx.p("mode", "mix")
    vol = max(0.05, min(1.0, ctx.pfloat("vol", 0.3)))
    ctx.tg.status("🎵 Musiqa qo‘shilmoqda…")
    out = ctx.path("music.mp4")
    d = info["duration"]
    fade = f"afade=t=out:st={max(0.0, d - 2):.3f}:d=2"
    if mode == "replace" or not info["has_audio"]:
        fc = f"[1:a]volume={min(1.0, vol * 2.5):.3f},atrim=0:{d:.3f},{fade}[a]"
    else:
        # ovoz bor joylarda musiqa avtomatik pasayadi (sidechain ducking)
        fc = (f"[1:a]volume={vol:.3f},atrim=0:{d:.3f},{fade}[m];"
              f"[0:a]asplit=2[v1][v2];"
              f"[m][v2]sidechaincompress=threshold=0.04:ratio=6:attack=20:release=400[md];"
              f"[v1][md]amix=inputs=2:duration=first:normalize=0[a]")
    media.ffmpeg("-i", src, "-stream_loop", "-1", "-i", track, "-filter_complex", fc,
                 "-map", "0:v:0", "-map", "[a]", "-c:v", "copy", *media.AENC, "-shortest", *media.MP4, out)
    ctx.deliver_video(out, "🎵 Musiqa qo‘shildi")


def mute(ctx):
    src, _ = _src(ctx)
    ctx.tg.status("🔇 Ovoz o‘chirilmoqda…")
    out = ctx.path("mute.mp4")
    media.ffmpeg("-i", src, "-map", "0:v:0", "-c:v", "copy", "-an", *media.MP4, out)
    ctx.deliver_video(out, "🔇 Ovozsiz")


def audio(ctx):
    src = ctx.get("src", audio_only=True, max_duration=3 * 3600)
    if not media.probe(src)["has_audio"]:
        raise UserError("Faylda ovoz yo‘q.")
    ctx.tg.status("🎧 MP3 tayyorlanmoqda…")
    meta = ctx.meta.get("src", {})
    out = media.to_mp3(src, ctx.path("audio.mp3"))
    ctx.deliver_audio(out, "🎧 Ovoz ajratildi", title=meta.get("title", "")[:60], performer=meta.get("uploader", ""))


def compress(ctx):
    src, info = _src(ctx, max_duration=3 * 3600)
    size = ctx.p("size", "720")
    before = os.path.getsize(src)
    ctx.tg.status("🗜 Siqilmoqda…")
    if size == "tg":
        out = ctx.path("c.mp4")
        media.ffmpeg("-i", src, *media.VENC, *media.AENC, *media.MP4, out)
        final = media.fit_telegram(out)
        if not final:
            raise UserError("50 MB gacha siqib bo‘lmadi — videoni qisqartiring.")
    else:
        short = int(size)
        w, h = info["width"], info["height"]
        k = min(1.0, short / min(w, h))
        final = ctx.path("c.mp4")
        media.ffmpeg("-i", src, "-vf", f"scale={media.even(w * k)}:{media.even(h * k)}:flags=lanczos",
                     "-c:v", "libx264", "-preset", "medium", "-crf", "27", "-pix_fmt", "yuv420p",
                     "-c:a", "aac", "-b:a", "96k", *media.MP4, final)
    after = os.path.getsize(final)
    ctx.deliver_video(final, f"🗜 {before / 1048576:.1f} MB → {after / 1048576:.1f} MB")


def logo(ctx):
    src, info = _src(ctx)
    img = ctx.get("logo")
    corner = ctx.p("corner", "tr")
    W, H = media.target_size(info["width"], info["height"])
    lw = media.even(min(W, H) * 0.18)
    m = media.even(min(W, H) * 0.035)
    x = {"tl": f"{m}", "bl": f"{m}"}.get(corner, f"W-w-{m}")
    y = {"tl": f"{m}", "tr": f"{m}"}.get(corner, f"H-h-{m}")
    ctx.tg.status("🏷 Logo qo‘yilmoqda…")
    out = ctx.path("logo.mp4")
    media.ffmpeg("-i", src, "-i", img, "-filter_complex",
                 f"[0:v]scale={W}:{H}:flags=lanczos,setsar=1[b];[1:v]scale={lw}:-1,format=rgba,"
                 f"colorchannelmixer=aa=0.92[l];[b][l]overlay={x}:{y}[v]",
                 "-map", "[v]", "-map", "0:a:0?", *media.VENC, *media.AENC, *media.MP4, out)
    ctx.deliver_video(out, "🏷 Logo qo‘yildi")


def text(ctx):
    src, info = _src(ctx)
    txt = str(ctx.p("text", "")).strip()
    if not txt:
        raise UserError("Matn bo‘sh.")
    place = ctx.p("place", "top")
    W, H = media.target_size(info["width"], info["height"])
    short = min(W, H)
    fs = int(short * (0.075 if len(txt) < 24 else 0.058))
    tf = ctx.path("text.txt")
    # uzun matn ikki-uch qatorga bo'linadi
    words, lines, cur = txt.split(), [], ""
    limit = max(10, int(W / (fs * 0.58)))
    for w in words:
        if cur and len(cur) + 1 + len(w) > limit:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    lines.append(cur)
    with open(tf, "w", encoding="utf-8") as f:
        f.write("\n".join(lines[:4]))
    y = {"top": f"{int(H * 0.08)}", "center": "(h-text_h)/2"}.get(place, f"h-text_h-{int(H * 0.12)}")
    font = os.path.join(media.FONTS_DIR, "Montserrat-ExtraBold.ttf")
    dt = (f"drawtext=fontfile='{media.filter_path(font)}':textfile='{media.filter_path(tf)}':"
          f"fontsize={fs}:fontcolor=white:borderw={max(2, fs // 12)}:bordercolor=black@0.85:"
          f"line_spacing={fs // 5}:x=(w-text_w)/2:y={y}:text_align=center")
    ctx.tg.status("📝 Matn yozilmoqda…")
    out = ctx.path("text.mp4")
    media.ffmpeg("-i", src, "-vf", f"scale={W}:{H}:flags=lanczos,setsar=1,{dt}",
                 "-map", "0:v:0", "-map", "0:a:0?", *media.VENC, *media.AENC, *media.MP4, out)
    ctx.deliver_video(out, "📝 Matn qo‘shildi")


def gif(ctx):
    src, info = _src(ctx, max_duration=60 * 60)
    a, b = _range(ctx, info["duration"], default=(0.0, min(6.0, info["duration"])))
    if b - a > 15:
        b = a + 15
    ctx.tg.status("🎞 GIF tayyorlanmoqda…")
    out = ctx.path("anim.gif")
    w = 480 if info["width"] >= info["height"] else 360
    media.ffmpeg("-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", src, "-filter_complex",
                 f"[0:v]fps=12,scale={w}:-2:flags=lanczos,split[x][y];[x]palettegen=max_colors=128[p];"
                 f"[y][p]paletteuse=dither=bayer:bayer_scale=4", out)
    if os.path.getsize(out) > media.TG_LIMIT:
        raise UserError("GIF juda katta — qisqaroq qism tanlang.")
    if not ctx.tg.send_animation(out, f"🎞 {media.fmt(a)}–{media.fmt(b)}"):
        ctx.tg.send_document(out, "🎞 GIF")


def reverse(ctx):
    src, info = _src(ctx, max_duration=60)
    ctx.tg.status("⏪ Teskari aylantirilmoqda…")
    out = ctx.path("reverse.mp4")
    args = ["-i", src, "-vf", "reverse"]
    if info["has_audio"]:
        args += ["-af", "areverse"]
    media.ffmpeg(*args, *media.VENC, *media.AENC, *media.MP4, out)
    ctx.deliver_video(out, "⏪ Teskari")


OPS = {"trim": trim, "merge": merge, "aspect": aspect, "speed": speed, "music": music, "mute": mute,
       "audio": audio, "compress": compress, "logo": logo, "text": text, "gif": gif, "reverse": reverse}


def run(ctx):
    op = OPS.get(ctx.op)
    if not op:
        raise UserError(f"Noma’lum montaj amali: {html.escape(ctx.op)}")
    op(ctx)
    ctx.done()
