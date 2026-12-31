// VAQTINCHALIK: kino va kitob checklistlari — egasining kanallariga post qilinadi.
// Olib tashlash: shu fayl + books.js + message.js (/films, /books, forward), callback_query.js (w, wt), tools.js.
import { getSetting, setSetting, now } from './store.js';
import { send, edit, kb, esc } from './ui.js';
import { BOOKS, GROUPS } from './books.js';

const WATCH = [
  ['🎬 Filmlar', [
    'Interstellar — Yulduzlararo',
    'Inception — Boshlanish',
    'Shutter Island — La\'natlangan orol',
    'Dune: Part Two — Dyuna: Ikkinchi qism',
    'Arrival — Tashrif',
    'The Prestige — Prestij',
    'Prisoners — Asirlar',
    'Whiplash — Jazava',
    'The Social Network — Ijtimoiy tarmoq',
    'Everything Everywhere All at Once — Hamma narsa, hamma joyda va birdaniga',
    'Spider-Man: Across the Spider-Verse — O‘rgimchak odam: Koinotlar osha',
    'The Martian — Marslik',
    'Blade Runner 2049 — Tig‘ ustida yuguruvchi 2049',
    'The Matrix — Matritsa',
    'Ex Machina — Mashinadan chiqqan',
    'Edge of Tomorrow — Kelajak ostonasida',
    'Predestination — Taqdiri azal',
    'Annihilation — Yakson bo‘lish',
    '12 Monkeys — 12 maymun',
    'Children of Men — Inson farzandi',
    'Source Code — Dastlabki kod',
    'Minority Report — Ozchilik fikri',
    'Se7en — Yetti',
    'Memento — Eslab qol',
    'Zodiac — Zodiak',
    'Gone Girl — G‘oyib bo‘lgan ayol',
    'Nightcrawler — Tungi muxbir',
    'Sicario — Yollanma qotil',
    'The Departed — Xoinlar',
    'No Country for Old Men — Keksalarga joy yo‘q',
    'The Wolf of Wall Street — Uoll-strit bo‘risi',
    'The Big Short — Pasayishga o‘yin',
    'The Founder — Asoschi',
    'Ford v Ferrari — Ford Ferrariga qarshi',
    'The Shawshank Redemption — Shoushenkdan qochish',
    'The Green Mile — Yashil yo‘lak',
    'Gladiator',
    '1917',
    'The Pianist — Pianinochi',
    'Parasite — Parazitlar',
    'Coherence — Bog‘liqlik',
    'Moon — Oy',
    'Donnie Darko',
    'Upgrade — Yangilanish',
    'Gattaca — Gattaka',
    'Dark City — Zulmat shahri',
    'Timecrimes — Vaqt jinoyatlari',
    'Heat — To‘qnashuv',
    'Memories of Murder — Qotillik xotiralari',
    'The Handmaiden — Xizmatkor qiz',
    'The Invisible Guest — Ko‘rinmas mehmon',
    'I Saw the Devil — Men iblisni ko‘rdim',
    'Wind River — Shamolli daryo',
    'L.A. Confidential — Los-Anjeles sirlari',
    'Hereditary — Meros',
    'The Wailing — Faryod',
    'The Witch — Jodugar',
    'The Others — Boshqalar',
    'It Follows — U ortingdan keladi',
    'About Time — Vaqt haqida',
    'Before Sunrise — Tong otguncha',
    'Past Lives — O‘tgan hayotlar',
    'Pan\'s Labyrinth — Pan labirinti',
    'Logan',
    'The Green Knight — Yashil ritsar',
    'The Truman Show — Truman shousi',
    'Eternal Sunshine of the Spotless Mind — Beg‘ubor ongning mangu nuri',
    'Oldboy',
    'Goodfellas — Yaxshi yigitlar',
    'Catch Me If You Can — Qo‘lingdan kelsa, tut meni',
    'The Imitation Game — Taqlid o‘yini',
    'The Curious Case of Benjamin Button — Benjamin Battonning g‘aroyib hayoti',
    'The Grand Budapest Hotel — Grand Budapesht mehmonxonasi',
    'The Secret Life of Walter Mitty — Uolter Mittining sirli hayoti',
  ]],
  ['📺 Seriallar', [
    'Dark — Zulmat',
    'Breaking Bad — Yo‘ldan ozish',
    'Peaky Blinders — O‘tkir kozirkalar',
    'Severance — Ajralish',
    'The Last of Us — Bizdan qolganlar',
    'Sherlock',
    'The Boys — Yigitlar',
    'Chernobyl — Chernobil',
    'Arcane — Arkeyn',
    'Mr. Robot — Janob Robot',
    'The Penguin — Pingvin',
    'Black Mirror — Qora ko‘zgu',
    'The Expanse — Cheksiz kenglik',
    'Silo — Bunker',
    'Foundation — Asos',
    '3 Body Problem — Uch jism muammosi',
    'Fringe — Chegara ortida',
    'Counterpart — Muqobil',
    'Travelers — Sayohatchilar',
    'Orphan Black — Qora yetim',
    'The OA',
    '12 Monkeys (TV) — 12 maymun',
    'Lost — Yo‘qolganlar',
    'From — Tashqaridan',
    'Twin Peaks — Tvin Piks',
    'True Detective — Haqiqiy izquvar',
    'Mindhunter — Ong ovchisi',
    'Fargo',
    'Better Call Saul — Yaxshisi Solga qo‘ng‘iroq qiling',
    'The Sopranos — Soprano oilasi',
    'The Wire — Tinglov',
    'Ozark',
    'Narcos — Narkobaronlar',
    'Succession — Merosxo‘rlar',
    'The Americans — Amerikaliklar',
    'Band of Brothers — Qurolli birodarlar',
    'The Night Of — O‘sha tun',
    'The Leftovers — Qolganlar',
    'Hannibal — Gannibal',
    'Yellowjackets — Sariq arilar',
    'The Haunting of Hill House — Xill uyidagi arvohlar',
    'Midnight Mass — Yarim tungi ibodat',
    'Archive 81 — 81-arxiv',
    'The Outsider — Begona',
    'The Devil\'s Hour — Iblis soati',
    'Bodies — Jasadlar',
    'Devs — Dasturchilar',
    'Broadchurch — Brodchyorch',
    'Mare of Easttown — Isttaunlik Mer',
    'Black Bird — Qora qush',
    'The Fall — Qulash',
    'Luther — Lyuter',
    'The Sinner — Gunohkor',
    'Evil — Yovuzlik',
    'Kingdom — Qirollik',
    'Alice in Borderland — Alisa chegara yurtida',
    'The Sandman — Qum odam',
    'His Dark Materials — Qorong‘u ibtidolar',
    'Game of Thrones — Taxtlar o‘yini',
    'House of the Dragon — Ajdar xonadoni',
    'Daredevil — Qo‘rqmas',
    'Legion',
    'Invincible — Yengilmas',
    'Watchmen — Posbonlar',
    'Andor',
    'Normal People — Oddiy odamlar',
    'One Day — Bir kun',
  ]],
  ['🍥 Anime', [
    'Attack on Titan — Titanlar hujumi',
    'Death Note — O‘lim daftari',
    'Vinland Saga — Vinland dostoni',
    'Jujutsu Kaisen — Sehrli jang',
    'Fullmetal Alchemist: Brotherhood — Po‘lat alkimyogar: Birodarlik',
    'Monster — Maxluq',
    'Steins;Gate',
    'Code Geass — Geass kodi',
    'Psycho-Pass — Ruhiy pasport',
    'Erased — O‘chirilgan',
    'Cowboy Bebop — Kovboy Bibop',
    'Mob Psycho 100 — Mob Psixo 100',
    'One Punch Man — Bir zarbli odam',
    'Demon Slayer — Iblislar qotili',
    'Chainsaw Man — Arra odam',
    'Frieren: Beyond Journey\'s End — Friren: Safar so‘ngidan keyin',
    'Pluto — Pluton',
    'Cyberpunk: Edgerunners — Kiberpank: Chekkadagilar',
    '86 Eighty-Six — Sakson olti',
    'Made in Abyss — Tubsizlikda yaralgan',
    'The Apothecary Diaries — Dorishunos qiz kundaliklari',
    'Parasyte: The Maxim — Parazit',
    'Tokyo Ghoul — Tokio g‘uli',
    'Berserk (1997)',
    'Neon Genesis Evangelion — Yangi asr Yevangelioni',
    'Samurai Champloo — Samuray Champlu',
    'Dorohedoro',
    'Devilman Crybaby — Yig‘loqi iblis odam',
    'Terror in Resonance — Aks-sado terrori',
    'Baccano! — Shov-shuv',
    'Durarara!!',
    'Odd Taxi — G‘alati taksi',
    '91 Days — 91 kun',
    'Banana Fish — Banan baliq',
    'Black Lagoon — Qora laguna',
    'Heavenly Delusion — Samoviy xayol',
    'Violet Evergarden',
    'Your Lie in April — Apreldagi yolg‘oning',
    'Fate/Zero — Taqdir: Ibtido',
    'Hellsing Ultimate — Xellsing',
    'Great Pretender — Buyuk firibgar',
    'Ergo Proxy — Ergo Proksi',
    'Serial Experiments Lain — Leyn tajribalari',
    'Akudama Drive — Akudama harakati',
    'Perfect Blue — Mukammal moviylik',
    'Paprika',
  ]],
  ['🎥 Hujjatli', [
    'The Social Dilemma — Ijtimoiy tarmoqlar dilemmasi',
    'Inside Job — Ichki ish',
    'The Great Hack — Buyuk xakerlik',
    'AlphaGo',
    'The Last Dance — So‘nggi raqs',
    'Our Planet — Bizning sayyora',
    'The Billion Dollar Code — Milliard dollarlik kod',
    'The Inventor: Out for Blood in Silicon Valley — Ixtirochi: Silikon vodiysidagi qonli o‘yin',
    'Free Solo — Arqonsiz cho‘qqiga',
    'The Deepest Breath — Eng chuqur nafas',
  ]],
];

