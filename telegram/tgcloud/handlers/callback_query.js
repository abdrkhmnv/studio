// Tugmalar:
//   m:<menyu>              — menyu (main, edit, voice, ai, help)
//   t:<asbob>              — asbobni boshlash (tools.js → WIZARDS)
//   c:<sid>:<qadam>:<i>    — tanlov   k:<sid>:<qadam> — o'tkazib yuborish
//   f:<sid>:<qadam>        — ko'p fayl tugadi   x:<sid> — bekor qilish
//   sd:<sid>:<1..9>        — subtitr dizayni (Actions yuborgan tugmalar)
//   sp:<sid>:<auto|top|bottom> — subtitr joylashuvi (eslab qolinadi)
import { api } from 'sdk';
import { isOwner, activeSession, getSession, dropActive, getPos, setPos } from '../lib/store.js';
import { answer, edit, send, showMenu, kb, subtitleKeyboard, esc } from '../lib/ui.js';
import { stepOf, wizardOf, advance, dispatch, limitReason } from '../lib/wizard.js';
import { startWizard, HELP } from '../lib/flow.js';
import { DESIGNS } from '../lib/tools.js';
import { showBooks, toggleBook } from '../lib/books.js';
import { askChannel, showPage, toggleWatched } from '../lib/watch.js';

const POS_NAMES = { auto: 'dizaynga qarab', top: 'tepada', bottom: 'pastda' };

/** Javob berilgan savolni ixcham ko'rinishga keltiradi (tugmalar olib tashlanadi). */
async function markAnswered(chatId, msgId, s, label) {
  const st = stepOf(s);
  const q = String(st?.ask ?? '').split('\n')[0];
  await edit(chatId, msgId, `<b>${wizardOf(s).title}</b>\n${q} → <b>${esc(label)}</b>`);
}

export default async function (query) {
  const data = String(query?.data ?? '');
  const userId = query.from?.id;               // foydalanuvchi faqat update.from orqali aniqlanadi
  if (!userId || !isOwner(userId)) return answer(query.id, 'Ruxsat yo‘q', true);
  const chatId = query.message?.chat?.id ?? userId;
  const msgId = query.message?.message_id ?? 0;
  const [kind, a, b, c] = data.split(':');

  if (kind === 'm') {
    await answer(query.id);
    if (a === 'help') {
      await edit(chatId, msgId, HELP, { reply_markup: kb([[{ text: '⬅️ Orqaga', callback_data: 'm:main' }]]) });
      return;
    }
    await showMenu(chatId, a, msgId);
    return;
  }

  if (kind === 'b') {
    await answer(query.id);
    await showBooks(userId, chatId, a === 'menu' ? -1 : Number(a), msgId);
    return;
  }
  if (kind === 'bt') {
    const marked = await toggleBook(userId, chatId, Number(a), msgId);
    await answer(query.id, marked === null ? 'Noma’lum kitob' : marked ? 'O‘qildi ✅' : 'Belgi olib tashlandi');
    return;
  }

  if (kind === 'w') {
    await answer(query.id);
    if (a === 'post') await askChannel(chatId);
    else await showPage(Number(a), Number(b), chatId, msgId);
    return;
  }
  if (kind === 'wt') {
    const marked = await toggleWatched(Number(a), Number(b), chatId, msgId);
    await answer(query.id, marked === null ? 'Noma’lum' : marked ? 'Ko‘rildi ✅' : 'Belgi olib tashlandi');
    return;
  }

  if (kind === 't') {
    await answer(query.id);
    if (!(await startWizard(userId, chatId, a, msgId))) await send(chatId, 'Noma’lum asbob. /menu');
    return;
  }

  if (kind === 'sd' || kind === 'sp') return subtitle(query, kind, Number(a), b, userId, chatId, msgId);

  const s = await activeSession(userId);
  if (!s || s.id !== Number(a)) {
    await answer(query.id, 'Bu savol eskirgan — /menu', true);
    return;
  }

  if (kind === 'x') {
    await dropActive(userId);
    await answer(query.id, 'Bekor qilindi');
    await edit(chatId, msgId, '✖️ Bekor qilindi.');
    await showMenu(chatId);
    return;
  }

  if (Number(b) !== s.step || s.tool === 'pick') {
    await answer(query.id, 'Bu savolga javob berilgan', false);
    return;
  }
  const st = stepOf(s);

  if (kind === 'c' && st?.type === 'choice') {
    const opt = st.options[Number(c)];
    if (!opt) return answer(query.id, 'Noma’lum tanlov');
    await answer(query.id);
    s.data.params[st.key] = opt[0];
    await markAnswered(chatId, msgId, s, opt[1]);
    await advance(s, chatId, userId);
    return;
  }
  if (kind === 'k' && st?.type === 'text' && st.skip) {
    await answer(query.id);
    s.data.params[st.key] = '';
    await markAnswered(chatId, msgId, s, st.skip);
    await advance(s, chatId, userId);
    return;
  }
  if (kind === 'f' && st?.type === 'media' && st.multi) {
    const n = (s.data.inputs[st.key] || []).length;
    if (n < st.multi.min) return answer(query.id, `Kamida ${st.multi.min} ta kerak`, true);
    await answer(query.id);
    await markAnswered(chatId, msgId, s, `${n} ta`);
    await advance(s, chatId, userId);
    return;
  }
  await answer(query.id, 'Noma’lum amal');
}

async function subtitle(query, kind, sid, value, userId, chatId, msgId) {
  const s = await getSession(sid, userId);
  if (!s || s.tool !== 'sub') return answer(query.id, 'Bu video eskirgan — qaytadan yuboring', true);

  if (kind === 'sp') {
    if (!(value in POS_NAMES)) return answer(query.id, 'Noma’lum joylashuv');
    await setPos(userId, value);
    await answer(query.id, `Subtitr: ${POS_NAMES[value]}`);
    try {
      await api.editMessageReplyMarkup({
        chat_id: chatId, message_id: msgId, reply_markup: kb(subtitleKeyboard(sid, DESIGNS, value)),
      });
    } catch { /* "message is not modified" */ }
    return;
  }

  const n = Number(value);
  if (!(n >= 1 && n <= DESIGNS.length)) return answer(query.id, 'Noma’lum dizayn');
  const busy = await limitReason(userId);
  if (busy) return answer(query.id, busy, true);
  await answer(query.id, `${DESIGNS[n - 1]} — boshladik ✅`);
  const pos = await getPos(userId);
  const status = await send(chatId, `⏳ «${DESIGNS[n - 1]}» dizayni bilan subtitr yozilmoqda…`, {
    reply_parameters: { message_id: s.replyTo, allow_sending_without_reply: true },
  });
  await dispatch(s, { ...s.data.params, phase: 'render', style: String(n), pos }, status?.message_id ?? 0, userId);
}
