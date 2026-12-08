// Umumiy amallar: asbobni boshlash, yordam matni.
import { WIZARDS } from './tools.js';
import { createSession, activeSession, now } from './store.js';
import { prompt, advance } from './wizard.js';
import { PICK_TTL_SECONDS, MAX_FILE_MB } from './config.js';

export const HELP =
  '🎬 <b>Studio</b> — shaxsiy video studiya\n\n' +
  '📥 <b>Yuklab olish</b> — YouTube, Instagram, TikTok… video yoki MP3\n' +
  '💬 <b>Subtitr</b> — 9 ta dizayn, namunalar videongiz ustida\n' +
  '✂️ <b>Shorts</b> — uzun videodan vertikal kliplar (avto / qo‘lda / to‘liq)\n' +
  '🎵 <b>Lirik klip</b> — «Kaset» dizayni, matn karaoke kabi yonadi\n' +
  '🎞 <b>Montaj</b> — kesish, birlashtirish, format, tezlik, musiqa, matn, logo, GIF…\n' +
  '🎙 <b>Ovoz</b> — matndan ovoz (o‘zbekcha ham), matnga o‘girish, shovqin, vokal/minus, dublyaj\n' +
  '🤖 <b>AI</b> — matndan video, rasm, musiqa, sifatni oshirish, fonni olib tashlash\n\n' +
  '💡 Fayl yoki havolani shunchaki tashlang — mos asboblarni o‘zim taklif qilaman.\n' +
  '💡 Natijani botga qayta yuborib, keyingi asbobga ulash mumkin (masalan Shorts → Musiqa).\n' +
  `📏 Telegram orqali fayl ${MAX_FILE_MB} MB gacha; kattasi uchun havola yuboring.\n\n` +
  'Buyruqlar: /menu /cancel /status /id';

export const ADMIN_HELP = '\n\n🔐 /settoken &lt;github_token&gt; — GitHub tokenini saqlash';

/** Asbobni boshlash. Oldin fayl tashlangan bo'lsa (pick) va mos kelsa — birinchi qadam to'ldiriladi. */
export async function startWizard(userId, chatId, id, editId = 0) {
  const wz = WIZARDS[id];
  if (!wz) return false;
  const pick = await activeSession(userId);
  const first = wz.steps[0];
  const pending = pick?.tool === 'pick' && now() - pick.createdAt <= PICK_TTL_SECONDS ? pick.data.inputs.pending?.[0] : null;
  const prefill = pending && first.type === 'media' && first.accept.includes(pending.type);
  const s = await createSession({ userId, chatId, tool: id, replyTo: prefill ? pick.replyTo : 0 });
  if (prefill) {
    s.data.inputs[first.key] = [pending];
    if (first.multi) {
      await prompt(s, chatId, editId);
    } else {
      await advance(s, chatId, userId);
    }
    return true;
  }
  await prompt(s, chatId, editId);
  return true;
}
