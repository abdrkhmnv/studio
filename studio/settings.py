"""Sozlamalar: avval muhit o'zgaruvchisi (Secrets), keyin repo Variables (workflow VARS_JSON qilib beradi).

Masalan modelni almashtirish: repo → Settings → Secrets and variables → Actions → Variables →
FAL_MODEL_T2V_KLING = kling/v4/text-to-video
"""
from __future__ import annotations

import json
import os

_vars: dict | None = None


def get(name: str, default: str | None = None) -> str | None:
    global _vars
    v = os.environ.get(name)
    if v:
        return v
    if _vars is None:
        try:
            _vars = json.loads(os.environ.get("VARS_JSON") or "{}") or {}
        except ValueError:
            _vars = {}
    return _vars.get(name) or default
