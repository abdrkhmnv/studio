"""9 ta subtitr dizayni.

O'lchamlar videoning kalta tomoniga nisbatan (u = 7% · min(W, H)) — 1080×1920
videoda ~76 px, ya'ni Shorts/Reels/TikTok uchun tavsiya qilingan 60–75 px oralig'i.
Ranglar RGB hex ("#RRGGBB"); ASS formatiga ass.py o'giradi.
"""
from dataclasses import dataclass, field, replace


@dataclass(frozen=True)
class Style:
    key: str
    name: str
    hint: str
    font: str
    bold: bool = False                # shrift oilasining Bold varianti (masalan, "Inter Display")
    size: float = 1.0                 # u ga ko'paytiriladi
    color: str = "#FFFFFF"
    outline_color: str = "#000000"
    outline: float = 0.08             # u ga ko'paytiriladi
    shadow: float = 0.0
    shadow_color: str = "#000000"
    shadow_alpha: int = 0x80          # 0 — to'liq ko'rinadi, 255 — ko'rinmaydi
    upper: bool = False
    max_words: int = 3
    max_chars: int = 22
    # aytilayotgan so'zni ajratish: none | color | dim | popbox | lyric
    # lyric — so'zlar xiralikdan birma-bir chiqadi, kalit so'zlar pastel rangda, ibora xiralashib ketadi
    mode: str = "none"
    active_color: str = "#FFD400"
    active_scale: int = 100           # foiz
    dim_alpha: int = 0x70             # "dim" rejimida aytilmagan so'zlar shaffofligi
    box: bool = False                 # butun ibora quti ichida (BorderStyle 3)
    box_color: str = "#000000"
    box_alpha: int = 0x60
    box_pad: float = 0.22
    pop_in: bool = False              # ibora paydo bo'lganda kattalashib chiqadi
    glow: str | None = None           # neon nur rangi
    low: bool = False                 # pastroqda (minimal)
    top: bool = False                 # tepada (lirik)
    hold: float = 0.4                 # ibora oxirgi so'zdan keyin shuncha soniya turadi
    accents: tuple = ()               # lyric: kalit so'z ranglari (iboralar bo'yicha almashadi)
    extra: dict = field(default_factory=dict)


STYLES: list[Style] = [
    Style("bold", "Qalin oq", "Shorts uchun eng xavfsiz", "Montserrat ExtraBold",
          size=1.15, outline=0.09, mode="color", active_color="#FFD400"),
    Style("box", "Quti", "Har qanday fonda o‘qiladi", "Montserrat ExtraBold",
          size=1.0, outline=0.0, box=True, max_words=4, max_chars=26),
    Style("biznes", "Biznes", "Katta harf, kalit so‘z yashil", "Anton",
          size=1.55, outline=0.07, shadow=0.05, upper=True, max_words=2, max_chars=16,
          mode="color", active_color="#3DDC63", active_scale=118, pop_in=True),
    Style("show", "Ko‘ngilochar", "1–2 so‘z, sariq urg‘u", "Montserrat Black",
          size=1.45, outline=0.13, upper=True, max_words=2, max_chars=14,
          mode="color", active_color="#FFD400", active_scale=112, pop_in=True),
    Style("karaoke", "Karaoke", "Aytilgan so‘z yonadi", "Montserrat ExtraBold",
          size=1.0, outline=0.08, max_words=6, max_chars=32, mode="dim"),
    Style("pop", "Pop", "So‘z fon bilan kattalashadi", "Montserrat ExtraBold",
          size=1.15, outline=0.08, max_words=3, max_chars=22,
          mode="popbox", active_color="#7C4DFF", active_scale=110),
    Style("neon", "Neon", "Gaming va estetik kontent", "Montserrat ExtraBold",
          size=1.15, outline=0.05, outline_color="#FF3FD5", glow="#FF3FD5", max_words=3),
    Style("minimal", "Minimal", "Podkast va intervyu", "Montserrat Medium",
          size=0.72, outline=0.0, shadow=0.04, shadow_alpha=0x60, max_words=9, max_chars=44, low=True),
    Style("lirik", "Lirik", "Qo‘shiq matni: so‘zlar xiralikdan chiqadi", "Inter Display", bold=True,
          size=1.2, outline=0.0, max_words=9, max_chars=44, mode="lyric", top=True, hold=0.9,
          accents=("#F9B8A0", "#C9B5F5", "#B5CCF3")),
]

BY_KEY = {s.key: s for s in STYLES}


POSITIONS = ("auto", "top", "bottom")       # telegram/tgcloud/lib/config.js dagi POSITIONS bilan bir xil


def placed(style: Style, pos: str | None) -> Style:
    """Foydalanuvchi tanlagan joylashuv: auto — dizaynning o'zi, top — tepada, bottom — pastda."""
    if pos == "top":
        return replace(style, top=True)
    if pos == "bottom":
        return replace(style, top=False)
    return style


def get(key_or_index) -> Style:
    """'karaoke' yoki 5 (1 dan boshlab) bo'yicha."""
    if isinstance(key_or_index, int) or str(key_or_index).isdigit():
        i = int(key_or_index) - 1
        return STYLES[max(0, min(i, len(STYLES) - 1))]
    return BY_KEY.get(str(key_or_index), STYLES[0])
