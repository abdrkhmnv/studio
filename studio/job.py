"""GitHub Actions ichida ishlaydi: botdan kelgan topshiriqni bajaradi.

Topshiriq GitHub hodisa faylidan o'qiladi (studio/payload.py); lokal sinovda — muhit o'zgaruvchilari:
  TG_BOT_TOKEN
  JOB_TOOL    — download | subtitle | shorts | edit | voice | ai | lyric
  JOB_OP      — asbob ichidagi amal (masalan edit: trim, merge…)
  JOB_KEY     — "<sessiya_id>-<tasodifiy>" (kesh kaliti)
  JOB_INPUTS  — JSON: {"src": [{"kind": "tg"|"url", "src": "...", "type": "video"|"audio"|"photo"|"url"}], ...}
  JOB_PARAMS  — JSON: {"range": "15-45", ...}
  JOB_CHAT, JOB_STATUS_ID, JOB_REPLY_TO
"""
from __future__ import annotations

import html
import json
import logging
import os
import re
import shutil
import sys
import tempfile
import traceback

from . import media
from .tg import Telegram

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger("studio")

CACHE_DIR = "cache"
COOKIES = "cookies.txt"
DEFAULT_MAX_DURATION = 20 * 60


class UserError(Exception):
    """Foydalanuvchiga to'g'ridan-to'g'ri ko'rsatiladigan xato (HTML)."""


def friendly(err: Exception) -> str:
    m = str(err)
    if isinstance(err, UserError):
        return m
    if "Sign in to confirm" in m or "not a bot" in m:
        return "YouTube serverni to‘sib qo‘ydi — repo Secrets’ga <code>YT_COOKIES</code> qo‘shing (README)."
    if "file is too big" in m.lower():
        return "Fayl 20 MB dan katta — Telegram botga bundan kattasini bermaydi. Havola yuboring yoki siqib yuboring."
    if "Unsupported URL" in m:
        return "Bu havoladan video olib bo‘lmadi (sayt qo‘llanmaydi)."
    if "Private video" in m or "login required" in m.lower():
        return "Video yopiq yoki kirish talab qiladi."
    return "Kutilmagan xato: <code>" + html.escape(m[-300:]) + "</code>"


