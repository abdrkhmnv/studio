"""Topshiriq uchun qaysi kutubxonalar kerak — workflow faqat shularni o'rnatadi (tezroq ishga tushadi).

python -m studio.needs  →  "whisper demucs" kabi guruhlar (asbob va amal hodisa faylidan olinadi).
Guruh = requirements/<guruh>.txt; demucs alohida (torch CPU) o'rnatiladi.
"""
from __future__ import annotations

NEEDS = {
    ("download", ""): [],
    ("subtitle", ""): ["whisper"],
    ("shorts", ""): ["whisper"],
    ("lyric", ""): ["whisper", "demucs"],
    ("edit", ""): [],
    ("voice", "tts"): ["tts"],
    ("voice", "transcript"): ["whisper"],
    ("voice", "denoise"): [],
    ("voice", "separate"): ["demucs"],
    ("voice", "dub"): ["whisper", "demucs", "tts", "translate"],
    ("ai", "rembg"): ["rembg"],
    ("ai", "t2i"): ["fal"],
    ("ai", "t2v"): ["fal"],
    ("ai", "i2v"): ["fal"],
    ("ai", "music"): ["fal"],
    ("ai", "upscale"): ["fal"],
}


def groups(tool: str, op: str) -> list[str]:
    return NEEDS.get((tool, op), NEEDS.get((tool, ""), []))


if __name__ == "__main__":
    from .payload import load
    p = load()
    print(" ".join(groups(p.get("JOB_TOOL", ""), p.get("JOB_OP", ""))))
