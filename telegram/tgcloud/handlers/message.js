// Studio bot: xabarlar — buyruqlar, fayllar, havolalar va sehrgar javoblari.
import { api } from 'sdk';
import { looksLikeGithubToken } from '../lib/github.js';
import { now, setSetting, getSetting, isOwner, jobsSince, activeSession, createSession, dropActive } from '../lib/store.js';
import { send, showMenu, replyKeyboard, rowsFrom, kb } from '../lib/ui.js';
import {
  TOKEN_KEY, mediaOf, urlOf, tooBig, TOO_BIG, stepOf, acceptMedia, acceptText, startOfDayTashkent, typeName,
} from '../lib/wizard.js';
import { HELP, ADMIN_HELP } from '../lib/flow.js';
import { toolsFor } from '../lib/tools.js';
import { askChannel, cancelChannel, postToForwarded } from '../lib/lists.js';
import { showRequests } from '../lib/join.js';
import { JOBS_PER_DAY, MENU_BUTTON } from '../lib/config.js';

function parseCommand(text) {
  const m = /^\/([a-zA-Z_]+)(?:@\w+)?(?:\s+(.+))?$/s.exec(String(text ?? '').trim());
  return m ? { name: m[1].toLowerCase(), arg: (m[2] ?? '').trim() } : null;
}

async function command(cmd, message) {
  const chatId = message.chat.id;
  const from = message.from;
  if (cmd.name === 'start' || cmd.name === 'help') {
    await send(chatId, HELP + ADMIN_HELP, { reply_markup: replyKeyboard });
    await showMenu(chatId);
    return;
  }
  if (cmd.name === 'menu') {
    await showMenu(chatId);
    return;
  }
  if (cmd.name === 'films' || cmd.name === 'books') {
    await askChannel(chatId, cmd.name);
    return;
  }
  if (cmd.name === 'zayavka') {
    await showRequests(chatId);
    return;
  }
  if (cmd.name === 'cancel') {
    const waiting = await cancelChannel();
    await send(chatId, (await dropActive(from.id)) || waiting ? '✖️ Bekor qilindi.' : 'Bekor qiladigan narsa yo‘q.');
    return;
  }
  if (cmd.name === 'status') {
    const today = await jobsSince(from.id, startOfDayTashkent(now()));
    await send(chatId, '📊 <b>Holat</b>\n' +
      `GitHub token: ${(await getSetting(TOKEN_KEY)) ? '✅ bor' : '❌ yo‘q — /settoken'}\n` +
      `Bugungi topshiriqlar: ${today}/${JOBS_PER_DAY}`);
    return;
  }
  if (cmd.name === 'settoken') {
    try { await api.deleteMessage({ chat_id: chatId, message_id: message.message_id }); } catch { /* */ }
    if (!looksLikeGithubToken(cmd.arg)) {
      await send(chatId, '❌ Token formati noto‘g‘ri (<code>github_pat_…</code> yoki <code>ghp_…</code>).');
      return;
    }
    await setSetting(TOKEN_KEY, cmd.arg);
    await send(chatId, '✅ GitHub token saqlandi (xabaringiz xavfsizlik uchun o‘chirildi).');
    return;
  }
  await send(chatId, 'Bunday buyruq yo‘q. /help');
}

/** Fayl tashlandi, lekin hech qaysi asbob kutmayapti — mos asboblarni taklif qilamiz. */
async function offerTools(item, message) {
  const chatId = message.chat.id;
  const tools = toolsFor(item.type);
  if (!tools.length) {
    await send(chatId, 'Bu fayl bilan ishlaydigan asbob yo‘q. /menu');
    return;
  }
  const s = await createSession({
    userId: message.from.id, chatId, tool: 'pick', replyTo: message.message_id,
    data: { inputs: { pending: [{ kind: item.kind, src: item.src, type: item.type }] }, params: {} },
  });
  const rows = rowsFrom(tools.map(([id, title]) => [title, `t:${id}`]), 2);
  rows.push([{ text: '✖️ Bekor qilish', callback_data: `x:${s.id}` }]);
  await send(chatId, `📎 Bu ${typeName(item.type)} bilan nima qilamiz?`, {
    reply_markup: kb(rows), reply_parameters: { message_id: message.message_id, allow_sending_without_reply: true },
  });
}

export default async function (message) {
  const chat = message?.chat;
  const from = message?.from;
  if (!chat || chat.type !== 'private' || !from) return;
  const chatId = chat.id;
  const cmd = parseCommand(message.text);

  if (cmd?.name === 'id') {
    await send(chatId, `🆔 Sizning Telegram ID: <code>${from.id}</code>`);
    return;
  }
  if (!isOwner(from.id)) {
    await send(chatId, `⛔ Bu bot shaxsiy.\nSizning ID: <code>${from.id}</code>`);
    return;
  }
  if (cmd) return command(cmd, message);
  if (message.text === MENU_BUTTON) return showMenu(chatId);
  if (await postToForwarded(message)) return;

  const s = await activeSession(from.id);
  const st = s && s.tool !== 'pick' ? stepOf(s) : null;

  // matn kutilayotgan bo'lsa — havola bo'lsa ham matn sifatida olinadi (masalan prompt ichida)
  if (st?.type === 'text' && message.text) {
    await acceptText(s, message.text, chatId, from.id);
    return;
  }

  const url = urlOf(message.text ?? message.caption);
  const item = mediaOf(message) ?? (url ? { type: 'url', kind: 'url', src: url } : null);
  if (item) {
    if (tooBig(item)) {
      await send(chatId, TOO_BIG(item));
      return;
    }
    if (st?.type === 'media' && st.accept.includes(item.type)) {
      if (!s.replyTo) s.replyTo = message.message_id;
      await acceptMedia(s, item, chatId, from.id);
      return;
    }
    if (st?.type === 'media') {
      const want = st.accept.map(typeName).join(' / ');
      await send(chatId, `⚠️ Bu qadamda ${want} kerak edi. Boshqa ish qilmoqchi bo‘lsangiz — /cancel`);
      return;
    }
    await offerTools(item, message);
    return;
  }

  if (st?.type === 'choice') {
    await send(chatId, '👆 Yuqoridagi tugmalardan birini tanlang (yoki /cancel).');
    return;
  }
  if (st?.type === 'media') {
    await send(chatId, `📎 ${st.accept.map(typeName).join(' / ')} yuboring (yoki /cancel).`);
    return;
  }
  await showMenu(chatId);
}

export { mediaOf, urlOf };
