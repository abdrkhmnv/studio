"""Workflow'ning oddiy holat xabarlari (faqat standart kutubxona).

python3 -m studio.notify started  — "Server ishga tushdi" (holat xabari tahrirlanadi)
python3 -m studio.notify failed   — kutilmagan xato va Actions havolasi
"""
from __future__ import annotations

import json
import os
import sys
import urllib.parse
import urllib.request

from .payload import load


def call(method: str, data: dict):
    token = os.environ.get("TG_BOT_TOKEN", "")
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/{method}",
                                 data=urllib.parse.urlencode(data).encode())
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.load(r)
    except Exception as e:  # noqa: BLE001 — xabar yuborilmasa ham workflow davom etadi
        print(f"telegram {method}: {type(e).__name__}")
        return {}


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else "started"
    p = load()
    chat = p.get("JOB_CHAT")
    if not chat or not os.environ.get("TG_BOT_TOKEN"):
        print("::error::TG_BOT_TOKEN secret yoki chat yo'q")
        sys.exit(1 if what == "started" else 0)
    if what == "started":
        if p.get("JOB_STATUS_ID"):
            call("editMessageText", {"chat_id": chat, "message_id": p["JOB_STATUS_ID"],
                                     "text": "⚙️ Server ishga tushdi, tayyorlanmoqda…"})
    else:
        url = f"{os.environ.get('GITHUB_SERVER_URL')}/{os.environ.get('GITHUB_REPOSITORY')}/actions/runs/" \
              f"{os.environ.get('GITHUB_RUN_ID')}"
        call("sendMessage", {"chat_id": chat, "text": f"❌ Server xatosi. Batafsil: {url}"})


if __name__ == "__main__":
    main()