class Ctx:
    def __init__(self, env: dict):
        self.token = env["TG_BOT_TOKEN"]
        self.tool = env.get("JOB_TOOL", "")
        self.op = env.get("JOB_OP", "") or ""
        self.key = env.get("JOB_KEY", "")
        if not re.fullmatch(r"\d{1,12}-[A-Za-z0-9]{6,32}", self.key):
            raise ValueError("JOB_KEY noto‘g‘ri")
        self.sid = int(self.key.split("-")[0])
        self.inputs: dict = json.loads(env.get("JOB_INPUTS") or "{}")
        self.params: dict = json.loads(env.get("JOB_PARAMS") or "{}")
        if not isinstance(self.inputs, dict) or not isinstance(self.params, dict):
            raise ValueError("JOB_INPUTS / JOB_PARAMS noto‘g‘ri")
        self.tg = Telegram(self.token, int(env["JOB_CHAT"]), int(env.get("JOB_STATUS_ID") or 0),
                           int(env.get("JOB_REPLY_TO") or 0))
        self.work = tempfile.mkdtemp(prefix="studio_")
        self.meta: dict[str, dict] = {}
        self._paths: dict[str, str] = {}
        os.makedirs(CACHE_DIR, exist_ok=True)

    # ---------- parametrlar ----------
    def p(self, name: str, default=None):
        v = self.params.get(name)
        return default if v in (None, "") else v

    def pint(self, name: str, default: int) -> int:
        try:
            return int(float(self.p(name, default)))
        except (TypeError, ValueError):
            return default

    def pfloat(self, name: str, default: float) -> float:
        try:
            return float(self.p(name, default))
        except (TypeError, ValueError):
            return default

    def path(self, name: str) -> str:
        return os.path.join(self.work, name)

    # ---------- kirish fayllari ----------
    def items(self, name: str) -> list[dict]:
        v = self.inputs.get(name) or []
        return v if isinstance(v, list) else [v]

    def has(self, name: str) -> bool:
        return bool(self.items(name))

    def get(self, name: str = "src", i: int = 0, audio_only: bool = False,
            max_duration: int = DEFAULT_MAX_DURATION, quiet: bool = False) -> str:
        """Kirish faylini yuklab, yo'lini qaytaradi (bir marta yuklanadi)."""
        k = f"{name}:{i}:{int(audio_only)}"
        if k in self._paths:
            return self._paths[k]
        items = self.items(name)
        if i >= len(items):
            raise UserError("Kerakli fayl yuborilmagan.")
        item = items[i]
        kind, src = item.get("kind"), str(item.get("src", ""))
        fname = f"{name}{i}"
        if not quiet:
            what = {"photo": "Rasm", "audio": "Audio"}.get(item.get("type"), "Fayl")
            self.tg.status(f"⬇️ {what} yuklanmoqda…" if len(items) == 1 else f"⬇️ Fayllar yuklanmoqda ({i + 1}/{len(items)})…")
        if kind == "tg":
            if not re.fullmatch(r"[\w\-]{10,300}", src):
                raise ValueError("file_id noto‘g‘ri")
            path = media.download_telegram(self.token, src, self.work, fname)
            if item.get("type") in ("video", "audio") and not media.is_image(path):
                d = media.probe(path)["duration"]
                if d > max_duration + 5:
                    raise UserError(f"Fayl juda uzun ({media.fmt(d)}). Bu amal uchun ko‘pi bilan "
                                    f"{max_duration // 60} daqiqa.")
        elif kind == "url":
            if not re.fullmatch(r"https?://\S{4,500}", src):
                raise ValueError("havola noto‘g‘ri")
            path, meta = media.download_url(src, self.work, fname, max_duration, audio_only=audio_only,
                                            cookies=COOKIES)
            self.meta[name] = meta
        else:
            raise ValueError("noma’lum manba turi")
        self._paths[k] = path
        return path

    def get_all(self, name: str, **kw) -> list[str]:
        return [self.get(name, i, **kw) for i in range(len(self.items(name)))]

    # ---------- nutq (keshlanadi) ----------
    def words(self, path: str, lang: str | None, start: float = 0.0, end: float | None = None,
              music: bool = False, tag: str = "", model: str | None = None) -> tuple[list[dict], str]:
        cache = os.path.join(CACHE_DIR, f"{self.key}-{tag or 'full'}-{int(start)}-{int(end or 0)}.json")
        if os.path.exists(cache):
            with open(cache, encoding="utf-8") as f:
                d = json.load(f)
            return d["words"], d.get("lang", "")
        from .transcribe import transcribe
        words, got = transcribe(path, lang, start, end, music=music, model=model)
        with open(cache, "w", encoding="utf-8") as f:
            json.dump({"words": words, "lang": got}, f, ensure_ascii=False)
        return words, got

    # ---------- natijani yuborish ----------
    def deliver_video(self, path: str, caption: str = "") -> bool:
        final = media.fit_telegram(path)
        if not final:
            raise UserError("Tayyor video 50 MB dan katta — Telegram orqali yuborib bo‘lmaydi. "
                            "Qisqaroq qism tanlang yoki avval «Siqish»dan foydalaning.")
        fi = media.probe(final)
        self.tg.status("📤 Yuborilmoqda…")
        ok = self.tg.send_video(final, caption, fi["width"], fi["height"], int(round(fi["duration"])))
        if not ok:
            ok = self.tg.send_document(final, caption)
        if not ok:
            raise UserError("Videoni yuborib bo‘lmadi.")
        return ok

    def deliver_audio(self, path: str, caption: str = "", title: str = "", performer: str = "") -> bool:
        if not path.endswith(".mp3"):
            path = media.to_mp3(path, os.path.splitext(path)[0] + "_.mp3")
        if os.path.getsize(path) > media.TG_LIMIT:
            path = media.to_mp3(path, os.path.splitext(path)[0] + "_s.mp3", "96k")
        ok = self.tg.send_audio(path, caption, title, performer)
        if not ok:
            raise UserError("Audioni yuborib bo‘lmadi (50 MB dan katta bo‘lishi mumkin).")
        return ok

    def done(self, text: str = "✅ Tayyor!"):
        self.tg.status(text, force=True)

    def cleanup(self):
        shutil.rmtree(self.work, ignore_errors=True)


def main():
    from .payload import load
    env = {**os.environ, **load()}
    if not env.get("TG_BOT_TOKEN") or not env.get("JOB_CHAT"):
        sys.exit("TG_BOT_TOKEN va JOB_CHAT kerak")
    try:
        ctx = Ctx(env)
        from .tools import TOOLS
        run = TOOLS.get(ctx.tool)
        if not run:
            raise ValueError(f"noma’lum asbob: {ctx.tool}")
    except Exception as e:  # noqa: BLE001
        Telegram(env["TG_BOT_TOKEN"], int(env["JOB_CHAT"]), int(env.get("JOB_STATUS_ID") or 0)).status(
            "❌ Topshiriq ma’lumotlari noto‘g‘ri: " + html.escape(str(e)))
        sys.exit(1)
    try:
        run(ctx)
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        ctx.tg.status("❌ " + friendly(e), force=True)
        sys.exit(0 if isinstance(e, UserError) else 1)
    finally:
        ctx.cleanup()


if __name__ == "__main__":
    main()
