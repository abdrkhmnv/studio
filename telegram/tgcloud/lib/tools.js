// Studio asboblari: menyular va har bir asbobning qadamlari (sehrgar).
//
// Qadam turlari:
//   media  — fayl yoki havola: accept = ['video','audio','photo','url'], multi = {min, max}
//   text   — matn: validate = 'range' | 'ranges' | 'text', skip = 'tugma matni' (o'tkazib yuborish mumkin)
//   choice — tugmalar: options = [[qiymat, 'yozuv'], ...], cols = qatordagi tugmalar soni
// when(params) — qadam faqat shart bajarilsa so'raladi.
// tool/op — GitHub Actions'dagi asbob (studio/tools/<tool>.py) va amal; fixed — qo'shimcha parametrlar.

const LANG = {
  type: 'choice', key: 'lang', ask: '🗣 Nutq qaysi tilda?', cols: 2,
  options: [['auto', '🌐 O‘zi aniqlasin'], ['uz', '🇺🇿 O‘zbekcha'], ['ru', '🇷🇺 Ruscha'], ['en', '🇬🇧 Inglizcha']],
};
const VIDEO = (ask = '🎬 Videoni yuboring (yoki havola: YouTube, Instagram, TikTok…)') =>
  ({ type: 'media', key: 'src', accept: ['video', 'url'], ask });
const RANGE = (ask, skip) => ({ type: 'text', key: 'range', validate: 'range', ask, ...(skip ? { skip } : {}) });

export const DESIGNS = ['Qalin oq', 'Quti', 'Biznes', 'Ko‘ngilochar', 'Karaoke', 'Pop', 'Neon', 'Minimal', 'Lirik'];

