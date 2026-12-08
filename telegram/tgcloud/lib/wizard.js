// Sehrgar: asbob qadamlarini birma-bir so'raydi, javoblarni yig'adi va GitHub Actions'ga yuboradi.
//
// Tugmalar:
//   c:<sid>:<step>:<i>  — tanlov    k:<sid>:<step> — o'tkazib yuborish
//   f:<sid>:<step>      — ko'p fayl qadami tugadi (✅ Tayyor)    x:<sid> — bekor qilish
import { WIZARDS } from './tools.js';
import { send, edit, kb, rowsFrom, esc } from './ui.js';
import { saveSession, recordJob, jobsSince, getSetting, getPos, now } from './store.js';
import { dispatchJob } from './github.js';
import { JOBS_PER_DAY, MAX_FILE_MB, MAX_TEXT } from './config.js';

export const TOKEN_KEY = 'github_token';

// ---------- kiruvchi fayllar ----------
/** Xabardagi fayl: {type: video|audio|photo, kind: 'tg', src: file_id, size, duration} yoki null. */
export function mediaOf(m) {
  const doc = m.document;
  const mime = String(doc?.mime_type || '');
  let f = null;
  let type = null;
  if (m.video || m.video_note || m.animation) { f = m.video || m.video_note || m.animation; type = 'video'; }
  else if (m.audio || m.voice) { f = m.audio || m.voice; type = 'audio'; }
  else if (Array.isArray(m.photo) && m.photo.length) { f = m.photo.at(-1); type = 'photo'; }
  else if (doc && mime.startsWith('video/')) { f = doc; type = 'video'; }
  else if (doc && mime.startsWith('audio/')) { f = doc; type = 'audio'; }
  else if (doc && mime.startsWith('image/')) { f = doc; type = 'photo'; }
  if (!f?.file_id) return null;
  return { type, kind: 'tg', src: f.file_id, size: Number(f.file_size || 0), duration: Number(f.duration || 0) };
}

