// VAQTINCHALIK: 2027-yilgi 100 ta kitob checklisti.
// Olib tashlash: shu fayl + message.js (/books), callback_query.js (b, bt), tools.js (menyu tugmasi).
import { getSetting, setSetting } from './store.js';
import { send, edit, kb, esc } from './ui.js';

// [nom, muallif]
export const BOOKS = [
  ['Atom odatlar', 'James Clear'],
  ['Chuqur ish', 'Cal Newport'],
  ['Tez va sekin fikrlash', 'Daniel Kahneman'],
  ['Ta\'sir psixologiyasi', 'Robert Cialdini'],
  ['Emotsional intellekt', 'Daniel Goleman'],
  ['Inson ma\'no izlaydi', 'Viktor Frankl'],
  ['Tafakkur tarzi', 'Carol Dweck'],
  ['Oqim', 'Mihaly Csikszentmihalyi'],
  ['Aniq fikrlash san\'ati', 'Rolf Dobelli'],
  ['Do‘st orttirish va odamlarga ta\'sir ko‘rsatish', 'Dale Carnegie'],
  ['Yetti samarali inson ko‘nikmasi', 'Stephen Covey'],
  ['Qat\'iyat', 'Angela Duckworth'],
  ['Pul psixologiyasi', 'Morgan Housel'],
  ['Odamlar o‘ynaydigan o‘yinlar', 'Eric Berne'],
  ['Yoqtirish jasorati', 'Ichiro Kishimi, Fumitake Koga'],
  ['Iqtisodiyot bir darsda', 'Henry Hazlitt'],
  ['Yalang‘och iqtisodiyot', 'Charles Wheelan'],
  ['Freakonomics', 'Steven Levitt, Stephen Dubner'],
  ['Xalqlar boyligi', 'Adam Smith'],
  ['XXI asrda kapital', 'Thomas Piketty'],
  ['Nega mamlakatlar muvaffaqiyatsizlikka uchraydi?', 'Daron Acemoglu, James Robinson'],
  ['Kambag‘allik iqtisodiyoti', 'Abhijit Banerjee, Esther Duflo'],
  ['Donut iqtisodiyoti', 'Kate Raworth'],
  ['Pulning yuksalishi', 'Niall Ferguson'],
  ['Yashirin iqtisodchi', 'Tim Harford'],
  ['Dunyoviy faylasuflar', 'Robert Heilbroner'],
  ['Asosiy iqtisodiyot', 'Thomas Sowell'],
  ['Buyuk transformatsiya', 'Karl Polanyi'],
  ['Bandlik, foiz va pulning umumiy nazariyasi', 'John Maynard Keynes'],
  ['O‘zgarayotgan dunyo tartibiga oid prinsiplar', 'Ray Dalio'],
  ['Noldan birga', 'Peter Thiel'],
  ['Lean Startup', 'Eric Ries'],
  ['E-Myth Revisited', 'Michael Gerber'],
  ['Yaxshidan buyuklikka', 'Jim Collins'],
  ['Moviy okean strategiyasi', 'W. Chan Kim, Renée Mauborgne'],
  ['Innovator dilemmasi', 'Clayton Christensen'],
  ['Nima uchun boshlading?', 'Simon Sinek'],
  ['O‘lchanadigan natijalar', 'John Doerr'],
  ['Yuqori samarali boshqaruv', 'Andrew Grove'],
  ['Shoe Dog', 'Phil Knight'],
  ['Qiyin narsalarning qiyin tomoni', 'Ben Horowitz'],
  ['Shaxsiy MBA', 'Josh Kaufman'],
  ['Hech qachon murosaga kelmang', 'Chris Voss'],
  ['Haftasiga to‘rt soatlik ish haftasi', 'Timothy Ferriss'],
  ['Abadiy kompaniyalar', 'Jim Collins, Jerry Porras'],
  ['Hukmdor', 'Niccolò Machiavelli'],
  ['Ozodlik haqida', 'John Stuart Mill'],
  ['Davlat', 'Plato'],
  ['Siyosat', 'Aristotle'],
  ['Qullikka eltuvchi yo‘l', 'Friedrich Hayek'],
  ['Totalitarizmning kelib chiqishi', 'Hannah Arendt'],
  ['Diktatorlar qo‘llanmasi', 'Bruce Bueno de Mesquita, Alastair Smith'],
  ['Solih aql', 'Jonathan Haidt'],
  ['Urush san\'ati', 'Sun Tzu'],
  ['Kommunistik manifest', 'Karl Marx, Friedrich Engels'],
  ['Sapiens', 'Yuval Noah Harari'],
  ['Tarix saboqlari', 'Will va Ariel Durant'],
  ['Qurol, mikroblar va po‘lat', 'Jared Diamond'],
  ['Ipak yo‘llari', 'Peter Frankopan'],
  ['Buyuk o‘yin', 'Peter Hopkirk'],
  ['Chingizxon va zamonaviy dunyoning yaratilishi', 'Jack Weatherford'],
  ['Boburnoma', 'Zahiriddin Muhammad Bobur'],
  ['Tarixi Rashidiy', 'Mirzo Muhammad Haydar Dug‘lat'],
  ['Muqaddima', 'Ibn Xaldun'],
  ['SPQR', 'Mary Beard'],
  ['Urushdan keyingi Yevropa', 'Tony Judt'],
  ['Sovuq urush', 'Odd Arne Westad'],
  ['Uchinchi Reyxning yuksalishi va qulashi', 'William L. Shirer'],
  ['Atom bombasining yaratilishi', 'Richard Rhodes'],
  ['1491', 'Charles C. Mann'],
  ['Innovatorlar', 'Walter Isaacson'],
  ['Kod kitobi', 'Simon Singh'],
  ['AI Superpowers', 'Kai-Fu Lee'],
  ['Life 3.0', 'Max Tegmark'],
  ['Ikkinchi mashina davri', 'Erik Brynjolfsson, Andrew McAfee'],
  ['AI davri', 'Henry Kissinger, Eric Schmidt, Daniel Huttenlocher'],
  ['Asosiy algoritm', 'Pedro Domingos'],
  ['Matematik vayronagarchilik qurollari', 'Cathy O\'Neil'],
  ['Axborot', 'James Gleick'],
  ['Chip urushi', 'Chris Miller'],
  ['Jinoyat va jazo', 'Fyodor Dostoyevskiy'],
  ['Aka-uka Karamazovlar', 'Fyodor Dostoyevskiy'],
  ['1984', 'George Orwell'],
  ['Ajib yangi dunyo', 'Aldous Huxley'],
  ['Farengeyt 451', 'Ray Bradbury'],
  ['Dyuna', 'Frank Herbert'],
  ['Marslik', 'Andy Weir'],
  ['Project Hail Mary', 'Andy Weir'],
  ['Graf Monte-Kristo', 'Alexandre Dumas'],
  ['Shutter Island', 'Dennis Lehane'],
  ['Sokin bemor', 'Alex Michaelides'],
  ['Cho‘qintirgan ota', 'Mario Puzo'],
  ['Shamol ortidan yugurib', 'Khaled Hosseini'],
  ['Ming quyosh shu\'lasi', 'Khaled Hosseini'],
  ['Begona', 'Albert Camus'],
  ['Evrilish', 'Franz Kafka'],
  ['Usta va Margarita', 'Mikhail Bulgakov'],
  ['Kichkina shahzoda', 'Antoine de Saint-Exupéry'],
  ['Kitob o‘g‘risi', 'Markus Zusak'],
  ['Norvegiya o‘rmoni', 'Haruki Murakami'],
];

