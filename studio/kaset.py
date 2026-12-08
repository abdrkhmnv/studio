"""«Kaset» — lirik klip dizayni (qor shari o'rniga).

Kompozitsiya (16:9, 1920×1080; 9:16 da kaset tepada, matn pastda):
  • fon — fasl palitrasidagi gradient, vinyetka, mayda don, fasl zarralari
    (qish — qor, bahor — gulbarglar, yoz — iliq nur zarralari, kuz — barglar);
  • retro audiokaset — g'altaklari aylanadi, lenta chapdan o'ngga o'tadi (qo'shiq qancha o'tgani),
    yorlig'ida qo'shiq nomi va ijrochi, orqasida ovozga qarab "nafas oladigan" nur;
  • kaset ostida L/R LED indikatorlari — ovoz balandligiga qarab yonadi;
  • qo'shiq matni — qatorlar silliq siljiydi (Apple Music uslubida), joriy qatorda aytilgan so'zlar yonadi;
  • pastda yupqa progress chizig'i va vaqt.

Kadrlar PIL'da chiziladi va ffmpeg'ga to'g'ridan-to'g'ri (rawvideo) uzatiladi.
"""
from __future__ import annotations

import math
import os
import random
import subprocess
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .media import FONTS_DIR

FPS = 25


@dataclass(frozen=True)
class Palette:
    name: str
    bg_top: tuple
    bg_bottom: tuple
    body: tuple          # kaset korpusi
    body_edge: tuple
    label: tuple         # yorliq
    stripe: tuple        # yorliqdagi rangli chiziq
    ink: tuple           # yorliqdagi yozuv
    accent: tuple        # aytilgan so'z, LED, progress
    text: tuple          # matn (asosiy)
    glow: tuple
    particle: str        # snow | petal | mote | leaf


PALETTES = {
    "winter": Palette("Qish", (11, 21, 40), (34, 64, 104), (226, 233, 242), (160, 176, 196), (250, 251, 253),
                      (110, 190, 255), (34, 46, 66), (150, 214, 255), (240, 246, 255), (120, 190, 255), "snow"),
    "spring": Palette("Bahor", (28, 22, 38), (92, 62, 96), (246, 226, 232), (196, 160, 172), (255, 250, 246),
                      (255, 150, 180), (70, 40, 58), (255, 184, 206), (255, 244, 248), (255, 150, 190), "petal"),
    "summer": Palette("Yoz", (34, 18, 30), (196, 96, 58), (255, 214, 140), (206, 150, 80), (255, 246, 226),
                      (255, 120, 80), (70, 34, 22), (255, 214, 102), (255, 248, 232), (255, 170, 90), "mote"),
    "autumn": Palette("Kuz", (26, 16, 12), (104, 56, 30), (214, 164, 112), (150, 104, 62), (250, 238, 216),
                      (214, 96, 46), (60, 32, 18), (255, 170, 84), (255, 240, 222), (240, 130, 60), "leaf"),
}


def season_now(month: int) -> str:
    return {12: "winter", 1: "winter", 2: "winter", 3: "spring", 4: "spring", 5: "spring",
            6: "summer", 7: "summer", 8: "summer"}.get(month, "autumn")


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(os.path.join(FONTS_DIR, name), size)


def ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def mix(a: tuple, b: tuple, k: float) -> tuple:
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


# ---------- statik qatlamlar ----------
def background(W: int, H: int, pal: Palette) -> Image.Image:
    y = np.linspace(0, 1, H)[:, None, None]
    top, bot = np.array(pal.bg_top, float), np.array(pal.bg_bottom, float)
    grad = top * (1 - y) + bot * y
    img = np.repeat(grad, W, axis=1)
    # vinyetka
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H * 0.48) / (H * 0.70)) ** 2)
    img *= (1 - 0.45 * np.clip(d - 0.35, 0, 1))[..., None]
    # mayda don — "plyonka" hissi
    rng = np.random.default_rng(7)
    img += rng.normal(0, 3.2, (H, W, 1))
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")