// Har bir ro'yxat: [sarlavha, bandlar, boshlang'ich raqam]
export const LISTS = [
  ...WATCH.map(([label, items]) => [label, items, 0]),
  ...GROUPS.map(([label, from, to]) => [label, BOOKS.slice(from, to).map(([t, a]) => `${t} — ${a}`), from]),
];

// qaysi buyruq qaysi ro'yxatlarni yuboradi
const BUNDLES = {
  films: WATCH.map((_, i) => i),
  books: GROUPS.map((_, i) => WATCH.length + i),
};

export const PAGE = 20;
const AWAIT_KEY = 'watch:await';
const AWAIT_SECONDS = 600;
const key = (l) => `watch:${l}`;

async function readSet(l) {
  try {
    return new Set(JSON.parse((await getSetting(key(l))) || '[]'));
  } catch {
    return new Set();
  }
}

/** Bitta ro'yxatning bitta sahifasi: matn + raqamli tugmalar. */
async function view(l, page) {
  const [label, items, offset] = LISTS[l];
  const done = await readSet(l);
  const pages = Math.ceil(items.length / PAGE);
  const p = Math.min(Math.max(page, 0), pages - 1);
  const from = p * PAGE;
  const slice = items.slice(from, from + PAGE);
  const lines = slice.map((t, i) => `${done.has(from + i) ? '✅' : '▫️'} ${offset + from + i + 1}. ${esc(t)}`);
  const rows = [];
  slice.forEach((_, i) => {
    const n = from + i;
    const num = offset + n + 1;
    const b = { text: done.has(n) ? `✅ ${num}` : String(num), callback_data: `wt:${l}:${n}` };
    if (i % 5 === 0) rows.push([b]); else rows.at(-1).push(b);
  });
  if (pages > 1) {
    rows.push([
      { text: '⬅️', callback_data: `w:${l}:${(p + pages - 1) % pages}` },
      { text: `${p + 1}/${pages}`, callback_data: `w:${l}:${p}` },
      { text: '➡️', callback_data: `w:${l}:${(p + 1) % pages}` },
    ]);
  }
  return { text: `<b>${label}</b> — ${done.size}/${items.length}\n\n${lines.join('\n')}`, markup: kb(rows) };
}

