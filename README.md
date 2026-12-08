<div align="center">

# 🎬 Studio bot

**Telegram ichidagi shaxsiy video studiya — montaj, subtitr, Shorts, ovoz, AI va lirik kliplar bitta botda**

![Telegram Bot](https://img.shields.io/badge/Telegram-Bot-26A5E4?logo=telegram&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FFmpeg](https://img.shields.io/badge/render-FFmpeg-007808?logo=ffmpeg&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/ishlov-GitHub%20Actions-2088FF?logo=githubactions&logoColor=white)
![fal.ai](https://img.shields.io/badge/AI-fal.ai-black)

</div>

---

Oldingi botlar — [subtitr](https://github.com/abdrkhmnv/subtitr), video yuklovchi va Shorts rejasi — shu yerda
birlashtirildi, kengaytirildi va yangi modellar ulandi. Bot **faqat egasi uchun** ishlaydi.

## ✨ Bo‘limlar

| Bo‘lim | Nima qiladi | Narx |
|---|---|---|
| 📥 **Yuklab olish** | YouTube, Instagram, TikTok, X, Facebook… → video yoki MP3 | 🆓 |
| 💬 **Subtitr** | 9 ta animatsiyali dizayn, namunalar o‘z videongiz ustida, tepada/pastda | 🆓 |
| ✂️ **Shorts** | Uzun videodan 9:16 kliplar: **avto** (eng qiziq lahzalar), **qo‘lda** (vaqtlar), **to‘liq** (bo‘laklar). Chegaralar gap o‘rtasiga tushmaydi, xohlasangiz subtitr bilan | 🆓 |
| 🎵 **Lirik klip «Kaset»** | Qo‘shiq → retro kaset klipi, matn karaoke kabi yonadi, fasl taqvim bo‘yicha | 🆓 |
| 🎞 **Montaj** | Kesish, birlashtirish (fade), format (9:16 / 16:9 / 1:1 / 4:5), tezlik, musiqa qo‘shish (gapirganda pasayadi), matn, logo, siqish, ovozsiz, MP3, GIF, teskari | 🆓 |
| 🎙 **Ovoz** | Matndan ovoz (🇺🇿 Madina, Sardor; 🇷🇺; 🇬🇧; ✨ ElevenLabs), nutqni matnga (.txt + .srt), shovqinni tozalash, vokal/minus ajratish, **dublyaj** (tarjima + yangi ovoz, fon musiqasi saqlanadi) | 🆓 (ElevenLabs 💳) |
| 🤖 **AI** | Matndan video (Seedance 2.0, Kling 3 Pro, Veo 3.1), rasmni jonlantirish, rasm yaratish (bepul FLUX yoki Nano Banana 2), musiqa (ElevenLabs Music), sifatni oshirish (bepul yoki SeedVR), fonni olib tashlash | 🆓 / 💳 |

💡 Fayl yoki havolani botga shunchaki tashlang — mos asboblarni o‘zi taklif qiladi.
💡 Natijani botga qayta yuborib, keyingi asbobga ulash mumkin (masalan: Shorts → Musiqa → Logo).

## 📼 «Kaset» — lirik klip dizayni

Qor shari o‘rniga yangi uslub: markazda retro audiokaset — g‘altaklari aylanadi, lenta qo‘shiq bo‘ylab chapdan
o‘ngga o‘tadi, orqasidagi nur va L/R LED indikatorlari ovozga qarab yonadi. Qo‘shiq matni Apple Music
uslubida silliq siljiydi, aytilayotgan so‘z harfma-harf yonadi.

**Fasl haqiqiy taqvimga mos** (yoki qo‘lda tanlanadi): ❄️ qish — qor, 🌸 bahor — gulbarglar,
☀️ yoz — iliq nur zarralari, 🍂 kuz — barglar. Format: 🖥 16:9 (YouTube) yoki 📱 9:16 (TikTok — hamma narsa
ilova tugmalaridan yuqorida).

<p align="center">
  <img src="docs/kaset-16x9.jpg" width="640" alt="Kaset 16:9"><br>
  <img src="docs/kaset-9x16.jpg" width="400" alt="Kaset 9:16">
</p>

Matnni o‘zingiz yuborsangiz, u Whisper eshitgan so‘zlarga **harflar darajasida** moslashtiriladi
(Whisper xato eshitgan so‘z ham to‘g‘ri vaqt oladi); yubormasangiz — avtomatik taniladi. Avval vokal musiqadan
ajratiladi (Demucs), shuning uchun qo‘shiqdagi so‘zlar ancha aniq chiqadi.

## ⚙️ Qanday ishlaydi

```
Siz ──fayl/havola──► Telegram bot (Telegram Serverless, telegram/)
                        │  menyu → asbob → qadamlar (fayl, tugmalar, matn)
                        ▼  repository_dispatch
                 GitHub Actions (.github/workflows/job.yml)
                        │  faqat shu asbobga kerakli kutubxonalar o‘rnatiladi
                        │  ffmpeg · Whisper · Demucs · edge-tts · rembg · fal.ai
                        ▼
                 Natija to‘g‘ridan-to‘g‘ri Telegram’ga
```

| Qism | Texnologiya |
|---|---|
| Bot | Telegram Serverless (JavaScript), `telegram/tgcloud/` |
| Asboblar ro‘yxati va qadamlari | `telegram/tgcloud/lib/tools.js` — yangi asbob = bitta yozuv |
| Ishlov | Python 3.12, `studio/tools/*.py` |
| Nutq | faster-whisper (o‘zbekcha — `medium`) |
| Vokal / minus | Demucs (htdemucs) |
| Ovoz | edge-tts (Microsoft, bepul), ixtiyoriy ElevenLabs |
| Pullik AI | fal.ai — bitta kalit bilan barcha modellar |
| Lirik klip | `studio/kaset.py` (PIL → ffmpeg) |

🔒 Topshiriq ma’lumotlari (prompt, qo‘shiq matni, havolalar) Actions loglarida ko‘rinmaydi — ular env’ga
qo‘yilmaydi, Python ularni hodisa faylidan o‘qiydi. Repo ochiq bo‘lsa ham shaxsiy narsalar logda chiqmaydi.

## 🚀 Sozlash (bir marta)

1. **@BotFather** → `/newbot` (yoki mavjud botni oling) → **Bot Settings → Serverless** ni yoqing.
2. Repo → **Settings → Secrets and variables → Actions → New repository secret**:
   - `TG_BOT_TOKEN` — botning API tokeni (majburiy)
   - `TGCLOUD_TOKEN` — BotFather → Serverless → **CLI Access** token (bot avtomatik deploy bo‘lishi uchun)
3. **Actions → Bot deploy → Run workflow** (keyin `telegram/` o‘zgarsa o‘zi deploy bo‘ladi).
4. GitHub token: [github.com/settings/personal-access-tokens](https://github.com/settings/personal-access-tokens) →
   **Fine-grained token** → Repository access: faqat `studio` → **Contents: Read and write**. Botga:
   `/settoken github_pat_...` (xabar xavfsizlik uchun o‘chiriladi).
5. Botga `/start` — tayyor.

Bot egasi: `telegram/tgcloud/lib/config.js` → `ADMIN_IDS`.

### 🔑 Ixtiyoriy kalitlar (Secrets)

| Secret | Nima uchun | Qayerdan |
|---|---|---|
| `FAL_KEY` | 💳 Matndan/rasmdan video, Nano Banana / FLUX rasm, AI musiqa, SeedVR upscale | [fal.ai](https://fal.ai/dashboard/keys) → Keys (balans to‘ldiriladi) |
| `GEMINI_API_KEY` | Shorts «avto»da AI eng qiziq lahzalarni tanlaydi; dublyaj tarjimasi aniqroq | [aistudio.google.com](https://aistudio.google.com/apikey) (bepul limiti bor) |
| `ANTHROPIC_API_KEY` | Gemini o‘rniga Claude | [console.anthropic.com](https://console.anthropic.com) |
| `ELEVENLABS_API_KEY` | «✨ ElevenLabs» ovozi | [elevenlabs.io](https://elevenlabs.io) → API keys |
| `YT_COOKIES` | YouTube «bot emasligingizni tasdiqlang» desa — brauzerdan eksport qilingan cookies.txt | «Get cookies.txt LOCALLY» kengaytmasi |

Kalit bo‘lmasa bepul usullar ishlaydi: Shorts lahzalari — YouTube’ning «eng ko‘p qayta ko‘rilgan» grafigi yoki
ovoz energiyasi bo‘yicha; tarjima — Google Translate; rasm — bepul FLUX (Pollinations).

### 🧩 Modellarni almashtirish (Variables)

Yangi model chiqsa kod o‘zgarmaydi: **Settings → Secrets and variables → Actions → Variables**:

| Variable | Standart |
|---|---|
| `FAL_MODEL_T2V_SEEDANCE` / `_T2V_KLING` / `_T2V_VEO` | `bytedance/seedance-2.0/text-to-video` · `fal-ai/kling-video/v3/pro/text-to-video` · `fal-ai/veo3.1` |
| `FAL_MODEL_I2V_SEEDANCE` / `_I2V_KLING` / `_I2V_VEO` | `…/image-to-video` variantlari |
| `FAL_MODEL_T2I_NANO` / `_T2I_FLUX` | `fal-ai/nano-banana-2` · `fal-ai/flux/schnell` |
| `FAL_MODEL_MUSIC` | `fal-ai/elevenlabs/music` |
| `FAL_MODEL_UP_VIDEO` / `_UP_IMAGE` | `fal-ai/seedvr/upscale/video` · `…/image` |
| `GEMINI_MODEL` / `ANTHROPIC_MODEL` | `gemini-3.5-flash-lite` · `claude-haiku-5-5` |
| `ELEVENLABS_VOICE` / `ELEVENLABS_MODEL` | `JBFqnCBsd6RMkjVDRZzb` · `eleven_multilingual_v2` |

Masalan Kling 4 ga o‘tish: `FAL_MODEL_T2V_KLING` = `kling/v4/text-to-video`.

## 📏 Cheklovlar

- Telegram orqali fayl **20 MB gacha** (bot API). Kattasi uchun havola yuboring.
- Natija 50 MB dan oshsa avtomatik siqiladi (720p → 540p).
- Shorts: havola 3 soatgacha; «to‘liq» rejim 40 daqiqagacha. Dublyaj, vokal ajratish — 15 daqiqagacha;
  lirik klip — 10 daqiqagacha; fonni olib tashlash (video) — 20 soniyagacha.
- Kunlik ehtiyot chegarasi: 150 topshiriq (`config.js`).
- Ochiq repoda GitHub Actions bepul va cheksiz; yopiq repoda oyiga 2000 daqiqa.

## ➕ Yangi asbob qo‘shish

1. `studio/tools/<bo‘lim>.py` ga funksiya + `OPS` ga nom (yoki yangi fayl va `studio/tools/__init__.py`).
2. Kerakli kutubxona bo‘lsa — `requirements/<guruh>.txt` va `studio/needs.py`.
3. `telegram/tgcloud/lib/tools.js` → `WIZARDS` ga qadamlar va `MENUS` ga tugma.
   Test JS’dagi har bir asbob Python’da borligini o‘zi tekshiradi.

## 🧪 Testlar

```bash
python -m pytest tests/          # montaj amallari ffmpeg bilan, Shorts, lirik moslashtirish, Kaset render
cd telegram && npm test          # bot oqimlari (SDK taqlidi bilan)
```

## 📜 Litsenziyalar

Shriftlar (Montserrat, Anton, Inter) — [SIL Open Font License](fonts/).

---

<div align="center">

Muallif: <a href="https://github.com/abdrkhmnv">@abdrkhmnv</a>

</div>