def rounded(draw: ImageDraw.ImageDraw, box, r, **kw):
    draw.rounded_rectangle(box, radius=int(r), **kw)


class Cassette:
    """Kaset korpusi (oynalari teshik), g'altak va nur spraytlari."""

    def __init__(self, cw: int, pal: Palette, title: str, artist: str):
        self.pal = pal
        self.cw = cw
        self.ch = int(cw * 0.63)
        s = cw / 1000.0
        self.s = s
        cw_, ch = self.cw, self.ch
        # oyna va g'altak markazlari (kaset koordinatalarida)
        self.reel_y = int(ch * 0.555)
        self.reel_dx = int(cw * 0.215)
        self.reel_r = int(cw * 0.062)          # g'altak (oq vtulka) radiusi
        self.tape_min = int(cw * 0.075)
        self.tape_max = int(cw * 0.16)
        self.window = (int(cw * 0.22), int(ch * 0.43), int(cw * 0.78), int(ch * 0.685))

        body = Image.new("RGBA", (cw_, ch), (0, 0, 0, 0))
        d = ImageDraw.Draw(body)
        # soya
        shadow = Image.new("RGBA", (cw_ + 80, ch + 80), (0, 0, 0, 0))
        ImageDraw.Draw(shadow).rounded_rectangle((40, 52, cw_ + 40, ch + 52), radius=34 * s, fill=(0, 0, 0, 150))
        self.shadow = shadow.filter(ImageFilter.GaussianBlur(26 * s))
        # korpus
        rounded(d, (0, 0, cw_ - 1, ch - 1), 34 * s, fill=pal.body + (255,), outline=pal.body_edge + (255,),
                width=max(2, int(4 * s)))
        rounded(d, (int(14 * s), int(14 * s), cw_ - int(14 * s), ch - int(14 * s)), 26 * s,
                outline=mix(pal.body, pal.body_edge, 0.5) + (255,), width=max(1, int(2 * s)))
        # yorliq
        lab = (int(cw_ * 0.075), int(ch * 0.085), int(cw_ * 0.925), int(ch * 0.74))
        rounded(d, lab, 18 * s, fill=pal.label + (255,))
        stripe_h = int(ch * 0.075)
        d.rectangle((lab[0], int(ch * 0.30), lab[2], int(ch * 0.30) + stripe_h), fill=pal.stripe + (255,))
        d.rectangle((lab[0], int(ch * 0.30) + stripe_h, lab[2], int(ch * 0.30) + stripe_h + int(6 * s)),
                    fill=mix(pal.stripe, pal.label, 0.5) + (255,))
        # yorliqdagi yozuvlar
        f_side = font("Montserrat-Black.ttf", int(52 * s))
        d.text((lab[0] + int(24 * s), lab[1] + int(14 * s)), "A", font=f_side, fill=pal.stripe + (255,))
        tx = lab[0] + int(92 * s)
        maxw = lab[2] - tx - int(30 * s)
        f_title = fit_font("Montserrat-ExtraBold.ttf", title or "♪", maxw, int(46 * s), int(24 * s))
        d.text((tx, lab[1] + int(18 * s)), title or "♪", font=f_title, fill=pal.ink + (255,))
        if artist:
            f_art = fit_font("Montserrat-Medium.ttf", artist, maxw, int(30 * s), int(18 * s))
            d.text((tx, lab[1] + int(74 * s)), artist, font=f_art, fill=mix(pal.ink, pal.label, 0.35) + (255,))
        f_small = font("Montserrat-Medium.ttf", int(20 * s))
        d.text((lab[2] - int(150 * s), int(ch * 0.30) + int(stripe_h * 0.22)), "STEREO · 60",
               font=f_small, fill=pal.label + (255,))
        # oyna (shaffof teshik) + chekka
        wx0, wy0, wx1, wy1 = self.window
        rounded(d, (wx0 - int(6 * s), wy0 - int(6 * s), wx1 + int(6 * s), wy1 + int(6 * s)), 22 * s,
                fill=mix(pal.ink, pal.label, 0.2) + (255,))
        rounded(d, self.window, 18 * s, fill=(0, 0, 0, 0))
        # pastki trapetsiya (lenta chiqadigan joy) va vintlar
        trap = [(int(cw_ * 0.25), ch - 1), (int(cw_ * 0.30), int(ch * 0.80)),
                (int(cw_ * 0.70), int(ch * 0.80)), (int(cw_ * 0.75), ch - 1)]
        d.polygon(trap, fill=mix(pal.body, pal.body_edge, 0.35) + (255,))
        for hx in (0.36, 0.5, 0.64):
            cx, cy = int(cw_ * hx), int(ch * 0.9)
            r = int(12 * s)
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=mix(pal.ink, pal.body, 0.5) + (255,))
        for vx, vy in ((0.035, 0.05), (0.965, 0.05), (0.035, 0.93), (0.965, 0.93), (0.5, 0.06)):
            cx, cy = int(cw_ * vx), int(ch * vy)
            r = int(9 * s)
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=pal.body_edge + (255,))
            d.line((cx - r * 0.6, cy, cx + r * 0.6, cy), fill=mix(pal.body_edge, pal.ink, 0.5) + (255,),
                   width=max(1, int(2 * s)))
        self.body = body

        # oyna ichi (lentadan oldin chiziladi): to'q tutun rang
        win = Image.new("RGBA", (wx1 - wx0, wy1 - wy0), (16, 14, 18, 235))
        self.window_fill = win
        # oyna ustidagi yaltiroq (shisha)
        glass = Image.new("RGBA", (wx1 - wx0, wy1 - wy0), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glass)
        gd.polygon([(0, 0), (int((wx1 - wx0) * 0.35), 0), (int((wx1 - wx0) * 0.18), wy1 - wy0), (0, wy1 - wy0)],
                   fill=(255, 255, 255, 22))
        self.glass = glass
        self.reel = reel_sprite(self.reel_r, pal)
        self.glows = [glow_sprite(int(cw_ * 1.5), int(ch * 1.6), pal.glow, a) for a in np.linspace(40, 130, 8)]


