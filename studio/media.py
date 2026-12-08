"""ffmpeg / yt-dlp yordamchilari: manbani yuklash, ma'lumot olish, kodlash, Telegram o'lchamiga moslash."""
from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import time

log = logging.getLogger(__name__)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS_DIR = os.path.join(ROOT, "fonts")
MAX_SIDE = 1080                    # kalta tomoni bundan katta bo'lsa kichraytiriladi
TG_LIMIT = 49 * 1024 * 1024

# H.264 + AAC — Telegram va barcha telefonlar o'ynaydi
VENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p"]
AENC = ["-c:a", "aac", "-b:a", "160k"]
MP4 = ["-movflags", "+faststart"]


def ffmpeg(*args: str, quiet: bool = True):
    cmd = ["ffmpeg", "-nostdin", "-y"] + (["-v", "error"] if quiet else []) + [str(a) for a in args]
    log.debug("ffmpeg %s", " ".join(cmd))
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError("ffmpeg xatosi: " + (res.stderr or "").strip()[-400:])


def probe(path: str) -> dict:
    """{width, height, duration, has_video, has_audio, fps}. Audio fayl uchun width=height=0."""
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,width,height,avg_frame_rate,disposition:stream_side_data=rotation:format=duration",
         "-of", "json", path], check=True, capture_output=True, text=True).stdout
    d = json.loads(out)
    streams = d.get("streams") or []
    vids = [s for s in streams if s.get("codec_type") == "video" and not (s.get("disposition") or {}).get("attached_pic")]
    v = vids[0] if vids else {}
    w, h = int(v.get("width", 0) or 0), int(v.get("height", 0) or 0)
    for sd in v.get("side_data_list", []) or []:
        if abs(int(sd.get("rotation", 0) or 0)) in (90, 270):
            w, h = h, w
    fps = 30.0
    m = re.fullmatch(r"(\d+)/(\d+)", str(v.get("avg_frame_rate", "")))
    if m and int(m.group(2)):
        fps = int(m.group(1)) / int(m.group(2)) or 30.0
    return {"width": w, "height": h, "duration": float(d.get("format", {}).get("duration", 0) or 0),
            "has_video": bool(vids), "has_audio": any(s.get("codec_type") == "audio" for s in streams),
            "fps": fps}


def is_image(path: str) -> bool:
    return os.path.splitext(path)[1].lower() in (".jpg", ".jpeg", ".png", ".webp", ".bmp")


def even(x: float) -> int:
    return max(2, int(round(x / 2)) * 2)


def target_size(w: int, h: int, max_side: int = MAX_SIDE) -> tuple[int, int]:
    """Kalta tomoni max_side dan oshmaydigan, juft o'lchamlar."""
    short = min(w, h)
    if short > max_side:
        k = max_side / short
        w, h = w * k, h * k
    return even(w), even(h)


RATIOS = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080), "4:5": (1080, 1350)}


