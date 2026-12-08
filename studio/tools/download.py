"""📥 Yuklab olish: havola → video yoki MP3 (yt-dlp: YouTube, Instagram, TikTok, X, Facebook va boshqalar)."""
from __future__ import annotations

import html

from .. import media

MAX_DURATION = 3 * 3600


def run(ctx):
    audio = ctx.p("fmt", "video") == "audio"
    path = ctx.get("src", audio_only=audio, max_duration=MAX_DURATION)
    meta = ctx.meta.get("src", {})
    title = meta.get("title") or ""
    cap = f"🎬 {html.escape(title[:200])}" if title else ""
    if audio:
        ctx.tg.status("🎵 MP3 tayyorlanmoqda…")
        mp3 = media.to_mp3(path, ctx.path("audio.mp3"))
        ctx.deliver_audio(mp3, cap, title=meta.get("track") or title[:60], performer=meta.get("artist") or meta.get("uploader", ""))
    else:
        info = media.probe(path)
        if not info["has_video"]:
            raise ValueError("Havolada video topilmadi")
        out = path
        if not path.endswith(".mp4"):           # webm/mkv → mp4 (Telegram'da o'ynashi uchun)
            ctx.tg.status("🔄 MP4 ga o‘girilmoqda…")
            out = ctx.path("video.mp4")
            media.ffmpeg("-i", path, *media.VENC, *media.AENC, *media.MP4, out)
        ctx.deliver_video(out, cap)
    ctx.done()