def fit_font(name: str, text: str, maxw: int, size: int, min_size: int) -> ImageFont.FreeTypeFont:
    while size > min_size:
        f = font(name, size)
        if f.getlength(text) <= maxw:
            return f
        size -= 2
    return font(name, min_size)


def reel_sprite(r: int, pal: Palette) -> Image.Image:
    """Oq g'altak vtulkasi: 6 ta tish, markazda teshik."""
    S = r * 4
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = S / 2
    R = r * 2
    d.ellipse((c - R, c - R, c + R, c + R), fill=(245, 245, 245, 255))
    d.ellipse((c - R * 0.78, c - R * 0.78, c + R * 0.78, c + R * 0.78), fill=(36, 34, 40, 255))
    for k in range(6):                                  # tishlar
        a = math.radians(k * 60)
        x, y = c + math.cos(a) * R * 0.62, c + math.sin(a) * R * 0.62
        w = R * 0.16
        d.ellipse((x - w, y - w, x + w, y + w), fill=(245, 245, 245, 255))
    d.ellipse((c - R * 0.36, c - R * 0.36, c + R * 0.36, c + R * 0.36), fill=pal.stripe + (255,))
    d.ellipse((c - R * 0.16, c - R * 0.16, c + R * 0.16, c + R * 0.16), fill=(36, 34, 40, 255))
    return im.resize((r * 2, r * 2), Image.LANCZOS)


def glow_sprite(w: int, h: int, color: tuple, alpha: float) -> Image.Image:
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse((w * 0.2, h * 0.2, w * 0.8, h * 0.8), fill=color + (int(alpha),))
    return im.filter(ImageFilter.GaussianBlur(min(w, h) * 0.12))


