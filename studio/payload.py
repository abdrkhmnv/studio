"""Botdan kelgan topshiriq ma'lumotlari (faqat standart kutubxona — kutubxonalar o'rnatilmasdan oldin ham ishlaydi).

Ma'lumot env orqali emas, GitHub hodisa faylidan (GITHUB_EVENT_PATH → client_payload) o'qiladi:
ochiq repoda Actions loglaridagi `env:` blokida prompt, matn va havolalaringiz ko'rinmasligi uchun.
Lokal sinovda JOB_* muhit o'zgaruvchilari ham ishlaydi.
"""
from __future__ import annotations

import json
import os

FIELDS = {"tool": "JOB_TOOL", "op": "JOB_OP", "key": "JOB_KEY", "inputs": "JOB_INPUTS", "params": "JOB_PARAMS",
          "chat_id": "JOB_CHAT", "status_id": "JOB_STATUS_ID", "reply_to": "JOB_REPLY_TO"}


def load(env: dict | None = None) -> dict:
    """JOB_* kalitli lug'at (qiymatlar matn)."""
    env = dict(os.environ if env is None else env)
    out = {v: env[v] for v in FIELDS.values() if env.get(v)}
    path = env.get("GITHUB_EVENT_PATH")
    if not out.get("JOB_TOOL") and path and os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            cp = (json.load(f) or {}).get("client_payload") or {}
        for k, name in FIELDS.items():
            if cp.get(k) not in (None, ""):
                v = cp[k]
                out[name] = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else str(v)
    return out