export const WIZARDS = {
  // ---------- asosiy ----------
  dl: {
    title: '📥 Yuklab olish', tool: 'download',
    steps: [
      { type: 'media', key: 'src', accept: ['url'], ask: '🔗 Havolani yuboring — YouTube, Instagram, TikTok, X, Facebook…' },
      { type: 'choice', key: 'fmt', ask: 'Qanday formatda?', options: [['video', '🎬 Video'], ['audio', '🎵 MP3']] },
    ],
  },
  sub: {
    title: '💬 Subtitr', tool: 'subtitle', fixed: { phase: 'preview' }, usesPos: true,
    note: '9 ta dizayn namunasi videongiz ustida keladi, keyin yoqqanini tanlaysiz.',
    steps: [VIDEO(), LANG],
  },
  shorts: {
    title: '✂️ Shorts', tool: 'shorts',
    note: 'Kesish chegaralari gap o‘rtasiga tushmaydi.',
    steps: [
      VIDEO('🎬 Uzun videoni yuboring yoki havolasini tashlang'),
      { type: 'choice', key: 'mode', ask: 'Qanday kesamiz?', options: [
        ['auto', '🎯 Avto — eng qiziq lahzalar'], ['manual', '✍️ Qo‘lda — vaqtlarni o‘zim beraman'],
        ['full', '📚 To‘liq — butun videoni bo‘laklarga']] },
      { type: 'text', key: 'ranges', validate: 'ranges', when: (p) => p.mode === 'manual',
        ask: '✍️ Vaqtlarni yozing, vergul bilan ajrating.\nMasalan: <code>0:30-1:10, 2:05-2:40, 12:00-12:45</code>' },
      { type: 'choice', key: 'count', ask: 'Nechta klip?', when: (p) => p.mode === 'auto', cols: 5,
        options: [['1', '1'], ['2', '2'], ['3', '3'], ['4', '4'], ['5', '5']] },
      { type: 'choice', key: 'part', ask: 'Har bir bo‘lak taxminan qancha?', when: (p) => p.mode === 'full', cols: 4,
        options: [['30', '30 s'], ['45', '45 s'], ['60', '60 s'], ['90', '90 s']] },
      { type: 'choice', key: 'fit', ask: '📐 Format', options: [
        ['crop', '📱 9:16 — markazdan kesish'], ['blur', '📱 9:16 — xira fon bilan (hammasi ko‘rinadi)'],
        ['orig', '🖥 Asl formatda']] },
      { type: 'choice', key: 'subs', ask: '💬 Subtitr qo‘shamizmi?', cols: 2,
        options: [['0', '🚫 Subtitrsiz'], ...DESIGNS.map((d, i) => [String(i + 1), `${i + 1} · ${d}`])] },
      LANG,
    ],
  },
  lyric: {
    title: '🎵 Lirik klip «Kaset»', tool: 'lyric',
    note: 'Retro kaset aylanadi, qo‘shiq matni karaoke kabi yonadi. Fasl taqvim bo‘yicha.',
    steps: [
      { type: 'media', key: 'src', accept: ['audio', 'video', 'url'], ask: '🎵 Qo‘shiqni yuboring (audio, video yoki havola)' },
      { type: 'text', key: 'title', validate: 'text', max: 120, skip: '⏭ Havoladan / o‘tkazib yuborish',
        ask: '🏷 Ijrochi va nom: <code>Ijrochi — Qo‘shiq nomi</code>' },
      { type: 'text', key: 'lyrics', validate: 'text', max: 3500, skip: '🤖 Matnni AI o‘zi tanisin',
        ask: '📝 Qo‘shiq matnini yuboring (har bir qator alohida). Matn bo‘lsa vaqtlar aniqroq chiqadi.' },
      RANGE('⏱ Qaysi qism? Masalan <code>0:45-1:30</code> (TikTok uchun 30–60 s yaxshi)', '🎼 To‘liq qo‘shiq'),
      { type: 'choice', key: 'season', ask: '🎨 Fasl (rang va zarralar)', cols: 3, options: [
        ['auto', '📅 Avto (hozirgi)'], ['winter', '❄️ Qish'], ['spring', '🌸 Bahor'], ['summer', '☀️ Yoz'],
        ['autumn', '🍂 Kuz']] },
      { type: 'choice', key: 'aspect', ask: '📐 Format', options: [['16:9', '🖥 16:9 — YouTube'], ['9:16', '📱 9:16 — TikTok / Reels']] },
      { ...LANG, ask: '🗣 Qo‘shiq tili?' },
    ],
  },

  // ---------- montaj ----------
  'edit.trim': {
    title: '✂️ Kesish', tool: 'edit', op: 'trim',
    steps: [{ type: 'media', key: 'src', accept: ['video', 'audio', 'url'], ask: '🎬 Video yoki audio yuboring' },
      RANGE('⏱ Qaysi qismini qoldiramiz? Masalan <code>0:15-0:45</code> yoki <code>1:02:10-1:03:00</code>')],
  },
  'edit.merge': {
    title: '🔗 Birlashtirish', tool: 'edit', op: 'merge',
    steps: [
      { type: 'media', key: 'src', accept: ['video', 'url'], multi: { min: 2, max: 10 },
        ask: '🎬 Videolarni ketma-ket yuboring (2–10 ta). Tugatgach «✅ Tayyor» ni bosing.' },
      { type: 'choice', key: 'transition', ask: 'O‘tish effekti', options: [['none', '⚡ Oddiy'], ['fade', '🌫 Yumshoq (fade)']] },
    ],
  },
  'edit.aspect': {
    title: '📐 Format', tool: 'edit', op: 'aspect',
    steps: [VIDEO(), { type: 'choice', key: 'ratio', ask: 'Qaysi format?', cols: 2, options: [
      ['9:16', '📱 9:16 Shorts'], ['16:9', '🖥 16:9 YouTube'], ['1:1', '⬛ 1:1 kvadrat'], ['4:5', '📷 4:5 Instagram']] },
    { type: 'choice', key: 'fit', ask: 'Qanday joylaymiz?', options: [
      ['crop', '✂️ Kesib to‘ldirish'], ['blur', '🌫 Xira fon bilan'], ['pad', '⬛ Qora chiziqlar']] }],
  },
  'edit.speed': {
    title: '⏩ Tezlik', tool: 'edit', op: 'speed',
    steps: [{ type: 'media', key: 'src', accept: ['video', 'audio', 'url'], ask: '🎬 Video yoki audio yuboring' },
      { type: 'choice', key: 'factor', ask: 'Tezlik', cols: 3, options: [['0.5', '🐢 ×0.5'], ['0.75', '×0.75'],
        ['1.25', '×1.25'], ['1.5', '×1.5'], ['2', '⚡ ×2'], ['3', '×3']] }],
  },
  'edit.music': {
    title: '🎵 Musiqa qo‘shish', tool: 'edit', op: 'music',
    steps: [VIDEO(),
      { type: 'media', key: 'music', accept: ['audio', 'url', 'video'], ask: '🎵 Endi musiqani yuboring (audio fayl yoki havola)' },
      { type: 'choice', key: 'mode', ask: 'Asl ovoz nima bo‘ladi?', options: [
        ['mix', '🗣 Qoladi, musiqa fonda (gapirganda pasayadi)'], ['replace', '🎵 Faqat musiqa']] },
      { type: 'choice', key: 'vol', ask: 'Musiqa balandligi', cols: 3, when: (p) => p.mode === 'mix',
        options: [['0.15', '🔈 Past'], ['0.3', '🔉 O‘rta'], ['0.6', '🔊 Baland']] }],
  },
  'edit.mute': { title: '🔇 Ovozni o‘chirish', tool: 'edit', op: 'mute', steps: [VIDEO()] },
  'edit.audio': {
    title: '🎧 Ovozni MP3 qilish', tool: 'edit', op: 'audio',
    steps: [{ type: 'media', key: 'src', accept: ['video', 'url', 'audio'], ask: '🎬 Video yoki havola yuboring' }],
  },
  'edit.compress': {
    title: '🗜 Siqish', tool: 'edit', op: 'compress',
    steps: [VIDEO(), { type: 'choice', key: 'size', ask: 'Qanchalik?', options: [
      ['720', '720p — sifat yaxshi'], ['480', '480p — juda yengil'], ['tg', '📦 50 MB gacha (Telegram uchun)']] }],
  },
  'edit.logo': {
    title: '🏷 Logo qo‘yish', tool: 'edit', op: 'logo',
    steps: [VIDEO(),
      { type: 'media', key: 'logo', accept: ['photo'], ask: '🏷 Logo rasmini yuboring (shaffof fon uchun PNG ni <b>fayl</b> qilib yuboring)' },
      { type: 'choice', key: 'corner', ask: 'Qaysi burchakka?', cols: 2, options: [
        ['tl', '↖️ Chap tepa'], ['tr', '↗️ O‘ng tepa'], ['bl', '↙️ Chap past'], ['br', '↘️ O‘ng past']] }],
  },
  'edit.text': {
    title: '📝 Matn yozish', tool: 'edit', op: 'text',
    steps: [VIDEO(), { type: 'text', key: 'text', validate: 'text', max: 160, ask: '📝 Videoga qanday matn yozamiz?' },
      { type: 'choice', key: 'place', ask: 'Qayerga?', cols: 3, options: [['top', '⬆️ Tepaga'], ['center', '⏺ O‘rtaga'], ['bottom', '⬇️ Pastga']] }],
  },
  'edit.gif': {
    title: '🎞 GIF', tool: 'edit', op: 'gif',
    steps: [VIDEO(), RANGE('⏱ Qaysi qismi? Masalan <code>0:03-0:08</code> (15 s gacha)', '⏭ Birinchi 6 soniya')],
  },
  'edit.reverse': { title: '⏪ Teskari', tool: 'edit', op: 'reverse', steps: [VIDEO('🎬 Video yuboring (60 s gacha)')] },

  // ---------- ovoz ----------
  'voice.tts': {
    title: '🗣 Matndan ovoz', tool: 'voice', op: 'tts',
    steps: [{ type: 'text', key: 'text', validate: 'text', max: 3500, ask: '📝 Matnni yuboring (3500 belgigacha)' },
      { type: 'choice', key: 'voice', ask: '🎙 Ovoz', cols: 2, options: [
        ['uz_f', '🇺🇿 Madina (ayol)'], ['uz_m', '🇺🇿 Sardor (erkak)'], ['ru_f', '🇷🇺 Svetlana'], ['ru_m', '🇷🇺 Dmitriy'],
        ['en_f', '🇬🇧 Aria'], ['en_m', '🇬🇧 Guy'], ['eleven', '✨ ElevenLabs (pullik)']] },
      { type: 'choice', key: 'rate', ask: 'Tezlik', cols: 3, when: (p) => p.voice !== 'eleven',
        options: [['slow', '🐢 Sekin'], ['normal', 'Oddiy'], ['fast', '⚡ Tez']] }],
  },
  'voice.transcript': {
    title: '📝 Nutqni matnga', tool: 'voice', op: 'transcript',
    note: 'Matn + .srt subtitr fayli keladi (CapCut, Premiere, YouTube uchun).',
    steps: [{ type: 'media', key: 'src', accept: ['video', 'audio', 'url'], ask: '🎬 Video, audio yoki ovozli xabar yuboring' }, LANG],
  },
  'voice.denoise': {
    title: '🧹 Shovqinni tozalash', tool: 'voice', op: 'denoise',
    steps: [{ type: 'media', key: 'src', accept: ['video', 'audio', 'url'], ask: '🎬 Video yoki audio yuboring' }],
  },
  'voice.separate': {
    title: '🎚 Vokal / minus', tool: 'voice', op: 'separate',
    steps: [{ type: 'media', key: 'src', accept: ['audio', 'video', 'url'], ask: '🎵 Qo‘shiqni yuboring (15 daqiqagacha)' },
      { type: 'choice', key: 'part', ask: 'Nima kerak?', options: [['both', '🎤 + 🎼 Ikkalasi'], ['vocals', '🎤 Faqat vokal'], ['music', '🎼 Faqat minus']] }],
  },
  'voice.dub': {
    title: '🌐 Dublyaj', tool: 'voice', op: 'dub',
    note: 'Nutq taniladi → tarjima qilinadi → yangi ovoz bilan o‘qiladi, fon musiqasi saqlanadi.',
    steps: [VIDEO('🎬 Videoni yuboring (15 daqiqagacha)'), { ...LANG, ask: '🗣 Videodagi til?' },
      { type: 'choice', key: 'to', ask: '🌐 Qaysi tilga?', cols: 3, options: [['uz', '🇺🇿 O‘zbek'], ['ru', '🇷🇺 Rus'], ['en', '🇬🇧 Ingliz']] },
      { type: 'choice', key: 'gender', ask: '🎙 Ovoz', options: [['f', '👩 Ayol'], ['m', '👨 Erkak']] }],
  },

  // ---------- AI ----------
  'ai.t2v': {
    title: '🎬 Matndan video', tool: 'ai', op: 't2v', paid: true,
    steps: [{ type: 'text', key: 'prompt', validate: 'text', max: 2000, ask: '✍️ Videoni tasvirlab bering (inglizcha yozsangiz aniqroq chiqadi)' },
      { type: 'choice', key: 'model', ask: '🤖 Model', options: [
        ['seedance', 'Seedance 2.0 — eng yaxshi sifat/narx'], ['kling', 'Kling 3 Pro — kinematografik'], ['veo', 'Veo 3.1 — eng kuchli (qimmat)']] },
      { type: 'choice', key: 'ratio', ask: '📐 Format', cols: 3, options: [['9:16', '📱 9:16'], ['16:9', '🖥 16:9'], ['1:1', '⬛ 1:1']] }],
  },
  'ai.i2v': {
    title: '🎞 Rasmni jonlantirish', tool: 'ai', op: 'i2v', paid: true,
    steps: [{ type: 'media', key: 'src', accept: ['photo'], ask: '🖼 Rasmni yuboring' },
      { type: 'text', key: 'prompt', validate: 'text', max: 2000, skip: '⏭ O‘zi tabiiy harakat bersin', ask: '✍️ Nima harakat bo‘lsin?' },
      { type: 'choice', key: 'model', ask: '🤖 Model', options: [['kling', 'Kling 3 Pro'], ['seedance', 'Seedance 2.0'], ['veo', 'Veo 3.1 (qimmat)']] }],
  },
  'ai.t2i': {
    title: '🎨 Rasm yaratish', tool: 'ai', op: 't2i',
    steps: [{ type: 'text', key: 'prompt', validate: 'text', max: 2000, ask: '✍️ Rasmni tasvirlab bering' },
      { type: 'choice', key: 'model', ask: '🤖 Model', options: [
        ['free', '🆓 FLUX — bepul'], ['nano', '✨ Nano Banana 2 (pullik, matnli rasmlar uchun zo‘r)'], ['flux', '⚡ FLUX schnell (pullik, arzon)']] },
      { type: 'choice', key: 'ratio', ask: '📐 Format', cols: 3, options: [['1:1', '⬛ 1:1'], ['9:16', '📱 9:16'], ['16:9', '🖥 16:9']] }],
  },
  'ai.music': {
    title: '🎼 Musiqa yaratish', tool: 'ai', op: 'music', paid: true,
    steps: [{ type: 'text', key: 'prompt', validate: 'text', max: 1000, ask: '✍️ Qanday musiqa? Masalan: <i>calm lo-fi piano, winter night, 80 bpm</i>' },
      { type: 'choice', key: 'seconds', ask: '⏱ Uzunligi', cols: 4, options: [['15', '15 s'], ['30', '30 s'], ['60', '60 s'], ['120', '2 daq']] }],
  },
  'ai.upscale': {
    title: '✨ Sifatni oshirish', tool: 'ai', op: 'upscale',
    steps: [{ type: 'media', key: 'src', accept: ['photo', 'video', 'url'], ask: '🖼 Rasm yoki video yuboring (rasmni <b>fayl</b> qilib yuborsangiz sifati yo‘qolmaydi)' },
      { type: 'choice', key: 'engine', ask: 'Usul', options: [['free', '🆓 Oddiy (bepul)'], ['ai', '✨ AI — SeedVR (pullik, ancha tiniq)']] }],
  },
  'ai.rembg': {
    title: '✂️ Fonni olib tashlash', tool: 'ai', op: 'rembg',
    steps: [{ type: 'media', key: 'src', accept: ['photo', 'video'], ask: '🖼 Rasm yoki 20 s gacha video yuboring' },
      { type: 'choice', key: 'bg', ask: 'Fon o‘rniga', cols: 2, options: [['none', '🔲 Shaffof (PNG)'], ['white', '⬜ Oq'], ['black', '⬛ Qora'], ['green', '🟩 Yashil (chromakey)']] }],
  },
};