# ---------- zarralar ----------
class Particles:
    def __init__(self, W: int, H: int, kind: str, n: int | None = None, seed: int = 3):
        self.W, self.H, self.kind = W, H, kind
        rnd = random.Random(seed)
        n = n or {"snow": 90, "petal": 38, "mote": 46, "leaf": 26}[kind]
        self.p = []
        for _ in range(n):
            depth = rnd.random()
            self.p.append({
                "x": rnd.random() * W, "y": rnd.random() * H, "depth": depth,
                "size": (2 + depth * 5) if kind == "snow" else (5 + depth * 9) if kind == "mote" else (8 + depth * 12),
                "vy": (18 + depth * 46) * (-0.5 if kind == "mote" else 1),
                "sway": rnd.uniform(8, 30), "freq": rnd.uniform(0.2, 0.7), "phase": rnd.uniform(0, 6.28),
                "rot": rnd.uniform(0, 360), "vr": rnd.uniform(-60, 60),
                "hue": rnd.random(),
            })

    def draw(self, d: ImageDraw.ImageDraw, t: float, pal: Palette, energy: float):
        W, H = self.W, self.H
        for q in self.p:
            y = (q["y"] + q["vy"] * t) % (H + 60) - 30
            x = (q["x"] + math.sin(t * q["freq"] + q["phase"]) * q["sway"]) % W
            s = q["size"] * (1 + 0.25 * energy * q["depth"])
            a = int(70 + 150 * q["depth"])
            if self.kind == "snow":
                d.ellipse((x - s, y - s, x + s, y + s), fill=(255, 255, 255, a))
            elif self.kind == "mote":
                c = mix((255, 236, 180), pal.accent, q["hue"])
                d.ellipse((x - s, y - s, x + s, y + s), fill=c + (int(a * 0.35),))
                d.ellipse((x - s * 0.4, y - s * 0.4, x + s * 0.4, y + s * 0.4), fill=c + (int(a * 0.8),))
            else:
                ang = math.radians(q["rot"] + q["vr"] * t)
                if self.kind == "petal":
                    c = mix((255, 196, 214), (255, 238, 244), q["hue"])
                    pts = _shape(x, y, s, s * 0.55, ang, 10)
                else:
                    c = mix((214, 96, 40), (240, 178, 60), q["hue"])
                    pts = _leaf(x, y, s, ang)
                d.polygon(pts, fill=c + (a,))


def _shape(x, y, a, b, ang, n):
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    for k in range(n):
        t = 2 * math.pi * k / n
        px, py = a * math.cos(t), b * math.sin(t)
        pts.append((x + px * ca - py * sa, y + px * sa + py * ca))
    return pts


