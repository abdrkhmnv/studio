"""🎙 Ovoz bo'limi. JOB_OP:

tts        — matndan ovoz (params.text, params.voice uz_f|uz_m|ru_f|ru_m|en_f|en_m|eleven, params.rate slow|normal|fast)
transcript — nutqni matnga (.txt + .srt), params.lang
denoise    — shovqinni tozalash (RNNoise)
separate   — vokal / musiqani ajratish (Demucs), params.part vocals|music|both
dub        — dublyaj: nutq → tarjima → yangi ovoz, fon musiqasi saqlanadi (params.lang, params.to, params.gender)
"""
from __future__ import annotations

import asyncio
import html
import logging
import os
import subprocess

import numpy as np

from .. import llm, media, settings
from ..job import UserError
from ..transcribe import LANG_NAMES, sentences, srt

log = logging.getLogger(__name__)

VOICES = {
    "uz_f": "uz-UZ-MadinaNeural", "uz_m": "uz-UZ-SardorNeural",
    "ru_f": "ru-RU-SvetlanaNeural", "ru_m": "ru-RU-DmitryNeural",
    "en_f": "en-US-AriaNeural", "en_m": "en-US-GuyNeural",
}
RATES = {"slow": "-15%", "normal": "+0%", "fast": "+18%"}
RNNOISE_MODEL = ("https://raw.githubusercontent.com/GregorR/rnnoise-models/master/"
                 "somnolent-hogwash-2018-09-01/sh.rnnn")


# ---------- TTS ----------
def tts_edge(text: str, voice: str, out: str, rate: str = "+0%") -> str:
    import edge_tts

    async def go():
        await edge_tts.Communicate(text, voice, rate=rate).save(out)

    for attempt in range(3):
        try:
            asyncio.run(go())
            if os.path.exists(out) and os.path.getsize(out) > 0:
                return out
        except Exception as e:  # noqa: BLE001 — tarmoq xatolarida qayta urinamiz
            log.warning("edge-tts xatosi (%d): %s", attempt + 1, e)
    raise UserError("Ovoz yaratib bo‘lmadi (Microsoft TTS javob bermadi). Birozdan keyin qayta urinib ko‘ring.")


def tts_eleven(text: str, out: str) -> str:
    import requests

    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        raise UserError("✨ ElevenLabs uchun repo Secrets’ga <code>ELEVENLABS_API_KEY</code> qo‘shing (README).")
    voice = settings.get("ELEVENLABS_VOICE", "JBFqnCBsd6RMkjVDRZzb")
    model = settings.get("ELEVENLABS_MODEL", "eleven_multilingual_v2")
    r = requests.post(f"https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=mp3_44100_128",
                      headers={"xi-api-key": key}, json={"text": text, "model_id": model}, timeout=300)
    if r.status_code != 200:
        raise UserError(f"ElevenLabs xatosi ({r.status_code}): <code>{html.escape(r.text[:200])}</code>")
    with open(out, "wb") as f:
        f.write(r.content)
    return out


def tts(ctx):
    text = str(ctx.p("text", "")).strip()
    if not text:
        raise UserError("Matn bo‘sh.")
    voice = ctx.p("voice", "uz_f")
    ctx.tg.status("🗣 Ovoz yaratilmoqda…")
    out = ctx.path("ovoz.mp3")
    if voice == "eleven":
        tts_eleven(text, out)
        name = "ElevenLabs"
    else:
        v = VOICES.get(voice, VOICES["uz_f"])
        tts_edge(text, v, out, RATES.get(ctx.p("rate", "normal"), "+0%"))
        name = v.split("-")[2].replace("Neural", "")
    ctx.deliver_audio(out, f"🗣 {name} · {len(text)} belgi", title=text[:40], performer=name)