def fit_filter(W: int, H: int, fit: str, tag: str = "") -> str:
    """Videoni WxH ramkaga joylash: crop — markazdan kesish, blur — xira fon ustida, pad — qora chiziqlar.
    Natija — kirish yorlig'idan keyin qo'yiladigan zanjir: f"[0:v]{fit_filter(...)}[v]".
    tag — bitta grafda bir necha marta ishlatilsa ichki yorliqlar to'qnashmasligi uchun."""
    if fit == "crop":
        return f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},setsar=1"
    if fit == "pad":
        return (f"scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos,"
                f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:black,setsar=1")
    # blur: bitta oqim ikkiga bo'linadi — fon kattalashtirilib xiralashtiriladi, ustiga asl video
    t = tag
    return (f"split=2[bgs{t}][fgs{t}];"
            f"[bgs{t}]scale={W // 4}:{H // 4}:force_original_aspect_ratio=increase,crop={W // 4}:{H // 4},"
            f"boxblur=10:2,scale={W}:{H},eq=brightness=-0.06[bg{t}];"
            f"[fgs{t}]scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos[fg{t}];"
            f"[bg{t}][fg{t}]overlay=(W-w)/2:(H-h)/2,setsar=1")


def filter_path(p: str) -> str:
    return p.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")


def ass_filter(ass_path: str) -> str:
    return f"ass='{filter_path(ass_path)}':fontsdir='{filter_path(FONTS_DIR)}'"


def fit_telegram(path: str) -> str | None:
    """50 MB dan katta bo'lsa siqadi (720p, keyin 540p); baribir katta bo'lsa None."""
    if os.path.getsize(path) <= TG_LIMIT:
        return path
    info = probe(path)
    w, h = info["width"], info["height"]
    if not w:
        return None
    base, _ = os.path.splitext(path)
    small = base + "_s.mp4"
    for short, crf in ((720, 26), (720, 30), (540, 31)):
        k = min(1.0, short / min(w, h))
        ffmpeg("-i", path, "-vf", f"scale={even(w * k)}:{even(h * k)}", "-c:v", "libx264", "-preset", "veryfast",
               "-crf", crf, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", *MP4, small)
        if os.path.getsize(small) <= TG_LIMIT:
            return small
    return None


def to_mp3(src: str, out: str, bitrate: str = "192k") -> str:
    ffmpeg("-i", src, "-vn", "-c:a", "libmp3lame", "-b:a", bitrate, out)
    return out


def load_audio(path: str, sr: int = 16000, start: float = 0.0, end: float | None = None):
    """Mono float32 numpy massiv."""
    import numpy as np

    cmd = ["ffmpeg", "-nostdin", "-v", "error"]
    if start > 0:
        cmd += ["-ss", f"{start:.3f}"]
    if end is not None:
        cmd += ["-to", f"{end:.3f}"] if start <= 0 else ["-t", f"{max(0.1, end - start):.3f}"]
    cmd += ["-i", path, "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"]
    raw = subprocess.run(cmd, check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


# ---------- vaqt oraliqlari ----------
def parse_time(s: str) -> float:
    """'75', '1:15', '1:02:03', '1:15.5' → soniya."""
    s = str(s).strip().replace(",", ".")
    if not re.fullmatch(r"\d+(?::\d{1,2}){0,2}(?:\.\d+)?", s):
        raise ValueError(f"vaqt noto‘g‘ri: {s}")
    sec = 0.0
    for part in s.split(":"):
        sec = sec * 60 + float(part)
    return sec


def parse_ranges(s: str) -> list[tuple[float, float]]:
    """'0:30-1:10, 2:05-2:40' → [(30, 70), (125, 160)]."""
    out = []
    for chunk in re.split(r"[,;\n]+", str(s)):
        chunk = chunk.strip()
        if not chunk:
            continue
        m = re.fullmatch(r"(\S+)\s*[-–—]\s*(\S+)", chunk)
        if not m:
            raise ValueError(f"oraliq noto‘g‘ri: {chunk}")
        a, b = parse_time(m.group(1)), parse_time(m.group(2))
        if b <= a:
            raise ValueError(f"oxiri boshidan keyin bo‘lsin: {chunk}")
        out.append((a, b))
    return out


def fmt(sec: float) -> str:
    sec = int(round(sec))
    h, rem = divmod(sec, 3600)
    return f"{h}:{rem // 60:02d}:{rem % 60:02d}" if h else f"{rem // 60}:{rem % 60:02d}"


# ---------- manbani yuklash ----------
def download_telegram(token: str, file_id: str, out_dir: str, name: str, tries: int = 3) -> str:
    """Tarmoq uzilsa (Connection reset va h.k.) bir necha marta qayta urinadi."""
    import requests

    for attempt in range(1, tries + 1):
        try:
            return _download_telegram(token, file_id, out_dir, name)
        except (requests.ConnectionError, requests.Timeout) as e:
            if attempt == tries:
                raise
            log.warning("Telegram'dan yuklash uzildi (%s), %d-urinish…", type(e).__name__, attempt + 1)
            time.sleep(3 * attempt)
    raise RuntimeError("unreachable")


def _download_telegram(token: str, file_id: str, out_dir: str, name: str) -> str:
    import requests

    r = requests.get(f"https://api.telegram.org/bot{token}/getFile", params={"file_id": file_id}, timeout=60).json()
    if not r.get("ok"):
        raise RuntimeError("Telegram faylni bermadi: " + str(r.get("description")))
    fp = r["result"]["file_path"]
    ext = os.path.splitext(fp)[1] or ".bin"
    if ext == ".oga":
        ext = ".ogg"
    out = os.path.join(out_dir, name + ext)
    with requests.get(f"https://api.telegram.org/file/bot{token}/{fp}", stream=True, timeout=300) as resp:
        resp.raise_for_status()
        with open(out, "wb") as f:
            for chunk in resp.iter_content(1 << 20):
                f.write(chunk)
    return out


def download_url(url: str, out_dir: str, name: str, max_duration: int, audio_only: bool = False,
                 cookies: str | None = None, max_height: int = 1080) -> tuple[str, dict]:
    """(fayl_yo'li, yt-dlp info). info'da title, duration, heatmap (YouTube) bo'lishi mumkin."""
    import yt_dlp

    if audio_only:
        fmt_sel = "ba/b"
    else:
        fmt_sel = (f"bv*[height<={max_height}][vcodec^=avc1]+ba[ext=m4a]/bv*[height<={max_height}]+ba/"
                   f"b[height<={max_height}]/b")
    opts = {"quiet": True, "noprogress": True, "format": fmt_sel, "noplaylist": True,
            "merge_output_format": "mp4", "outtmpl": os.path.join(out_dir, name + ".%(ext)s")}
    if cookies and os.path.exists(cookies):
        from .cookies import normalize
        normalize(cookies)
        opts["cookiefile"] = cookies
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
        if info.get("_type") == "playlist":
            raise RuntimeError("Bu ro‘yxat (playlist) — bitta video havolasini yuboring.")
        if (info.get("duration") or 0) > max_duration:
            raise RuntimeError(f"Video juda uzun ({fmt(info['duration'])}). Bu amal uchun ko‘pi bilan "
                               f"{max_duration // 60} daqiqa.")
        info = ydl.extract_info(url, download=True)
    files = [f for f in os.listdir(out_dir)
             if f.startswith(name + ".") and not f.endswith((".part", ".ytdl", ".json"))]
    if not files:
        raise RuntimeError("Faylni yuklab bo‘lmadi")
    path = os.path.join(out_dir, sorted(files, key=lambda f: not f.endswith((".mp4", ".m4a")))[0])
    meta = {"title": info.get("title") or "", "duration": info.get("duration") or 0,
            "uploader": info.get("uploader") or info.get("channel") or "",
            "heatmap": info.get("heatmap") or [], "artist": info.get("artist") or "", "track": info.get("track") or ""}
    return path, meta