// [yozuv, birinchi indeks, oxirgi indeksdan keyingisi]
export const GROUPS = [
  ['🧠 Psixologiya', 0, 15],
  ['💰 Iqtisodiyot', 15, 30],
  ['💼 Biznes', 30, 45],
  ['🏛 Siyosat', 45, 55],
  ['📜 Tarix', 55, 70],
  ['💻 Texnologiya', 70, 80],
  ['📖 Badiiy', 80, 100],
];

const key = (userId) => `books:${Number(userId)}`;

async function readSet(userId) {
  try {
    return new Set(JSON.parse((await getSetting(key(userId))) || '[]'));
  } catch {
    return new Set();
  }
}

/** Bo'limlar ro'yxati (g < 0) yoki bitta bo'limdagi kitoblar. */
async function view(userId, g) {
  const done = await readSet(userId);
  const count = (from, to) => [...done].filter((i) => i >= from && i < to).length;
  const group = GROUPS[g];
  if (!group) {
    const rows = GROUPS.map(([label, from, to], i) =>
      [{ text: `${label} — ${count(from, to)}/${to - from}`, callback_data: `b:${i}` }]);
    rows.push([{ text: '⬅️ Orqaga', callback_data: 'm:main' }]);
    return { text: `📚 <b>100 ta kitob</b>\nO‘qildi: <b>${done.size}/${BOOKS.length}</b>`, markup: kb(rows) };
  }
  const [label, from, to] = group;
  const items = BOOKS.slice(from, to);
  const list = items.map(([t, a], i) => `${done.has(from + i) ? '✅' : '▫️'} ${from + i + 1}. ${esc(t)} — <i>${esc(a)}</i>`);
  const rows = items.map(([t], i) =>
    [{ text: `${done.has(from + i) ? '✅' : '▫️'} ${from + i + 1}. ${t}`, callback_data: `bt:${from + i}` }]);
  rows.push([{ text: '⬅️ Bo‘limlar', callback_data: 'b:menu' }]);
  return { text: `<b>${label}</b> — ${count(from, to)}/${to - from}\n\n${list.join('\n')}`, markup: kb(rows) };
}

export async function showBooks(userId, chatId, g = -1, messageId = 0) {
  const v = await view(userId, g);
  if (messageId && (await edit(chatId, messageId, v.text, { reply_markup: v.markup }))) return;
  await send(chatId, v.text, { reply_markup: v.markup });
}

/** Belgilash / bekor qilish. Noma'lum raqam bo'lsa null qaytaradi. */
export async function toggleBook(userId, chatId, i, messageId) {
  if (!Number.isInteger(i) || !BOOKS[i]) return null;
  const done = await readSet(userId);
  const marked = !done.has(i);
  if (marked) done.add(i); else done.delete(i);
  await setSetting(key(userId), JSON.stringify([...done]));
  await showBooks(userId, chatId, GROUPS.findIndex(([, from, to]) => i >= from && i < to), messageId);
  return marked;
}