# ---------- transkript ----------
def transcript(ctx):
    src = ctx.get("src", audio_only=True, max_duration=2 * 3600)
    lang = None if ctx.p("lang", "auto") == "auto" else ctx.p("lang")
    ctx.tg.status("🧠 Nutq tanilmoqda…" + (" (o‘zbek tili — biroz uzoqroq)" if lang == "uz" else ""))
    words, got = ctx.words(src, lang)
    if not words:
        ctx.done("😕 Nutq topilmadi.")
        return
    sents = sentences(words)
    plain = "\n".join(s["text"] for s in sents)
    stamped = "\n".join(f"[{media.fmt(s['start'])}] {s['text']}" for s in sents)
    txt, sub = ctx.path("matn.txt"), ctx.path("subtitr.srt")
    with open(txt, "w", encoding="utf-8") as f:
        f.write(stamped + "\n")
    with open(sub, "w", encoding="utf-8") as f:
        f.write(srt(words))
    if len(plain) < 3500:
        ctx.tg.send_text(f"📝 <b>Matn</b> ({LANG_NAMES.get(got, got)}):\n\n{html.escape(plain)}")
    ctx.tg.send_document(txt, "📝 Vaqt belgilari bilan matn")
    ctx.tg.send_document(sub, "💬 .srt subtitr (CapCut, Premiere, YouTube uchun)")
    ctx.done(f"✅ Tayyor: {len(words)} so‘z, til — {LANG_NAMES.get(got, got)}.")


# ---------- shovqin ----------
def _rnnoise_model(ctx) -> str | None:
    import requests

    path = ctx.path("sh.rnnn")
    try:
        r = requests.get(RNNOISE_MODEL, timeout=60)
        r.raise_for_status()
        with open(path, "wb") as f:
            f.write(r.content)
        return path
    except Exception as e:  # noqa: BLE001
        log.warning("RNNoise modeli yuklanmadi: %s — afftdn ishlatiladi", e)
        return None


def denoise(ctx):
    src = ctx.get("src", max_duration=60 * 60)
    info = media.probe(src)
    if not info["has_audio"]:
        raise UserError("Faylda ovoz yo‘q.")
    ctx.tg.status("🧹 Shovqin tozalanmoqda…")
    model = _rnnoise_model(ctx)
    af = (f"highpass=f=70,arnndn=m='{media.filter_path(model)}':mix=0.9,afftdn=nr=8,loudnorm=I=-16:TP=-1.5"
          if model else "highpass=f=70,afftdn=nr=18:nf=-30,loudnorm=I=-16:TP=-1.5")
    if info["has_video"]:
        out = ctx.path("toza.mp4")
        media.ffmpeg("-i", src, "-map", "0:v:0", "-map", "0:a:0", "-c:v", "copy", "-af", af, *media.AENC,
                     *media.MP4, out)
        ctx.deliver_video(out, "🧹 Shovqin tozalandi")
    else:
        out = ctx.path("toza.mp3")
        media.ffmpeg("-i", src, "-af", af, "-c:a", "libmp3lame", "-b:a", "192k", out)
        ctx.deliver_audio(out, "🧹 Shovqin tozalandi")
    ctx.done()


# ---------- vokal / musiqa ----------
def separate(ctx):
    src = ctx.get("src", audio_only=True, max_duration=15 * 60)
    if not media.probe(src)["has_audio"]:
        raise UserError("Faylda ovoz yo‘q.")
    ctx.tg.status("🎚 Vokal va musiqa ajratilmoqda (Demucs, 2–6 daqiqa)…")
    from ..stems import split
    voc, mus = split(src, ctx.path("vokal.wav"), ctx.path("minus.wav"))
    part = ctx.p("part", "both")
    title = ctx.meta.get("src", {}).get("title", "")[:50]
    if part in ("vocals", "both"):
        ctx.deliver_audio(media.to_mp3(voc, ctx.path("vokal.mp3")), "🎤 Vokal (faqat ovoz)", title=f"{title} (vokal)")
    if part in ("music", "both"):
        ctx.deliver_audio(media.to_mp3(mus, ctx.path("minus.mp3")), "🎼 Minus (faqat musiqa)", title=f"{title} (minus)")
    ctx.done()


# ---------- dublyaj ----------
def _translate(texts: list[str], target: str) -> list[str]:
    out = llm.translate(texts, target)
    if out:
        return out
    from deep_translator import GoogleTranslator

    tr = GoogleTranslator(source="auto", target=target)
    res = []
    for t in texts:
        try:
            res.append(tr.translate(t) or t)
        except Exception as e:  # noqa: BLE001
            log.warning("tarjima xatosi: %s", e)
            res.append(t)
    return res