export async function showPage(l, page, chatId, messageId) {
  if (!LISTS[l] || !Number.isInteger(page)) return;
  const v = await view(l, page);
  await edit(chatId, messageId, v.text, { reply_markup: v.markup });
}

export async function toggleWatched(l, i, chatId, messageId) {
  if (!LISTS[l] || !Number.isInteger(i) || LISTS[l][1][i] === undefined) return null;
  const done = await readSet(l);
  const marked = !done.has(i);
  if (marked) done.add(i); else done.delete(i);
  await setSetting(key(l), JSON.stringify([...done]));
  await showPage(l, Math.floor(i / PAGE), chatId, messageId);
  return marked;
}

/** Kanalni so'rash: keyingi 10 daqiqada kanaldan uzatilgan post kutiladi. */
export async function askChannel(chatId, bundle) {
  if (!BUNDLES[bundle]) return;
  await setSetting(AWAIT_KEY, `${bundle}:${now()}`);
  const what = bundle === 'books' ? 'kitoblar' : 'kinolar';
  await send(chatId, `1) Botni <b>${what}</b> kanalingizga admin qiling (post yozish huquqi bilan).\n` +
    '2) O‘sha kanaldagi istalgan postni shu yerga <b>uzating</b> (forward).\n\nBekor qilish: /cancel');
}

export async function cancelChannel() {
  if (!(await getSetting(AWAIT_KEY))) return false;
  await setSetting(AWAIT_KEY, '');
  return true;
}

/** Kutilayotgan bo'lsa va xabar kanaldan uzatilgan bo'lsa — ro'yxatlarni o'sha kanalga yuboradi. */
export async function postToForwarded(message) {
  const origin = message.forward_origin;
  if (origin?.type !== 'channel') return false;
  const [bundle, since] = String((await getSetting(AWAIT_KEY)) || '').split(':');
  const ids = BUNDLES[bundle];
  if (!ids || now() - Number(since) > AWAIT_SECONDS) return false;
  let sent = 0;
  try {
    for (const l of ids) {
      const v = await view(l, 0);
      await send(origin.chat.id, v.text, { reply_markup: v.markup });
      sent++;
    }
  } catch (err) {
    console.log('channel post failed', err?.code ?? 'unknown');
    await send(message.chat.id, `❌ Kanalga yuborilmadi (${sent}/${ids.length}). Bot adminligini tekshirib, postni yana uzating.`);
    return true;
  }
  await setSetting(AWAIT_KEY, '');
  await send(message.chat.id, `✅ ${sent} ta ro‘yxat «${esc(origin.chat.title)}» kanaliga yuborildi.`);
  return true;
}