export function urlOf(text) {
  const m = /https?:\/\/[^\s<>"']{4,500}/i.exec(String(text ?? ''));
  return m ? m[0] : null;
}

export function tooBig(item) {
  return item.kind === 'tg' && item.size > MAX_FILE_MB * 1024 * 1024;
}

export const TOO_BIG = (item) =>
  `📦 Fayl ${(item.size / 1048576).toFixed(1)} MB — Telegram botlarga ${MAX_FILE_MB} MB dan kattasini bermaydi.\n\n` +
  'Havolasini yuboring (YouTube, Instagram, TikTok, Google Drive…) yoki avval siqib yuboring.';

// ---------- qadamlar ----------
export const wizardOf = (s) => WIZARDS[s?.tool];
export const stepOf = (s) => wizardOf(s)?.steps[s.step];
const active = (st, params) => !st.when || st.when(params);

function progressLabel(s) {
  const wz = wizardOf(s);
  const steps = wz.steps.filter((st) => active(st, s.data.params));
  const idx = steps.indexOf(stepOf(s)) + 1;
  return steps.length > 1 ? ` · ${idx}/${steps.length}` : '';
}

const TYPE_NAMES = { video: 'video', audio: 'audio', photo: 'rasm', url: 'havola' };

/** Joriy qadam savolini chiqaradi. */
export async function prompt(s, chatId, editId = 0) {
  const wz = wizardOf(s);
  const st = stepOf(s);
  let text = `<b>${wz.title}</b>${progressLabel(s)}\n\n`;
  if (s.step === 0 && wz.note) text += `<i>${wz.note}</i>\n\n`;
  text += st.ask;
  const rows = [];
  if (st.type === 'choice') {
    rows.push(...rowsFrom(st.options.map(([, label], i) => [label, `c:${s.id}:${s.step}:${i}`]), st.cols || 1));
  }
  if (st.type === 'text' && st.skip) rows.push([{ text: st.skip, callback_data: `k:${s.id}:${s.step}` }]);
  if (st.type === 'media' && st.multi) {
    const n = (s.data.inputs[st.key] || []).length;
    if (n) text += `\n\n📎 Qabul qilindi: <b>${n}</b> ta`;
    if (n >= st.multi.min) rows.push([{ text: `✅ Tayyor (${n} ta)`, callback_data: `f:${s.id}:${s.step}` }]);
  }
  if (wz.paid && s.step === 0) text += '\n\n💳 <i>Pullik model — fal.ai kaliti kerak (README).</i>';
  rows.push([{ text: '✖️ Bekor qilish', callback_data: `x:${s.id}` }]);
  const extra = { reply_markup: kb(rows) };
  if (editId && (await edit(chatId, editId, text, extra))) return editId;
  const r = await send(chatId, text, extra);
  return r?.message_id ?? 0;
}

/** Keyingi faol qadamga o'tadi; qadamlar tugasa topshiriqni yuboradi. */
export async function advance(s, chatId, userId) {
  const wz = wizardOf(s);
  const prev = s.step;
  s.step += 1;
  while (s.step < wz.steps.length && !active(wz.steps[s.step], s.data.params)) s.step += 1;
  if (s.step >= wz.steps.length) return finish(s, chatId, userId, prev);
  await saveSession(s);
  await prompt(s, chatId);
  return true;
}

/** Fayl/havola qabul qilish (joriy qadam media bo'lsa). */
export async function acceptMedia(s, item, chatId, userId) {
  const st = stepOf(s);
  if (!st || st.type !== 'media' || !st.accept.includes(item.type)) return false;
  const list = s.data.inputs[st.key] || [];
  list.push({ kind: item.kind, src: item.src, type: item.type });
  s.data.inputs[st.key] = list;
  if (st.multi && list.length < st.multi.max) {
    await saveSession(s);
    await prompt(s, chatId);
    return true;
  }
  await advance(s, chatId, userId);
  return true;
}

// ---------- matnni tekshirish ----------
const TIME = String.raw`\d{1,3}(?::\d{1,2}){0,2}(?:[.,]\d+)?`;
const RANGE_RE = new RegExp(String.raw`^\s*(${TIME})\s*[-–—]\s*(${TIME})\s*$`);

export function toSeconds(t) {
  return String(t).replace(',', '.').split(':').reduce((acc, p) => acc * 60 + Number(p), 0);
}

export function normRange(raw) {
  const m = RANGE_RE.exec(String(raw));
  if (!m) return null;
  if (toSeconds(m[2]) <= toSeconds(m[1])) return null;
  return `${m[1].replace(',', '.')}-${m[2].replace(',', '.')}`;
}

/** {value} yoki {error}. */
export function validate(st, raw) {
  const text = String(raw ?? '').trim();
  if (st.validate === 'range') {
    const r = normRange(text);
    return r ? { value: r } : { error: 'Vaqtni shunday yozing: <code>0:15-0:45</code> (boshi-oxiri, oxiri kattaroq bo‘lsin).' };
  }
  if (st.validate === 'ranges') {
    const parts = text.split(/[,;\n]+/).map((x) => x.trim()).filter(Boolean);
    if (!parts.length || parts.length > 10) return { error: '1 tadan 10 tagacha oraliq yozing.' };
    const out = [];
    for (const p of parts) {
      const r = normRange(p);
      if (!r) return { error: `Tushunmadim: <code>${esc(p)}</code>\nMasalan: <code>0:30-1:10, 2:05-2:40</code>` };
      out.push(r);
    }
    return { value: out.join(', ') };
  }
  const max = st.max || MAX_TEXT;
  if (!text) return { error: 'Matn bo‘sh.' };
  if (text.length > max) return { error: `Juda uzun (${text.length} belgi) — ko‘pi bilan ${max}.` };
  return { value: text };
}

export async function acceptText(s, raw, chatId, userId) {
  const st = stepOf(s);
  if (!st || st.type !== 'text') return false;
  const r = validate(st, raw);
  if (r.error) {
    await send(chatId, '⚠️ ' + r.error);
    return true;
  }
  s.data.params[st.key] = r.value;
  await advance(s, chatId, userId);
  return true;
}

// ---------- yuborish ----------
export function startOfDayTashkent(ts) {
  const offset = 5 * 3600;
  return Math.floor((ts + offset) / 86400) * 86400 - offset;
}

export async function limitReason(userId) {
  const ts = now();
  if ((await jobsSince(userId, startOfDayTashkent(ts))) >= JOBS_PER_DAY) {
    return `🚫 Bugungi chegara tugadi (${JOBS_PER_DAY} ta). Ertaga yana.`;
  }
  return null;
}

export async function dispatch(s, params, statusId, userId) {
  const wz = wizardOf(s);
  const token = await getSetting(TOKEN_KEY);
  if (!token) {
    await edit(s.chatId, statusId, '⚙️ Bot hali sozlanmagan — /settoken bilan GitHub tokenini kiriting (README).');
    return false;
  }
  let result;
  try {
    result = await dispatchJob(token, {
      tool: wz.tool,
      op: wz.op || '',
      key: s.key,
      inputs: JSON.stringify(s.data.inputs),
      params: JSON.stringify(params),
      chat_id: s.chatId,
      status_id: statusId,
      reply_to: s.replyTo,
    });
  } catch (err) {
    console.log('dispatch error', err?.code ?? 'network');
    result = { ok: false, status: 0 };
  }
  if (!result.ok) {
    const why = {
      401: 'GitHub token yaroqsiz yoki muddati o‘tgan — /settoken bilan yangilang.',
      403: 'GitHub tokenida ruxsat yetarli emas (Contents: Read and write kerak).',
      404: 'Repo topilmadi yoki token bu repoga ruxsat bermaydi.',
      422: 'Topshiriq juda katta (masalan matn juda uzun).',
    }[result.status] ?? `GitHub bilan bog‘lanib bo‘lmadi (kod ${result.status}). Keyinroq urinib ko‘ring.`;
    await edit(s.chatId, statusId, '❌ ' + why);
    return false;
  }
  await recordJob(userId, wz.tool + (wz.op ? '.' + wz.op : ''));
  return true;
}

/** Qadamlar tugadi. Yuborib bo'lmasa sessiya oxirgi qadamda qoladi — tugmani qayta bosish mumkin. */
export async function finish(s, chatId, userId, lastStep) {
  const wz = wizardOf(s);
  const busy = await limitReason(userId);
  if (busy) {
    s.step = lastStep;
    await saveSession(s);
    await send(chatId, busy + '\nKeyin oxirgi tugmani qayta bosing.');
    return false;
  }
  const status = await send(chatId, `⏳ <b>${wz.title}</b> — navbatga qo‘yildi. Server odatda 20–60 soniyada ishga tushadi…`, {
    reply_parameters: { message_id: s.replyTo, allow_sending_without_reply: true },
  });
  const params = { ...s.data.params, ...(wz.fixed || {}) };
  if (wz.usesPos) params.pos = await getPos(userId);
  const ok = await dispatch(s, params, status?.message_id ?? 0, userId);
  if (ok) {
    await saveSession(s, { done: 1 });
  } else {
    s.step = lastStep;
    await saveSession(s);
  }
  return ok;
}

export const typeName = (t) => TYPE_NAMES[t] ?? t;