// Menyular: [yozuv, callback_data] qatorlari
export const MENUS = {
  main: {
    text: '🎬 <b>Studio</b> — nima qilamiz?\n\n<i>Fayl yoki havolani to‘g‘ridan-to‘g‘ri tashlasangiz ham bo‘ladi — o‘zim so‘rayman.</i>',
    rows: [
      [['📥 Yuklab olish', 't:dl'], ['💬 Subtitr', 't:sub']],
      [['✂️ Shorts', 't:shorts'], ['🎵 Lirik klip', 't:lyric']],
      [['🎞 Montaj', 'm:edit'], ['🎙 Ovoz', 'm:voice']],
      [['🤖 AI generatsiya', 'm:ai'], ['ℹ️ Yordam', 'm:help']],
      [['📚 Kitoblar (kanalga)', 'w:books'], ['🍿 Kinolar (kanalga)', 'w:films']],
    ],
  },
  edit: {
    text: '🎞 <b>Montaj</b>',
    rows: [
      [['✂️ Kesish', 't:edit.trim'], ['🔗 Birlashtirish', 't:edit.merge']],
      [['📐 Format', 't:edit.aspect'], ['⏩ Tezlik', 't:edit.speed']],
      [['🎵 Musiqa qo‘shish', 't:edit.music'], ['📝 Matn yozish', 't:edit.text']],
      [['🏷 Logo', 't:edit.logo'], ['🗜 Siqish', 't:edit.compress']],
      [['🔇 Ovozsiz', 't:edit.mute'], ['🎧 MP3 ajratish', 't:edit.audio']],
      [['🎞 GIF', 't:edit.gif'], ['⏪ Teskari', 't:edit.reverse']],
      [['⬅️ Orqaga', 'm:main']],
    ],
  },
  voice: {
    text: '🎙 <b>Ovoz</b>',
    rows: [
      [['🗣 Matndan ovoz', 't:voice.tts'], ['📝 Nutqni matnga', 't:voice.transcript']],
      [['🧹 Shovqinni tozalash', 't:voice.denoise'], ['🎚 Vokal / minus', 't:voice.separate']],
      [['🌐 Dublyaj (tarjima ovoz)', 't:voice.dub']],
      [['⬅️ Orqaga', 'm:main']],
    ],
  },
  ai: {
    text: '🤖 <b>AI generatsiya</b>\n💳 — pullik model (fal.ai kaliti kerak), 🆓 — bepul',
    rows: [
      [['💳 Matndan video', 't:ai.t2v'], ['💳 Rasmni jonlantirish', 't:ai.i2v']],
      [['🆓 Rasm yaratish', 't:ai.t2i'], ['💳 Musiqa yaratish', 't:ai.music']],
      [['🆓 Sifatni oshirish', 't:ai.upscale'], ['🆓 Fonni olib tashlash', 't:ai.rembg']],
      [['⬅️ Orqaga', 'm:main']],
    ],
  },
};

/** Yuborilgan fayl turiga mos asboblar (birinchi qadami shu turni qabul qiladiganlar). */
export function toolsFor(type) {
  return Object.entries(WIZARDS)
    .filter(([, w]) => w.steps[0].type === 'media' && w.steps[0].accept.includes(type))
    .map(([id, w]) => [id, w.title]);
}
