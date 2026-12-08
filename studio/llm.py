"""Ixtiyoriy til modeli (LLM): Shorts uchun eng qiziq lahzalarni topish, dublyaj tarjimasi.

Kalitlardan biri repo Secrets'da bo'lsa yoqiladi (bo'lmasa bepul usullar ishlaydi):
  GEMINI_API_KEY    — Google AI Studio (bepul limiti bor); model: GEMINI_MODEL (Variables; standart gemini-3.5-flash-lite)
  ANTHROPIC_API_KEY — Claude API; model: ANTHROPIC_MODEL (Variables; standart claude-haiku-5-5)
"""
from __future__ import annotations

import json
import logging
import os
import re

import requests

from . import settings

log = logging.getLogger(__name__)

GEMINI_MODEL = settings.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
ANTHROPIC_MODEL = settings.get("ANTHROPIC_MODEL", "claude-haiku-5-5")


def provider() -> str | None:
    if os.environ.get("GEMINI_API_KEY"):
        return "gemini"
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "anthropic"
    return None


def ask(prompt: str, system: str = "", want_json: bool = True, max_tokens: int = 4000) -> str | None:
    p = provider()
    try:
        if p == "gemini":
            body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}]}
            if system:
                body["systemInstruction"] = {"parts": [{"text": system}]}
            if want_json:
                body["generationConfig"] = {"responseMimeType": "application/json"}
            r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent",
                              headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]}, json=body, timeout=180)
            r.raise_for_status()
            parts = r.json()["candidates"][0]["content"]["parts"]
            return "".join(x.get("text", "") for x in parts if not x.get("thought"))
        if p == "anthropic":
            r = requests.post("https://api.anthropic.com/v1/messages", timeout=180, headers={
                "x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01",
                "content-type": "application/json"},
                json={"model": ANTHROPIC_MODEL, "max_tokens": max_tokens, "system": system or "You are helpful.",
                      "messages": [{"role": "user", "content": prompt}]})
            r.raise_for_status()
            return "".join(b.get("text", "") for b in r.json().get("content", []) if b.get("type") == "text")
    except Exception as e:  # noqa: BLE001 — LLM ixtiyoriy, xatoda bepul usulga qaytamiz
        log.warning("LLM (%s) xatosi: %s", p, str(e)[:300])
    return None


def ask_json(prompt: str, system: str = ""):
    text = ask(prompt, system, want_json=True)
    if not text:
        return None
    m = re.search(r"(\{.*\}|\[.*\])", text, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except ValueError:
        log.warning("LLM JSON emas: %s", text[:200])
        return None


def translate(lines: list[str], target: str) -> list[str] | None:
    """Gaplar ro'yxatini tarjima qiladi (tartib va soni saqlanadi). LLM bo'lmasa None."""
    if not provider() or not lines:
        return None
    names = {"uz": "Uzbek (Latin script)", "ru": "Russian", "en": "English"}
    prompt = (f"Translate each item of this JSON array into {names.get(target, target)} for a video voice-over dub. "
              "Keep it natural and spoken, about the same length as the original so it fits the same time. "
              'Return JSON: {"items": [...]} with exactly the same number of items in the same order.\n\n'
              + json.dumps(lines, ensure_ascii=False))
    data = ask_json(prompt, "You are a professional audiovisual translator.")
    items = (data or {}).get("items") if isinstance(data, dict) else None
    if isinstance(items, list) and len(items) == len(lines):
        return [str(x) for x in items]
    return None