def _decode(path: str, sr: int) -> np.ndarray:
    return media.load_audio(path, sr=sr)


def _stretch(path: str, factor: float, out: str) -> str:
    media.ffmpeg("-i", path, "-af", f"atempo={min(2.0, max(0.5, factor)):.4f}", out)
    return out


def dub(ctx):
    src = ctx.get("src", max_duration=15 * 60)
    info = media.probe(src)
    if not info["has_audio"]:
        raise UserError("Videoda ovoz yo‘q.")
    lang = None if ctx.p("lang", "auto") == "auto" else ctx.p("lang")
    target = ctx.p("to", "uz")
    gender = ctx.p("gender", "f")
    voice = VOICES.get(f"{target}_{gender}", VOICES["uz_f"])

    ctx.tg.status("🧠 1/4 · Nutq tanilmoqda…")
    words, got = ctx.words(src, lang)
    sents = [s for s in sentences(words) if s["text"].strip()]
    if not sents:
        raise UserError("Videoda nutq topilmadi.")
    if got == target:
        raise UserError(f"Video allaqachon {LANG_NAMES.get(target, target)} tilida.")

    ctx.tg.status(f"🌐 2/4 · {len(sents)} ta gap tarjima qilinmoqda…")
    texts = _translate([s["text"] for s in sents], target)

    ctx.tg.status("🎚 3/4 · Fon musiqasi ajratilmoqda…")
    try:
        from ..stems import split
        _, bg = split(src, ctx.path("v.wav"), ctx.path("bg.wav"))
        bg_vol = 1.0
    except Exception as e:  # noqa: BLE001 — Demucs ishlamasa asl ovoz pastroq qilib qoldiriladi
        log.warning("Demucs ishlamadi: %s", e)
        bg, bg_vol = src, 0.12

    SR = 24000
    total = int((info["duration"] + 2) * SR)
    track = np.zeros(total, dtype=np.float32)
    for i, (s, text) in enumerate(zip(sents, texts)):
        if i % 5 == 0:
            ctx.tg.status(f"🗣 4/4 · Yangi ovoz: {i + 1}/{len(sents)}")
        if not text.strip():
            continue
        mp3 = tts_edge(text, voice, ctx.path(f"t{i}.mp3"))
        clip = _decode(mp3, SR)
        nxt = sents[i + 1]["start"] if i + 1 < len(sents) else info["duration"]
        slot = max(0.6, nxt - s["start"] - 0.05)
        need = clip.size / SR
        if need > slot * 1.03:
            clip = _decode(_stretch(mp3, min(1.7, need / slot), ctx.path(f"t{i}f.wav")), SR)
        at = int(s["start"] * SR)
        end = min(total, at + clip.size)
        track[at:end] += clip[: end - at]
    voice_wav = ctx.path("voice.wav")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    voice_wav], input=np.clip(track, -1, 1).tobytes(), check=True)

    out = ctx.path("dublyaj.mp4")
    media.ffmpeg("-i", src, "-i", bg, "-i", voice_wav, "-filter_complex",
                 f"[1:a]volume={bg_vol}[b];[2:a]volume=1.15[v];[b][v]amix=inputs=2:duration=first:normalize=0,"
                 f"loudnorm=I=-15:TP=-1.5[a]",
                 "-map", "0:v:0", "-map", "[a]", "-c:v", "copy", *media.AENC, "-shortest", *media.MP4, out)
    ctx.deliver_video(out, f"🌐 Dublyaj: {LANG_NAMES.get(got, got)} → {LANG_NAMES.get(target, target)} · "
                           f"{voice.split('-')[2].replace('Neural', '')}")
    ctx.done()


OPS = {"tts": tts, "transcript": transcript, "denoise": denoise, "separate": separate, "dub": dub}


def run(ctx):
    op = OPS.get(ctx.op)
    if not op:
        raise UserError(f"Noma’lum ovoz amali: {html.escape(ctx.op)}")
    op(ctx)
    if ctx.op == "tts":
        ctx.done()
