"""cookies.txt (Netscape format) ni tuzatish.

Telefonda nusxalaganda Tab belgilari ko'pincha probelga aylanadi — yt-dlp esa
har bir qatorda aynan 7 ta Tab bilan ajratilgan maydon kutadi. Bu modul
qatorlarni qayta Tab bilan yig'adi va bo'sh/keraksiz qatorlarni olib tashlaydi.
"""
import logging
import os

log = logging.getLogger(__name__)

_done: set[str] = set()


def _fix_line(line: str) -> str | None:
    s = line.strip().replace(" ", " ")
    if not s:
        return None
    if s.startswith("#") and not s.startswith("#HttpOnly_"):
        return s  # izoh
    parts = s.split("\t")
    if len(parts) == 7:
        return s
    parts = s.split(None, 6)  # probellar bo'yicha; 7-maydon (qiymat) butunligicha qoladi
    if len(parts) == 7 and parts[1].upper() in ("TRUE", "FALSE") and parts[3].upper() in ("TRUE", "FALSE"):
        return "\t".join(parts)
    if len(parts) == 6 and parts[1].upper() in ("TRUE", "FALSE"):
        return "\t".join(parts + [""])  # qiymati bo'sh cookie
    return None  # tanib bo'lmadi — tashlab yuboramiz


def normalize(path: str) -> int:
    """Faylni joyida tuzatadi. Yaroqli cookie qatorlari sonini qaytaradi."""
    if path in _done or not os.path.exists(path):
        return 0
    with open(path, encoding="utf-8", errors="replace") as f:
        raw = f.read().replace("\r\n", "\n").replace("\r", "\n")
    out, good = ["# Netscape HTTP Cookie File"], 0
    for line in raw.split("\n"):
        fixed = _fix_line(line)
        if fixed is None or fixed.startswith("# Netscape"):
            continue
        if not fixed.startswith("#") or fixed.startswith("#HttpOnly_"):
            good += 1
        out.append(fixed)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    _done.add(path)
    log.info("cookies.txt: %d ta yaroqli qator", good)
    return good
