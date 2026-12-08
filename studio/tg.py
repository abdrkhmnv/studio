"""Bot API bilan ishlash (GitHub Actions ichidan): holat xabari va natijalarni yuborish."""
from __future__ import annotations

import json
import logging
import os
import time

import requests

log = logging.getLogger(__name__)

TG_LIMIT = 49 * 1024 * 1024          # bot API orqali yuborish chegarasi (~50 MB)


class Telegram:
    def __init__(self, token: str, chat_id: int, status_id: int = 0, reply_to: int = 0):
        self.base = f"https://api.telegram.org/bot{token}/"
        self.chat_id = chat_id
        self.status_id = status_id
        self.reply_to = reply_to
        self._last_status = ""
        self._last_status_ts = 0.0

    # ---------- past daraja ----------
    def call(self, method: str, data: dict, files=None, timeout=120, tries: int = 3) -> dict:
        for attempt in range(1, tries + 1):
            try:
                r = requests.post(self.base + method, data=data, files=files, timeout=timeout)
            except (requests.ConnectionError, requests.Timeout) as e:
                if attempt == tries or files:     # fayl oqimi o'qib bo'lingan — qayta yuborib bo'lmaydi
                    log.warning("Telegram %s: %s", method, e)
                    return {"ok": False, "description": str(e)}
                time.sleep(2 * attempt)
                continue
            try:
                body = r.json()
            except ValueError:
                body = {"ok": False, "description": r.text[:200]}
            if not body.get("ok"):
                retry = (body.get("parameters") or {}).get("retry_after")
                if retry and attempt < tries and not files:
                    time.sleep(min(int(retry), 30))
                    continue
                log.warning("Telegram %s: %s", method, body.get("description"))
            return body
        return {"ok": False}

    def _reply(self) -> dict:
        if not self.reply_to:
            return {}
        return {"reply_parameters": json.dumps({"message_id": self.reply_to, "allow_sending_without_reply": True})}

    # ---------- holat ----------
    def status(self, text: str, force: bool = False):
        """Holat xabarini tahrirlaydi. Juda tez-tez chaqirilsa (progress) — 3 soniyada bir marta."""
        if text == self._last_status:
            return
        if not force and time.time() - self._last_status_ts < 3 and text.endswith("%"):
            return
        self._last_status, self._last_status_ts = text, time.time()
        if self.status_id:
            res = self.call("editMessageText", {"chat_id": self.chat_id, "message_id": self.status_id,
                                                "text": text, "parse_mode": "HTML"})
            if res.get("ok") or "not modified" in str(res.get("description", "")):
                return
        res = self.call("sendMessage", {"chat_id": self.chat_id, "text": text, "parse_mode": "HTML", **self._reply()})
        if res.get("ok"):
            self.status_id = res["result"]["message_id"]

    def send_text(self, text: str, buttons: list[list[dict]] | None = None) -> dict:
        data = {"chat_id": self.chat_id, "text": text[:4096], "parse_mode": "HTML",
                "link_preview_options": json.dumps({"is_disabled": True})}
        if buttons:
            data["reply_markup"] = json.dumps({"inline_keyboard": buttons})
        return self.call("sendMessage", data)

    # ---------- fayllar ----------
    def _send_file(self, method: str, field: str, path: str, caption: str = "", mime: str = "application/octet-stream",
                   extra: dict | None = None) -> bool:
        if os.path.getsize(path) > TG_LIMIT:
            log.warning("%s: fayl 50 MB dan katta (%d)", method, os.path.getsize(path))
            return False
        data = {"chat_id": self.chat_id, "caption": caption[:1024], "parse_mode": "HTML", **self._reply(),
                **(extra or {})}
        with open(path, "rb") as f:
            res = self.call(method, data, files={field: (os.path.basename(path), f, mime)}, timeout=900)
        return bool(res.get("ok"))

    def send_video(self, path: str, caption: str = "", width: int = 0, height: int = 0, duration: int = 0) -> bool:
        extra = {"supports_streaming": "true"}
        if width and height:
            extra.update(width=width, height=height, duration=duration)
        return self._send_file("sendVideo", "video", path, caption, "video/mp4", extra)

    def send_audio(self, path: str, caption: str = "", title: str = "", performer: str = "") -> bool:
        extra = {k: v for k, v in (("title", title), ("performer", performer)) if v}
        return self._send_file("sendAudio", "audio", path, caption, "audio/mpeg", extra)

    def send_photo(self, path: str, caption: str = "") -> bool:
        return self._send_file("sendPhoto", "photo", path, caption, "image/jpeg")

    def send_document(self, path: str, caption: str = "") -> bool:
        return self._send_file("sendDocument", "document", path, caption)

    def send_animation(self, path: str, caption: str = "") -> bool:
        return self._send_file("sendAnimation", "animation", path, caption, "image/gif")

    def send_album(self, photos: list[tuple[str, str]]) -> bool:
        """photos: [(yo'l, izoh)] — ko'pi bilan 10 ta."""
        media, files, handles = [], {}, []
        try:
            for i, (path, caption) in enumerate(photos[:10]):
                name = f"p{i}"
                media.append({"type": "photo", "media": f"attach://{name}", "caption": caption})
                fh = open(path, "rb")
                handles.append(fh)
                files[name] = (os.path.basename(path), fh, "image/jpeg")
            res = self.call("sendMediaGroup", {"chat_id": self.chat_id, "media": json.dumps(media), **self._reply()},
                            files=files, timeout=300)
        finally:
            for fh in handles:
                fh.close()
        return bool(res.get("ok"))
