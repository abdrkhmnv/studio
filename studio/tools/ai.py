"""🤖 AI generatsiya. JOB_OP:

t2v     — matndan video (fal: Seedance 2.0 | Kling 3 Pro | Veo 3.1), params.prompt, model, ratio
i2v     — rasmdan video (inputs.src — rasm), params.prompt, model
t2i     — rasm yaratish: free (Pollinations, bepul) | nano | flux; params.prompt, ratio
music   — musiqa yaratish (fal: ElevenLabs Music), params.prompt, seconds
upscale — sifatni oshirish: rasm yoki video; params.engine free (ffmpeg) | ai (fal SeedVR)
rembg   — fonni olib tashlash (rembg, bepul): rasm yoki 20 s gacha video; params.bg none|white|black|green
"""
from __future__ import annotations

import html
import logging
import os
import urllib.parse

from .. import fal, media
from ..job import UserError

log = logging.getLogger(__name__)

SIZES = {"9:16": (768, 1344), "16:9": (1344, 768), "1:1": (1024, 1024)}
NO_KEY = ("🔑 Bu model pullik — repo Secrets’ga <code>FAL_KEY</code> qo‘shing (fal.ai → Dashboard → Keys). "
          "Batafsil: README → «Pullik modellar».")


def _prompt(ctx, required=True) -> str:
    p = str(ctx.p("prompt", "")).strip()
    if required and not p:
        raise UserError("Tavsif (prompt) bo‘sh.")
    return p[:2500]


def _waiter(ctx, what: str):
    def on_wait(sec: int, pos):
        q = f" · navbatda {pos}-o‘rin" if pos else ""
        ctx.tg.status(f"⏳ {what}… {sec // 60}:{sec % 60:02d}{q}")
    return on_wait


def _fal(ctx, key: str, args: dict, what: str, out: str) -> str:
    if not fal.enabled():
        raise UserError(NO_KEY)
    try:
        res = fal.run(key, args, on_wait=_waiter(ctx, what))
    except fal.FalError as e:
        raise UserError(f"fal.ai: {html.escape(str(e))}") from e
    except Exception as e:  # noqa: BLE001 — API xatosi matnini ko'rsatamiz
        msg = str(e)
        if "balance" in msg.lower() or "402" in msg or "credit" in msg.lower():
            raise UserError("fal.ai hisobida mablag‘ tugagan — fal.ai → Billing.") from e
        raise UserError(f"fal.ai xatosi: <code>{html.escape(msg[-300:])}</code>") from e
    url = fal.first_url(res)
    if not url:
        raise UserError(f"Model natija qaytarmadi: <code>{html.escape(str(res)[:300])}</code>")
    return fal.download(url, out)


# ---------- video ----------
def t2v(ctx):
    prompt = _prompt(ctx)
    m = ctx.p("model", "seedance")
    ratio = ctx.p("ratio", "9:16")
    args = {"prompt": prompt, "aspect_ratio": ratio}
    out = _fal(ctx, f"t2v_{m}", args, f"🎬 {fal.NAMES.get(m, m)} video yaratmoqda", ctx.path("ai.mp4"))
    ctx.deliver_video(out, f"🎬 <b>{fal.NAMES.get(m, m)}</b>\n<i>{html.escape(prompt[:300])}</i>")


def i2v(ctx):
    img = ctx.get("src")
    prompt = _prompt(ctx, required=False) or "Bring this image to life with natural, cinematic motion."
    m = ctx.p("model", "kling")
    if not fal.enabled():
        raise UserError(NO_KEY)
    ctx.tg.status("⬆️ Rasm modelga yuklanmoqda…")
    url = fal.upload(img)
    out = _fal(ctx, f"i2v_{m}", {"prompt": prompt, "image_url": url},
               f"🎞 {fal.NAMES.get(m, m)} rasmni jonlantirmoqda", ctx.path("ai.mp4"))
    ctx.deliver_video(out, f"🎞 <b>{fal.NAMES.get(m, m)}</b>\n<i>{html.escape(prompt[:300])}</i>")


