// VAQTINCHALIK: kanal zayavkalarini yig‘ish va birdaniga qabul qilish (/zayavka).
// Olib tashlash: shu fayl, handlers/chat_join_request.js, schema.js (joinRequests),
// message.js (/zayavka), callback_query.js (jr).
// Bot API eski zayavkalar ro‘yxatini bermaydi: faqat bot admin bo‘lgandan keyin kelganlari yig‘iladi.
import { api, db } from 'sdk';
import { eq, asc } from 'sdk/db';
import { joinRequests } from '../schema.js';
import { now } from './store.js';
import { send, edit, kb, esc } from './ui.js';

export const BATCH = 100;               // bitta bosishda ko‘pi bilan
const TIME_LIMIT_MS = 20000;            // handler uzoq ishlab uzilib qolmasligi uchun

export async function saveRequest(req) {
  const channelId = Number(req?.chat?.id);
  const userId = Number(req?.from?.id);
  if (!channelId || !userId) return;
  await db.insert(joinRequests).values({
    key: `${channelId}:${userId}`, channelId, userId, title: String(req.chat.title ?? ''), createdAt: now(),
  }).onConflictDoNothing().run();
}

const pending = (channelId) => db.$count(joinRequests, eq(joinRequests.channelId, channelId));

const button = (channelId, n) => kb([[{ text: `✅ Hammasini qabul qilish (${n})`, callback_data: `jr:${channelId}` }]]);

export async function showRequests(chatId) {
  const rows = await db.select().from(joinRequests).all();
  if (!rows.length) {
    await send(chatId, 'Yig‘ilgan zayavka yo‘q.\n\nBot kanalda admin bo‘lsin («Obunachi qo‘shish» huquqi bilan). ' +
      'Shundan keyin kelgan zayavkalar yig‘iladi — oldin kelganlarini Telegram botga bermaydi.');
    return;
  }
  const channels = new Map();
  for (const r of rows) {
    const c = channels.get(r.channelId) ?? { title: r.title, n: 0 };
    c.n += 1;
    channels.set(r.channelId, c);
  }
  for (const [channelId, c] of channels) {
    await send(chatId, `📥 <b>${esc(c.title)}</b> — ${c.n} ta zayavka`, { reply_markup: button(channelId, c.n) });
  }
}

const drop = (key) => db.delete(joinRequests).where(eq(joinRequests.key, key)).run();

// Zayavka allaqachon hal bo‘lgan yoki bu odamni qo‘shib bo‘lmaydi — ro‘yxatdan o‘chiriladi
const DEAD = /HIDE_REQUESTER_MISSING|USER_ALREADY_PARTICIPANT|USER_CHANNELS_TOO_MUCH|INPUT_USER_DEACTIVATED|user is deactivated|user not found/i;

export async function approveAll(channelId, chatId, messageId) {
  if (!Number.isInteger(channelId)) return;
  const rows = await db.select().from(joinRequests).where(eq(joinRequests.channelId, channelId))
    .orderBy(asc(joinRequests.createdAt)).limit(BATCH).all();
  const started = Date.now();
  let ok = 0;
  let skipped = 0;
  let problem = '';
  for (const r of rows) {
    if (Date.now() - started > TIME_LIMIT_MS) break;
    try {
      await api.approveChatJoinRequest({ chat_id: channelId, user_id: r.userId });
      ok += 1;
    } catch (err) {
      const why = String(err?.description ?? err?.message ?? err);
      if (!DEAD.test(why)) {
        problem = why;       // huquq yo‘q, flood limit va h.k. — to‘xtaymiz, qolgani saqlanadi
        break;
      }
      skipped += 1;
    }
    await drop(r.key);
  }
  const left = await pending(channelId);
  let text = `✅ Qabul qilindi: <b>${ok}</b>`;
  if (skipped) text += `\nO‘tkazib yuborildi: ${skipped}`;
  if (left) text += `\nQoldi: <b>${left}</b> — tugmani yana bosing.`;
  if (problem) text += `\n⚠️ <code>${esc(problem)}</code>`;
  await edit(chatId, messageId, text, left ? { reply_markup: button(channelId, left) } : {});
}
