// VAQTINCHALIK: kino va kitob checklistlari — egasining kanallariga post qilinadi.
// Olib tashlash: shu fayl + books.js + message.js (/films, /books, forward), callback_query.js (w, wt), tools.js.
import { getSetting, setSetting, now } from './store.js';
import { send, edit, kb, esc } from './ui.js';
import { BOOKS, GROUPS } from './books.js';

const WATCH = [
  ['🎬 Filmlar', [
    'Interstellar',
    'Inception',
    'Shutter Island',
    'Dune: Part Two',
    'Arrival',
    'The Prestige',
    'Prisoners',
    'Whiplash',
    'The Social Network',
    'Everything Everywhere All at Once',
    'Spider-Man: Across the Spider-Verse',
    'The Martian',
    'Blade Runner 2049',
    'The Matrix',
    'Ex Machina',
    'Edge of Tomorrow',
    'Predestination',
    'Annihilation',
    '12 Monkeys',
    'Children of Men',
    'Source Code',
    'Minority Report',
    'Se7en',
    'Memento',
    'Zodiac',
    'Gone Girl',
    'Nightcrawler',
    'Sicario',
    'The Departed',
    'No Country for Old Men',
    'The Wolf of Wall Street',
    'The Big Short',
    'The Founder',
    'Ford v Ferrari',
    'The Shawshank Redemption',
    'The Green Mile',
    'Gladiator',
    '1917',
    'The Pianist',
    'Parasite',
    'Coherence',
    'Moon',
    'Donnie Darko',
    'Upgrade',
    'Gattaca',
    'Dark City',
    'Timecrimes',
    'Heat',
    'Memories of Murder',
    'The Handmaiden',
    'The Invisible Guest',
    'I Saw the Devil',
    'Wind River',
    'L.A. Confidential',
    'Hereditary',
    'The Wailing',
    'The Witch',
    'The Others',
    'It Follows',
    'About Time',
    'Before Sunrise',
    'Past Lives',
    'Pan\'s Labyrinth',
    'Logan',
    'The Green Knight',
    'The Truman Show',
    'Eternal Sunshine of the Spotless Mind',
    'Oldboy',
    'Goodfellas',
    'Catch Me If You Can',
    'The Imitation Game',
    'The Curious Case of Benjamin Button',
    'The Grand Budapest Hotel',
    'The Secret Life of Walter Mitty',
  ]],
  ['📺 Seriallar', [
    'Dark',
    'Breaking Bad',
    'Peaky Blinders',
    'Severance',
    'The Last of Us',
    'Sherlock',
    'The Boys',
    'Chernobyl',
    'Arcane',
    'Mr. Robot',
    'The Penguin',
    'Black Mirror',
    'The Expanse',
    'Silo',
    'Foundation',
    '3 Body Problem',
    'Fringe',
    'Counterpart',
    'Travelers',
    'Orphan Black',
    'The OA',
    '12 Monkeys (TV)',
    'Lost',
    'From',
    'Twin Peaks',
    'True Detective',
    'Mindhunter',
    'Fargo',
    'Better Call Saul',
    'The Sopranos',
    'The Wire',
    'Ozark',
    'Narcos',
    'Succession',
    'The Americans',
    'Band of Brothers',
    'The Night Of',
    'The Leftovers',
    'Hannibal',
    'Yellowjackets',
    'The Haunting of Hill House',
    'Midnight Mass',
    'Archive 81',
    'The Outsider',
    'The Devil\'s Hour',
    'Bodies',
    'Devs',
    'Broadchurch',
    'Mare of Easttown',
    'Black Bird',
    'The Fall',
    'Luther',
    'The Sinner',
    'Evil',
    'Kingdom',
    'Alice in Borderland',
    'The Sandman',
    'His Dark Materials',
    'Game of Thrones',
    'House of the Dragon',
    'Daredevil',
    'Legion',
    'Invincible',
    'Watchmen',
    'Andor',
    'Normal People',
    'One Day',
  ]],
  ['🍥 Anime', [
    'Attack on Titan',
    'Death Note',
    'Vinland Saga',
    'Jujutsu Kaisen',
    'Fullmetal Alchemist: Brotherhood',
    'Monster',
    'Steins;Gate',
    'Code Geass',
    'Psycho-Pass',
    'Erased',
    'Cowboy Bebop',
    'Mob Psycho 100',
    'One Punch Man',
    'Demon Slayer',
    'Chainsaw Man',
    'Frieren: Beyond Journey\'s End',
    'Pluto',
    'Cyberpunk: Edgerunners',
    '86 Eighty-Six',
    'Made in Abyss',
    'The Apothecary Diaries',
    'Parasyte: The Maxim',
    'Tokyo Ghoul',
    'Berserk (1997)',
    'Neon Genesis Evangelion',
    'Samurai Champloo',
    'Dorohedoro',
    'Devilman Crybaby',
    'Terror in Resonance',
    'Baccano!',
    'Durarara!!',
    'Odd Taxi',
    '91 Days',
    'Banana Fish',
    'Black Lagoon',
    'Heavenly Delusion',
    'Violet Evergarden',
    'Your Lie in April',
    'Fate/Zero',
    'Hellsing Ultimate',
    'Great Pretender',
    'Ergo Proxy',
    'Serial Experiments Lain',
    'Akudama Drive',
    'Perfect Blue',
    'Paprika',
  ]],
  ['🎥 Hujjatli', [
    'The Social Dilemma',
    'Inside Job',
    'The Great Hack',
    'AlphaGo',
    'The Last Dance',
    'Our Planet',
    'The Billion Dollar Code',
    'The Inventor: Out for Blood in Silicon Valley',
    'Free Solo',
    'The Deepest Breath',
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