# ---------- rasm ----------
def _pollinations(prompt: str, w: int, h: int, out: str) -> str:
    import requests

    url = ("https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt, safe="")
           + f"?width={w}&height={h}&nologo=true&model=flux&enhance=true")
    for _ in range(3):
        try:
            r = requests.get(url, timeout=180)
            if r.status_code == 200 and r.headers.get("content-type", "").startswith("image/"):
                with open(out, "wb") as f:
                    f.write(r.content)
                return out
            log.warning("Pollinations %s: %s", r.status_code, r.text[:200])
        except Exception as e:  # noqa: BLE001
            log.warning("Pollinations xatosi: %s", e)
    raise UserError("Bepul rasm xizmati (Pollinations) hozir javob bermadi — keyinroq urinib ko‘ring "
                    "yoki pullik modelni tanlang.")


def t2i(ctx):
    prompt = _prompt(ctx)
    m = ctx.p("model", "free")
    ratio = ctx.p("ratio", "1:1")
    w, h = SIZES.get(ratio, SIZES["1:1"])
    if m == "free":
        ctx.tg.status("🎨 Rasm chizilmoqda (bepul FLUX)…")
        raw = _pollinations(prompt, w, h, ctx.path("rasm.jpg"))
        name = "FLUX (bepul)"
    else:
        args = {"prompt": prompt}
        if m == "nano":
            args.update(aspect_ratio=ratio, num_images=1)
        else:
            args.update(image_size={"width": w, "height": h}, num_images=1)
        raw = _fal(ctx, f"t2i_{m}", args, f"🎨 {fal.NAMES.get(m, m)} chizmoqda", ctx.path("rasm.bin"))
        name = fal.NAMES.get(m, m)
    jpg = ctx.path("rasm_out.jpg")
    media.ffmpeg("-i", raw, "-q:v", "2", jpg)
    cap = f"🎨 <b>{name}</b>\n<i>{html.escape(prompt[:300])}</i>"
    if not ctx.tg.send_photo(jpg, cap):
        raise UserError("Rasmni yuborib bo‘lmadi.")
    ctx.tg.send_document(raw if os.path.splitext(raw)[1] in (".png", ".jpg", ".webp") else jpg, "📎 Asl sifatda")


# ---------- musiqa ----------
def music(ctx):
    prompt = _prompt(ctx)
    sec = max(10, min(180, ctx.pint("seconds", 30)))
    out = _fal(ctx, "music", {"prompt": prompt, "music_length_ms": sec * 1000},
               "🎼 Musiqa yaratilmoqda", ctx.path("musiqa.bin"))
    ctx.deliver_audio(out, f"🎼 <i>{html.escape(prompt[:300])}</i>", title=prompt[:40], performer="AI")


