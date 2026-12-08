"""So'zlar (Whisper) + dizayn → ASS subtitr fayli (libass/ffmpeg uchun)."""
from __future__ import annotations

from .styles import Style

PAUSE = 0.6
_END = (".", "?", "!", "…", ",", ";", ":")


# ---------- yordamchilar ----------
def _ass_color(hex_rgb: str, alpha: int = 0) -> str:
    h = hex_rgb.lstrip("#")
    r, g, b = h[0:2], h[2:4], h[4:6]
    return f"&H{alpha:02X}{b}{g}{r}".upper()


def _ts(t: float) -> str:
    t = max(0.0, t)
    cs = int(round(t * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _esc(text: str) -> str:
    return text.replace("\\", "/").replace("{", "(").replace("}", ")").replace("\n", " ")


def _upper(text: str) -> str:
    # o‘/g‘ dagi belgi o'zgarmaydi; i → I (turkcha İ emas)
    return text.upper()


# ---------- iboralarga bo'lish ----------
def chunk_words(words: list[dict], style: Style) -> list[list[dict]]:
    chunks, cur = [], []
    for i, w in enumerate(words):
        if cur:
            gap = w["start"] - cur[-1]["end"]
            text_len = sum(len(x["text"]) + 1 for x in cur) + len(w["text"])
            prev_end = cur[-1]["text"].rstrip("\"'»”)").endswith(_END) or cur[-1].get("seg_end")
            if len(cur) >= style.max_words or text_len > style.max_chars or gap > PAUSE or \
                    (prev_end and len(cur) >= max(1, style.max_words // 2)):
                chunks.append(cur)
                cur = []
        cur.append(w)
    if cur:
        chunks.append(cur)
    return chunks


def _timings(chunks: list[list[dict]], hold: float = 0.4) -> list[tuple[float, float]]:
    out = []
    for i, c in enumerate(chunks):
        start = c[0]["start"]
        end = c[-1]["end"] + hold
        if i + 1 < len(chunks):
            end = min(end, chunks[i + 1][0]["start"])
        out.append((start, max(end, c[-1]["end"])))
    return out


# ---------- fayl ----------
def header(style: Style, width: int, height: int) -> str:
    u = 0.07 * min(width, height)
    vertical = height > width
    if style.top:
        margin_v = int(height * (0.12 if vertical else 0.08))
    elif style.low:
        margin_v = int(height * (0.17 if vertical else 0.05))
    else:
        margin_v = int(height * (0.27 if vertical else 0.08))
    margin_lr = int(width * 0.06)
    fs = round(u * style.size)
    bord = round(u * (style.box_pad if style.box else style.outline), 1)
    shad = round(u * style.shadow, 1)
    border_style = 3 if style.box else 1
    outline_col = _ass_color(style.box_color, style.box_alpha) if style.box else _ass_color(style.outline_color)
    back = _ass_color(style.shadow_color, style.shadow_alpha)
    bold = -1 if style.bold else 0
    align = 8 if style.top else 2
    main = (f"Style: Main,{style.font},{fs},{_ass_color(style.color)},{_ass_color(style.active_color)},"
            f"{outline_col},{back},{bold},0,0,0,100,100,0,0,{border_style},{bord},{shad},{align},"
            f"{margin_lr},{margin_lr},{margin_v},1")
    extra = ""
    if style.mode == "lyric":
        # yumshoq soya — alohida qatlam: matnning o'zi xiralashib chiqishi uchun kontur ishlatilmaydi
        extra += (f"\nStyle: Shade,{style.font},{fs},&H00000000,&H00000000,&HFF000000,&HFF000000,"
                  f"{bold},0,0,0,100,100,0,0,1,0,0,{align},"
                  f"{margin_lr},{margin_lr},{margin_v + (1 if style.top else -1) * max(1, round(u * 0.04))},1")
    if style.mode == "popbox":
        pad = round(u * 0.14, 1)
        extra += (f"\nStyle: Box,{style.font},{fs},&HFF000000,&HFF000000,"
                  f"{_ass_color(style.active_color)},&HFF000000,0,0,0,0,100,100,0,0,3,{pad},0,{align},"
                  f"{margin_lr},{margin_lr},{margin_v},1")
    if style.glow:
        extra += (f"\nStyle: Glow,{style.font},{fs},&HFF000000,&HFF000000,"
                  f"{_ass_color(style.glow, 0x30)},&HFF000000,0,0,0,0,100,100,0,0,1,{round(u * 0.22, 1)},0,{align},"
                  f"{margin_lr},{margin_lr},{margin_v},1")
    return f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
{main}{extra}

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def _word_text(w: dict, style: Style) -> str:
    t = _esc(w["text"])
    return _upper(t) if style.upper else t


def _line(chunk: list[dict], style: Style, active: int | None, layer: str = "main") -> str:
    """Iborani ASS matniga aylantiradi; active — aytilayotgan so'z indeksi."""
    parts = []
    for i, w in enumerate(chunk):
        t = _word_text(w, style)
        is_act = active is not None and i == active
        scale = style.active_scale if is_act and style.active_scale != 100 else None
        sc_on = f"\\fscx{scale}\\fscy{scale}" if scale else ""
        sc_off = "\\fscx100\\fscy100" if scale else ""
        if layer == "box":
            # faqat aytilayotgan so'z ostida quti ko'rinadi
            a = "\\3a&H00&" if is_act else "\\3a&HFF&"
            parts.append(f"{{{a}{sc_on}}}{t}{{\\3a&HFF&{sc_off}}}")
        elif style.mode == "color" and is_act:
            parts.append(f"{{\\c{_ass_color(style.active_color)}{sc_on}}}{t}{{\\c{_ass_color(style.color)}{sc_off}}}")
        elif style.mode == "dim" and active is not None and not is_act:
            parts.append(f"{{\\1a&H{style.dim_alpha:02X}&}}{t}{{\\1a&H00&}}")
        elif style.mode == "popbox" and is_act:
            parts.append(f"{{{sc_on}\\bord0}}{t}{{{sc_off}\\r}}")
        else:
            parts.append(f"{{{sc_on}}}{t}{{{sc_off}}}" if sc_on else t)
    return " ".join(parts)


# ---------- "Lirik" dizayni ----------
LYRIC_IN = 220                     # ms — so'z xiralikdan chiqish vaqti
LYRIC_OUT = 260                    # ms — ibora xiralashib yo'qolishi
LYRIC_ADLIB_ALPHA = 0x60           # (E-e-e) kabi qavsdagi qo'shimchalar xiraroq
LYRIC_SHADE_ALPHA = 0x80


# rangga bo'yalmaydigan yordamchi so'zlar (uz/ru/en)
_STOP = set("""
agar ammo bilan biroq chunki endi faqat hali hamma hech juda keyin kerak lekin mana menga meni nima
qanday qachon sening seni shunday shuning uchun yana yoki emas ham
если когда чтобы этот эта это эти тебя меня тебе мне тоже очень только потому просто будет было была
были себя свой своя твой твоя мой моя наш ваш даже вот всё все всех может где там тут как
with that this from have your what when they there about would could should been into just
""".split())


def _bare(text: str) -> str:
    return "".join(ch for ch in text if ch.isalnum() or ch in "‘’'ʻʼ-")


def lyric_accents(chunk: list[dict]) -> set[int]:
    """Iboradagi 1–2 ta kalit so'z: eng uzun so'zlar (birinchi so'z va qavsdagilar hisobga olinmaydi)."""
    cand = []
    for i, w in enumerate(chunk):
        b = _bare(w["text"])
        if i == 0 or len(b) < 3 or b.lower() in _STOP or "(" in w["text"] or ")" in w["text"]:
            continue
        cand.append((len(b), i))
    if not cand:
        return set()
    cand.sort(key=lambda x: (-x[0], -x[1]))
    picked = {cand[0][1]}
    if len(chunk) >= 5:
        for _, i in cand[1:]:
            if all(abs(i - j) > 1 for j in picked):
                picked.add(i)
                break
    return picked


# Inter Display Bold harf kengliklari (em ulushida, shriftdan o'lchangan o'rtacha qiymatlar)
_NARROW = set("iljtfrI.,:;!'‘’ʻʼ()-|")
_WIDE = set("mwшщжмюыфMWШЩЖМЮЫФ")
_LIBASS_K = 0.83                   # libass'da Fontsize → em nisbati


def _em(text: str) -> float:
    w = 0.0
    for ch in text:
        if ch == " ":
            w += 0.214
        elif ch in _NARROW:
            w += 0.29
        elif ch in _WIDE:
            w += 0.88
        elif ch.isdigit():
            w += 0.59
        elif "a" <= ch.lower() <= "z":
            w += 0.68 if ch.isupper() else 0.53
        else:                          # kirill va boshqalar
            w += 0.73 if ch.isupper() else 0.61
    return w


def _lyric_widths(chunk: list[dict], style: Style, short: int) -> tuple[list[float], float]:
    fs = 0.07 * short * style.size * _LIBASS_K
    adl = _adlibs(chunk)
    return [_em(w["text"]) * fs * (0.7 if i in adl else 1) for i, w in enumerate(chunk)], 0.214 * fs


def lyric_scale(chunk: list[dict], style: Style, width: int, short: int) -> int:
    """Bitta so'z ham qatorga sig'masa — butun iborani kichraytirish foizi (100 = o'zgarmaydi)."""
    ws, _ = _lyric_widths(chunk, style, short)
    avail = width * 0.86
    longest = max(ws, default=0)
    return 100 if longest <= avail else max(40, int(100 * avail / longest))


def lyric_breaks(chunk: list[dict], style: Style, width: int, short: int) -> set[int]:
    """Qaysi so'zlardan keyin yangi qator: yuqori qator kengroq (videodagi kabi).
    libass o'zi pastki qatorni kengroq qiladi, shuning uchun qatorlar qo'lda bo'linadi."""
    if len(chunk) < 2:
        return set()
    k = lyric_scale(chunk, style, width, short) / 100
    ws, sp = _lyric_widths(chunk, style, short)
    ws, sp = [x * k for x in ws], sp * k
    avail = width * 0.86
    total = sum(ws) + sp * (len(ws) - 1)
    if total <= avail:
        return set()

    def span(i, j):                    # i..j-1 so'zlar kengligi
        return sum(ws[i:j]) + sp * (j - i - 1)

    n = int(-(-total // avail))
    if n == 2:
        best = None
        for j in range(1, len(ws)):
            top, bot = span(0, j), span(j, len(ws))
            fits = top <= avail and bot <= avail
            # birinchi navbatda sig'adigan, keyin yuqorisi kengroq, keyin eng teng bo'lingan variant
            key = (not fits, top < bot, abs(top - bot))
            if best is None or key < best[0]:
                best = (key, j - 1)
        return {best[1]}
    breaks, start, target = set(), 0, total / n
    for i in range(len(ws) - 1):
        cur = span(start, i + 1)
        if len(breaks) < n - 1 and (cur >= target or span(start, i + 2) > avail):
            breaks.add(i)
            start = i + 1
    return breaks


def _adlibs(chunk: list[dict]) -> set[int]:
    out, inside = set(), False
    for i, w in enumerate(chunk):
        t = w["text"]
        if t.startswith("("):
            inside = True
        if inside:
            out.add(i)
        if t.endswith(")"):
            inside = False
    return out


def _lyric_line(chunk: list[dict], style: Style, color: str, short: int, shade: bool,
                appear: list[tuple[int, int] | None], exit_ms: tuple[int, int] | None,
                breaks: set[int] = frozenset(), scale: int = 100) -> str:
    """appear[i] — (boshi, oxiri) ms: so'z shu oraliqda xiralikdan chiqadi;
    None — so'z kadrda allaqachon ko'rinib turibdi (namuna uchun); 'hidden' uchun (-1, -1)."""
    u = 0.07 * short
    blur = round(u * 0.14, 1)
    shade_blur = round(u * 0.16, 1)
    acc, adl = lyric_accents(chunk), _adlibs(chunk)
    parts = []
    sc_adl = max(1, round(scale * 0.7))
    for i, w in enumerate(chunk):
        t = _word_text(w, style)
        tags = ""
        if i in adl:
            tags += f"\\fscx{sc_adl}\\fscy{sc_adl}"
        elif i == 0 and scale != 100:
            tags += f"\\fscx{scale}\\fscy{scale}"
        if shade:
            on = f"\\1a&H{LYRIC_SHADE_ALPHA if i not in adl else 0xC0:02X}&"
            off = "\\1a&HFF&"
            tags += f"\\blur{shade_blur}"
            a = appear[i]
            if a is None:
                tags += on
            elif a == (-1, -1):
                tags += off
            else:
                tags += f"{off}\\t({a[0]},{a[1]},{on})"
            if exit_ms:
                tags += f"\\t({exit_ms[0]},{exit_ms[1]},{off})"
        else:
            col = color if i in acc else style.color
            vis = f"\\alpha&H{LYRIC_ADLIB_ALPHA if i in adl else 0:02X}&"
            tags += f"\\1c{_ass_color(col)}"
            a = appear[i]
            if a is None:
                tags += f"{vis}\\blur0"
            elif a == (-1, -1):
                tags += "\\alpha&HFF&"
            elif a[0] == a[1]:                       # namuna: yarim chiqqan so'z
                tags += f"\\alpha&H90&\\blur{blur}"
            else:
                tags += f"\\alpha&HFF&\\blur{blur}\\t({a[0]},{a[1]},{vis}\\blur0)"
            if exit_ms:
                tags += f"\\t({exit_ms[0]},{exit_ms[1]},\\alpha&HFF&\\blur{blur})"
        parts.append(f"{{{tags}}}{t}" + (f"{{\\fscx{scale}\\fscy{scale}}}" if i in adl else ""))
        if i < len(chunk) - 1:
            parts.append("\\N" if i in breaks else " ")
    return "".join(parts)


def _lyric_events(chunks: list[list[dict]], times: list[tuple[float, float]], style: Style,
                  width: int, height: int) -> list[str]:
    short = min(width, height)
    lines = []
    palette = style.accents or (style.active_color,)
    for ci, (chunk, (c_start, c_end)) in enumerate(zip(chunks, times)):
        color = palette[(ci // 2) % len(palette)]
        dur = int(round((c_end - c_start) * 1000))
        appear = []
        for w in chunk:
            a0 = max(0, int(round((w["start"] - c_start) * 1000)))
            a0 = min(a0, max(0, dur - LYRIC_OUT - LYRIC_IN))
            appear.append((a0, a0 + LYRIC_IN))
        last_in = appear[-1][1] if appear else 0
        exit_ms = (max(last_in, dur - LYRIC_OUT), dur) if dur - LYRIC_OUT > 0 else None
        brk, sc = lyric_breaks(chunk, style, width, short), lyric_scale(chunk, style, width, short)
        for layer, shade in ((0, True), (1, False)):
            name = "Shade" if shade else "Main"
            text = _lyric_line(chunk, style, color, short, shade, appear, exit_ms, brk, sc)
            lines.append(f"Dialogue: {layer},{_ts(c_start)},{_ts(c_end)},{name},,0,0,0,,{text}")
    return lines


def _lyric_preview(chunk: list[dict], style: Style, width: int, height: int, active: int) -> list[str]:
    short = min(width, height)
    brk, sc = lyric_breaks(chunk, style, width, short), lyric_scale(chunk, style, width, short)
    # kadrda: ibora qariyb tugagan, navbatdagi so'z endi xiralikdan chiqyapti
    shown = max(active, (len(chunk) * 2) // 3 - 1)
    appear = []
    for i in range(len(chunk)):
        if i <= shown:
            appear.append(None)
        elif i == shown + 1:
            appear.append((0, 0))
        else:
            appear.append((-1, -1))
    color = (style.accents or (style.active_color,))[0]
    out = []
    for layer, shade in ((0, True), (1, False)):
        name = "Shade" if shade else "Main"
        sh_appear = [(-1, -1) if a == (0, 0) else a for a in appear] if shade else appear
        out.append(f"Dialogue: {layer},{_ts(0)},{_ts(10)},{name},,0,0,0,,"
                   f"{_lyric_line(chunk, style, color, short, shade, sh_appear, None, brk, sc)}")
    return out


def events(words: list[dict], style: Style, width: int = 1080, height: int = 1920) -> list[str]:
    chunks = chunk_words(words, style)
    times = _timings(chunks, style.hold)
    if style.mode == "lyric":
        return _lyric_events(chunks, times, style, width, height)
    lines = []
    for chunk, (c_start, c_end) in zip(chunks, times):
        highlight = style.mode != "none"
        if not highlight:
            spans = [(c_start, c_end, None)]
        else:
            spans = []
            for i, w in enumerate(chunk):
                s = c_start if i == 0 else w["start"]
                e = chunk[i + 1]["start"] if i + 1 < len(chunk) else c_end
                if e > s:
                    spans.append((s, e, i))
        for k, (s, e, act) in enumerate(spans):
            anim = "{\\fscx80\\fscy80\\t(0,90,\\fscx100\\fscy100)}" if style.pop_in and k == 0 else ""
            if style.glow:
                lines.append(f"Dialogue: 0,{_ts(s)},{_ts(e)},Glow,,0,0,0,,{{\\blur6}}{anim}{_line(chunk, style, act)}")
            if style.mode == "popbox" and act is not None:
                lines.append(f"Dialogue: 0,{_ts(s)},{_ts(e)},Box,,0,0,0,,{anim}{_line(chunk, style, act, 'box')}")
            lines.append(f"Dialogue: 1,{_ts(s)},{_ts(e)},Main,,0,0,0,,{anim}{_line(chunk, style, act)}")
    return lines


def build(words: list[dict], style: Style, width: int, height: int) -> str:
    return header(style, width, height) + "\n".join(events(words, style, width, height)) + "\n"


def preview(chunk: list[dict], style: Style, width: int, height: int, active: int = 1) -> str:
    """Bitta kadr uchun: ibora 0..10 s davomida, `active`-so'z yoritilgan holda."""
    active = min(active, len(chunk) - 1) if style.mode != "none" else None
    if style.mode == "lyric":
        return header(style, width, height) + "\n".join(
            _lyric_preview(chunk, style, width, height, active or 0)) + "\n"
    parts = []
    if style.glow:
        parts.append(f"Dialogue: 0,{_ts(0)},{_ts(10)},Glow,,0,0,0,,{{\\blur6}}{_line(chunk, style, active)}")
    if style.mode == "popbox":
        parts.append(f"Dialogue: 0,{_ts(0)},{_ts(10)},Box,,0,0,0,,{_line(chunk, style, active, 'box')}")
    parts.append(f"Dialogue: 1,{_ts(0)},{_ts(10)},Main,,0,0,0,,{_line(chunk, style, active)}")
    return header(style, width, height) + "\n".join(parts) + "\n"