def _leaf(x, y, s, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    base = [(0, -1), (0.45, -0.45), (0.55, 0.1), (0.25, 0.6), (0, 1), (-0.25, 0.6), (-0.55, 0.1), (-0.45, -0.45)]
    return [(x + (px * s * 0.7) * ca - (py * s) * sa, y + (px * s * 0.7) * sa + (py * s) * ca) for px, py in base]


# ---------- matn qatorlari ----------
class LineSprite:
    """Bitta qator: xira va yorqin variant, har bir so'zning qutisi (karaoke uchun)."""

    def __init__(self, words: list[dict], fnt: ImageFont.FreeTypeFont, maxw: int, pal: Palette, align: str):
        self.words = words
        space = fnt.getlength(" ")
        rows, cur, curw = [], [], 0.0
        for i, w in enumerate(words):
            ww = fnt.getlength(w["text"])
            if cur and curw + space + ww > maxw:
                rows.append((cur, curw))
                cur, curw = [], 0.0
            cur.append((i, ww))
            curw = curw + (space if len(cur) > 1 else 0) + ww
        if cur:
            rows.append((cur, curw))
        asc, desc = fnt.getmetrics()
        lh = int((asc + desc) * 1.12)
        self.w, self.h = maxw, lh * len(rows) + 8
        self.dim = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        self.bright = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        dd, db = ImageDraw.Draw(self.dim), ImageDraw.Draw(self.bright)
        self.boxes = [None] * len(words)
        for r, (row, roww) in enumerate(rows):
            x = (self.w - roww) / 2 if align == "center" else 0
            y = r * lh
            for i, ww in row:
                text = words[i]["text"]
                dd.text((x, y), text, font=fnt, fill=pal.text + (255,))
                db.text((x + 2, y + 3), text, font=fnt, fill=(0, 0, 0, 90))          # yumshoq soya
                db.text((x, y), text, font=fnt, fill=pal.accent + (255,))
                self.boxes[i] = (int(x), int(y), int(x + ww) + 2, int(y + lh))
                x += ww + space
        self._alpha_cache: dict[int, Image.Image] = {}

    def faded(self, level: int) -> Image.Image:
        """level 0..20 → shaffoflik 0..1 (keshlanadi)."""
        if level not in self._alpha_cache:
            im = self.dim.copy()
            a = im.getchannel("A").point(lambda v, k=level / 20: int(v * k))
            im.putalpha(a)
            self._alpha_cache[level] = im
        return self._alpha_cache[level]


# ---------- asosiy render ----------
def render(audio: str, lines: list[list[dict]], out: str, title: str = "", artist: str = "",
           season: str = "winter", aspect: str = "16:9", duration: float | None = None, progress=None):
    """lines: qatorlar ro'yxati, har biri so'zlar [{start, end, text}] — vaqtlar audio boshiga nisbatan."""
    pal = PALETTES.get(season, PALETTES["winter"])
    W, H = (1920, 1080) if aspect == "16:9" else (1080, 1920)
    dur = duration or float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", audio],
        capture_output=True, text=True, check=True).stdout.strip() or 0)
    n_frames = int(dur * FPS)

    # ovoz energiyasi (kadr bo'yicha) va L/R balandlik
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", audio, "-ac", "2", "-ar", "8000",
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    st = np.frombuffer(raw, dtype=np.int16).reshape(-1, 2).astype(np.float32) / 32768.0
    hop = 8000 // FPS
    nf = max(1, st.shape[0] // hop)
    blocks = st[: nf * hop].reshape(nf, hop, 2)
    rms = np.sqrt((blocks ** 2).mean(axis=1) + 1e-9)                    # (nf, 2)
    db = 20 * np.log10(rms)
    lvl = np.clip((db + 42) / 36, 0, 1)                                 # 0..1
    sm = np.copy(lvl)
    for i in range(1, nf):                                              # tez ko'tarilib sekin tushadi
        sm[i] = np.maximum(lvl[i], sm[i - 1] * 0.86)
    energy = sm.mean(axis=1)

    bg = background(W, H, pal)
    if aspect == "16:9":
        cw = 820
        cx0, cy0 = 150, 230
        lyr_x, lyr_w, lyr_cy = 1080, 740, 540
        align = "left"
        fsize, gap = 58, 132
    else:
        # TikTok/Reels: pastki ~300 px va o'ng chekka ilova tugmalari ostida qoladi — hammasi yuqoriroqda
        cw = 860
        cx0, cy0 = (W - cw) // 2, 220
        lyr_x, lyr_w, lyr_cy = 110, W - 260, 1320
        align = "center"
        fsize, gap = 60, 140
    cas = Cassette(cw, pal, title, artist)
    parts = Particles(W, H, pal.particle)
    fnt = font("Montserrat-ExtraBold.ttf", fsize)
    sprites = [LineSprite(ln, fnt, lyr_w, pal, align) for ln in lines]
    tops, acc = [], 0                                   # har bir qatorning yuqori chetiga masofa
    for sp in sprites:
        tops.append(acc)
        acc += sp.h + int(gap * 0.32)
    lyr_top = lyr_cy - int(gap * 0.75)                  # joriy qator shu yerdan boshlanadi
    lyr_bottom = lyr_cy + int(gap * (3.2 if aspect == "16:9" else 2.4))
    # yuqori chegara: 16:9 da kadr tepasi, 9:16 da kaset ostidagi progress paneli
    lyr_ceiling = 90 if aspect == "16:9" else cy0 + int(cw * 0.63) + 200
    starts = [ln[0]["start"] for ln in lines] if lines else []
    ends = [ln[-1]["end"] for ln in lines] if lines else []
    f_time = font("Montserrat-Medium.ttf", 26)
    f_led = font("Montserrat-ExtraBold.ttf", 18)

    proc = subprocess.Popen(
        ["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-i", audio,
         "-vf", f"fade=t=in:st=0:d=0.8,fade=t=out:st={max(0.0, dur - 1.2):.2f}:d=1.2",
         "-af", f"afade=t=in:st=0:d=0.4,afade=t=out:st={max(0.0, dur - 1.5):.2f}:d=1.5",
         "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out],
        stdin=subprocess.PIPE)

    angle = 0.0
    try:
        for fi in range(n_frames):
            t = fi / FPS
            e = float(energy[min(fi, nf - 1)])
            L, R = sm[min(fi, nf - 1)]
            frame = bg.copy()
            d = ImageDraw.Draw(frame, "RGBA")
            parts.draw(d, t, pal, e)

            # --- kaset ---
            bob = math.sin(t * 0.9) * 5
            x0, y0 = cx0, int(cy0 + bob)
            g = cas.glows[min(7, int(e * 8))]
            frame.paste(g, (x0 + cw // 2 - g.width // 2, y0 + cas.ch // 2 - g.height // 2), g)
            frame.paste(cas.shadow, (x0 - 40, y0 - 40), cas.shadow)
            wx0, wy0, wx1, wy1 = cas.window
            frame.paste(cas.window_fill, (x0 + wx0, y0 + wy0), cas.window_fill)
            prog = min(1.0, t / max(dur, 0.1))
            angle = (angle + (150 + 90 * e) / FPS) % 360
            for side, k in ((-1, 1 - prog), (1, prog)):
                rx, ry = x0 + cw // 2 + side * cas.reel_dx, y0 + cas.reel_y
                tr = cas.tape_min + (cas.tape_max - cas.tape_min) * math.sqrt(max(0.0, k))
                d.ellipse((rx - tr, ry - tr, rx + tr, ry + tr), fill=(58, 38, 30, 255))
                d.ellipse((rx - tr + 3, ry - tr + 3, rx + tr - 3, ry + tr - 3), outline=(84, 58, 44, 255), width=2)
                spr = cas.reel.rotate(-angle, resample=Image.BICUBIC)     # ikkala g'altak soat yo'nalishida
                frame.paste(spr, (rx - spr.width // 2, ry - spr.height // 2), spr)
            frame.paste(cas.body, (x0, y0), cas.body)
            frame.paste(cas.glass, (x0 + wx0, y0 + wy0), cas.glass)

            # --- LED indikatorlar ---
            seg_n, seg_w, seg_h, seg_gap = 24, int(cw * 0.026), 12, int(cw * 0.008)
            lx = x0 + (cw - (seg_n * (seg_w + seg_gap))) // 2
            ly = y0 + cas.ch + 46
            for row, v in enumerate((L, R)):
                d.text((lx - 30, ly + row * (seg_h + 8) - 6), "LR"[row], font=f_led, fill=pal.text + (150,))
                on = int(v * seg_n + 0.5)
                for k in range(seg_n):
                    col = pal.accent if k < seg_n * 0.7 else ((255, 196, 80) if k < seg_n * 0.88 else (255, 92, 80))
                    a = 235 if k < on else 38
                    xx = lx + k * (seg_w + seg_gap)
                    yy = ly + row * (seg_h + 8)
                    d.rounded_rectangle((xx, yy, xx + seg_w, yy + seg_h), radius=3, fill=col + (a,))

            # --- qo'shiq matni ---
            if sprites:
                cur = 0
                for i, s0 in enumerate(starts):
                    if t >= s0 - 0.25:
                        cur = i
                change = starts[cur] - 0.25
                k = ease((t - change) / 0.45) if cur > 0 else 1.0
                scroll = tops[cur - 1] + (tops[cur] - tops[cur - 1]) * k if cur > 0 else tops[0]
                for i in range(max(0, cur - 3), min(len(sprites), cur + 4)):
                    sp = sprites[i]
                    y = int(lyr_top + tops[i] - scroll)
                    if y > lyr_bottom or y < lyr_ceiling - sp.h * 0.5:
                        continue
                    dist = (tops[i] - scroll) / gap               # qatorlar soni bo'yicha masofa
                    active = i == cur and t <= ends[cur] + 2.5
                    if active:
                        a = 0.30 + 0.30 * k
                    elif i == cur - 1 and k < 1:
                        a = 0.60 - 0.42 * k                       # chiqib ketayotgan qator asta xiralashadi
                    else:
                        a = max(0.06, 0.24 - 0.08 * (abs(dist) - 1))
                    # pastki chekkaga yaqinlashganda yo'qoladi
                    a *= max(0.0, min(1.0, (lyr_bottom - (y + sp.h)) / (gap * 0.9) + 0.15))
                    a *= max(0.0, min(1.0, (y - lyr_ceiling) / (gap * 0.6) + 1.0))
                    base = sp.faded(max(0, min(20, int(20 * a))))
                    frame.paste(base, (lyr_x, y), base)
                    if i == cur:
                        for wi, w in enumerate(sp.words):
                            if t < w["start"] or sp.boxes[wi] is None:
                                continue
                            bx0, by0, bx1, by1 = sp.boxes[wi]
                            k = 1.0 if t >= w["end"] else (t - w["start"]) / max(0.05, w["end"] - w["start"])
                            cut_x = bx0 + int((bx1 - bx0) * ease(k)) if k < 1 else bx1
                            if cut_x <= bx0:
                                continue
                            crop = sp.bright.crop((bx0, by0, cut_x, by1))
                            frame.paste(crop, (lyr_x + bx0, y + by0), crop)

            # --- progress ---
            if aspect == "16:9":
                px0, px1, py = 150, W - 150, H - 70
            else:                                       # vertikalda — LED ostida, "deka" paneli kabi
                px0, px1, py = cx0 + 40, cx0 + cw - 40, cy0 + cas.ch + 120
            d.rounded_rectangle((px0, py, px1, py + 6), radius=3, fill=(255, 255, 255, 46))
            d.rounded_rectangle((px0, py, px0 + int((px1 - px0) * prog), py + 6), radius=3, fill=pal.accent + (230,))
            kx = px0 + int((px1 - px0) * prog)
            d.ellipse((kx - 9, py - 6, kx + 9, py + 12), fill=pal.text + (255,))
            d.text((px0, py + 18), _mmss(t), font=f_time, fill=pal.text + (170,))
            tl = "-" + _mmss(max(0.0, dur - t))
            d.text((px1 - f_time.getlength(tl), py + 18), tl, font=f_time, fill=pal.text + (170,))

            proc.stdin.write(frame.tobytes())
            if progress and fi % (FPS * 5) == 0:
                progress(fi / max(1, n_frames))
    finally:
        proc.stdin.close()
        proc.wait()
    if proc.returncode != 0:
        raise RuntimeError("Kaset videosini kodlashda xato")
    return out


def _mmss(t: float) -> str:
    t = int(t)
    return f"{t // 60}:{t % 60:02d}"