# ---------- sifatni oshirish ----------
def upscale(ctx):
    src = ctx.get("src", max_duration=5 * 60)
    image = media.is_image(src) or not media.probe(src)["has_video"] or ctx.items("src")[0].get("type") == "photo"
    engine = ctx.p("engine", "free")
    if engine == "ai":
        if not fal.enabled():
            raise UserError(NO_KEY)
        ctx.tg.status("⬆️ Fayl modelga yuklanmoqda…")
        url = fal.upload(src)
        if image:
            out = _fal(ctx, "up_image", {"image_url": url}, "✨ SeedVR rasmni tiniqlashtirmoqda", ctx.path("up.bin"))
            jpg = ctx.path("up.jpg")
            media.ffmpeg("-i", out, "-q:v", "2", jpg)
            ctx.tg.send_document(jpg, "✨ Sifati oshirildi (SeedVR)")
        else:
            out = _fal(ctx, "up_video", {"video_url": url}, "✨ SeedVR videoni tiniqlashtirmoqda", ctx.path("up.mp4"))
            ctx.deliver_video(out, "✨ Sifati oshirildi (SeedVR)")
        return
    # bepul: lanczos ×2 + o'tkirlash (AI emas, lekin yumshoq tiniqlik beradi)
    ctx.tg.status("⬆️ Sifat oshirilmoqda (oddiy usul)…")
    if image:
        info = media.probe(src)
        k = min(2.0, 4096 / max(info["width"], info["height"], 1))
        out = ctx.path("up.png")
        media.ffmpeg("-i", src, "-vf", f"scale=iw*{k:.3f}:ih*{k:.3f}:flags=lanczos,unsharp=5:5:0.8:5:5:0.0,"
                                       "hqdn3d=1.5:1.5:3:3", out)
        ctx.tg.send_document(out, f"⬆️ ×{k:.1f} (oddiy usul). AI usuli: «✨ AI (SeedVR)»")
    else:
        info = media.probe(src)
        k = min(2.0, 2160 / min(info["width"], info["height"]))
        out = ctx.path("up.mp4")
        media.ffmpeg("-i", src, "-vf", f"hqdn3d=1.5:1.5:4:4,scale={media.even(info['width'] * k)}:"
                                       f"{media.even(info['height'] * k)}:flags=lanczos,unsharp=5:5:0.7:5:5:0.0",
                     "-map", "0:v:0", "-map", "0:a:0?", *media.VENC, *media.AENC, *media.MP4, out)
        ctx.deliver_video(out, f"⬆️ ×{k:.1f} (oddiy usul)")


# ---------- fon ----------
BG = {"white": (255, 255, 255, 255), "black": (0, 0, 0, 255), "green": (0, 177, 64, 255)}


def rembg(ctx):
    from PIL import Image
    from rembg import new_session, remove

    src = ctx.get("src", max_duration=20)
    bg = ctx.p("bg", "none")
    image = media.is_image(src) or not media.probe(src)["has_video"] or ctx.items("src")[0].get("type") == "photo"
    ctx.tg.status("✂️ Fon olib tashlanmoqda…")
    session = new_session("isnet-general-use" if image else "u2net_human_seg")
    if image:
        im = Image.open(src).convert("RGBA")
        cut = remove(im, session=session)
        if bg in BG:
            base = Image.new("RGBA", cut.size, BG[bg])
            base.alpha_composite(cut)
            cut = base
        out = ctx.path("fonsiz.png")
        cut.save(out)
        ctx.tg.send_document(out, "✂️ Fon olib tashlandi (PNG)")
        return
    info = media.probe(src)
    W, H = media.target_size(info["width"], info["height"], 720)
    frames = ctx.path("f")
    os.makedirs(frames, exist_ok=True)
    media.ffmpeg("-i", src, "-vf", f"fps=24,scale={W}:{H}", os.path.join(frames, "%05d.png"))
    files = sorted(os.listdir(frames))
    color = BG.get(bg, BG["green"])
    for i, name in enumerate(files):
        if i % 24 == 0:
            ctx.tg.status(f"✂️ Fon olib tashlanmoqda… {100 * i // max(1, len(files))}%")
        p = os.path.join(frames, name)
        cut = remove(Image.open(p).convert("RGBA"), session=session)
        base = Image.new("RGBA", cut.size, color)
        base.alpha_composite(cut)
        base.convert("RGB").save(p)
    out = ctx.path("fonsiz.mp4")
    media.ffmpeg("-framerate", "24", "-i", os.path.join(frames, "%05d.png"), "-i", src,
                 "-map", "0:v", "-map", "1:a:0?", *media.VENC, *media.AENC, "-shortest", *media.MP4, out)
    ctx.deliver_video(out, "✂️ Fon almashtirildi" + (" (yashil — CapCut’da «Chroma key» bilan olib tashlanadi)"
                                                     if color == BG["green"] else ""))


OPS = {"t2v": t2v, "i2v": i2v, "t2i": t2i, "music": music, "upscale": upscale, "rembg": rembg}


def run(ctx):
    op = OPS.get(ctx.op)
    if not op:
        raise UserError(f"Noma’lum AI amali: {html.escape(ctx.op)}")
    op(ctx)
    ctx.done()
