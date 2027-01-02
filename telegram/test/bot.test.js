import { test, beforeEach } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const fetchCalls = [];
let fetchStatus = 204;
globalThis.fetch = async (url, opts) => {
  fetchCalls.push({ url, opts });
  return { status: fetchStatus, ok: fetchStatus >= 200 && fetchStatus < 300, text: async () => '' };
};

const sdk = await import('sdk');
const schema = await import('../tgcloud/schema.js');
const { default: onMessage } = await import('../tgcloud/handlers/message.js');
const { default: onCallback } = await import('../tgcloud/handlers/callback_query.js');
const { default: onJoin } = await import('../tgcloud/handlers/chat_join_request.js');
const W = await import('../tgcloud/lib/wizard.js');
const { WIZARDS, MENUS } = await import('../tgcloud/lib/tools.js');

const OWNER = 5375243478;
const STRANGER = 5550001;
const TOKEN = 'github_pat_' + 'A'.repeat(70);
let msgId = 100;
const realNow = Date.now;
let clock = 0;

const msg = (from, extra) => ({ message_id: ++msgId, chat: { id: from, type: 'private' }, from: { id: from }, ...extra });
const text = (t, from = OWNER) => msg(from, { text: t });
const vid = (size = 5e6) => msg(OWNER, { video: { file_id: 'BAACAgIAAxkBAAIBfakeFILEid' + msgId, file_size: size, duration: 30 } });
const aud = () => msg(OWNER, { audio: { file_id: 'CQACAgIAAxkBAAIBfakeAUDIOid' + msgId, file_size: 3e6, duration: 200 } });
const lastText = () => sdk.apiCalls.filter((c) => ['sendMessage', 'editMessageText'].includes(c.method)).at(-1)?.params.text ?? '';
function btn(prefixOrLabel) {
  for (const c of [...sdk.apiCalls].reverse()) {
    const rows = c.params?.reply_markup?.inline_keyboard;
    if (!rows) continue;
    const b = rows.flat().find((x) => x.callback_data.startsWith(prefixOrLabel) || x.text.includes(prefixOrLabel));
    if (b) return b.callback_data;
  }
  return undefined;
}
async function press(data, messageId = 777, from = OWNER) {
  assert.ok(data, 'tugma topilmadi');
  await onCallback({ id: 'cb' + (++msgId), from: { id: from }, data, message: { message_id: messageId, chat: { id: from } } });
}
const body = (i = -1) => JSON.parse(fetchCalls.at(i).opts.body);
const payload = (i = -1) => body(i).client_payload;
const tick = (sec) => { clock += sec * 1000; };

beforeEach(async () => {
  sdk.__resetDatabase(schema);
  sdk.apiCalls.length = 0;
  fetchCalls.length = 0;
  fetchStatus = 204;
  clock = 0;
  Date.now = () => realNow() + clock;
  await onMessage(text(`/settoken ${TOKEN}`));
  sdk.apiCalls.length = 0;
});

test('fayl turlarini va havolani tanish', () => {
  assert.equal(W.mediaOf({ video: { file_id: 'x'.repeat(20), file_size: 10 } }).type, 'video');
  assert.equal(W.mediaOf({ voice: { file_id: 'x'.repeat(20) } }).type, 'audio');
  assert.equal(W.mediaOf({ photo: [{ file_id: 'small' + 'x'.repeat(20) }, { file_id: 'big' + 'x'.repeat(20) }] }).src.startsWith('big'), true);
  assert.equal(W.mediaOf({ document: { file_id: 'x'.repeat(20), mime_type: 'image/png' } }).type, 'photo');
  assert.equal(W.mediaOf({ document: { file_id: 'x'.repeat(20), mime_type: 'application/pdf' } }), null);
  assert.equal(W.urlOf('qara https://youtu.be/abc123 zo‘r'), 'https://youtu.be/abc123');
});

test('vaqt oraliqlarini tekshirish', () => {
  assert.equal(W.normRange('0:15 – 0:45'), '0:15-0:45');
  assert.equal(W.normRange('1:02:10-1:03:00'), '1:02:10-1:03:00');
  assert.equal(W.normRange('45-15'), null);
  assert.equal(W.validate({ validate: 'ranges' }, '0:30-1:10, 2:05-2:40').value, '0:30-1:10, 2:05-2:40');
  assert.ok(W.validate({ validate: 'ranges' }, '0:30-1:10, salom').error);
  assert.ok(W.validate({ validate: 'text', max: 5 }, 'juda uzun').error);
});

test('begona foydalanuvchi ishlata olmaydi', async () => {
  await onMessage(text('/menu', STRANGER));
  assert.match(lastText(), /shaxsiy/);
  await press('t:dl', 1, STRANGER);
  assert.equal(sdk.apiCalls.at(-1).params.text, 'Ruxsat yo‘q');
  assert.equal(fetchCalls.length, 0);
});

test('menyu → Montaj → Kesish: video + vaqt → topshiriq', async () => {
  await onMessage(text('/menu'));
  assert.match(lastText(), /nima qilamiz/);
  await press('m:edit');
  await press('t:edit.trim');
  assert.match(lastText(), /Kesish/);
  const v = vid();
  await onMessage(v);
  assert.match(lastText(), /Qaysi qismini/);
  await onMessage(text('0:15—0:45'));
  assert.equal(fetchCalls.length, 1);
  assert.equal(fetchCalls[0].url, 'https://api.github.com/repos/abdrkhmnv/studio/dispatches');
  assert.equal(body().event_type, 'studio');
  const p = payload();
  assert.equal(p.tool, 'edit');
  assert.equal(p.op, 'trim');
  assert.deepEqual(JSON.parse(p.inputs), { src: [{ kind: 'tg', src: v.video.file_id, type: 'video' }] });
  assert.deepEqual(JSON.parse(p.params), { range: '0:15-0:45' });
  assert.equal(p.reply_to, v.message_id);
  assert.ok(p.status_id > 0);
  assert.ok(Object.keys(p).length <= 10);
  assert.match(lastText(), /navbatga qo‘yildi/);
});

test('Shorts qo‘lda: shartli qadamlar o‘tkazib yuboriladi', async () => {
  await press('t:shorts');
  await onMessage(text('https://www.youtube.com/watch?v=abc123'));
  await press(btn('✍️ Qo‘lda'));
  await onMessage(text('0:30-1:10, 2:05 - 2:40'));
  assert.match(lastText(), /Format/);                  // count/part so'ralmadi
  await press(btn('xira fon'));
  await press(btn('4 · Ko‘ngilochar'));
  await press(btn('🇺🇿'));
  const p = payload();
  assert.equal(p.tool, 'shorts');
  assert.deepEqual(JSON.parse(p.params), { mode: 'manual', ranges: '0:30-1:10, 2:05-2:40', fit: 'blur', subs: '4', lang: 'uz' });
  assert.equal(JSON.parse(p.inputs).src[0].kind, 'url');
});

test('fayl tashlansa mos asboblar taklif qilinadi → Subtitr → namunalar → dizayn', async () => {
  const v = vid();
  await onMessage(v);
  assert.match(lastText(), /video bilan nima qilamiz/);
  assert.ok(btn('t:sub') && btn('t:edit.merge') && !btn('t:dl') && !btn('t:ai.i2v'));
  await press(btn('t:sub'));
  assert.match(lastText(), /qaysi tilda/);                // video allaqachon olingan
  await press(btn('🇷🇺'));
  let p = payload();
  assert.equal(p.tool, 'subtitle');
  assert.deepEqual(JSON.parse(p.params), { lang: 'ru', phase: 'preview', pos: 'auto' });
  assert.equal(p.reply_to, v.message_id);
  const sid = p.key.split('-')[0];

  await press(`sp:${sid}:top`);
  assert.equal(fetchCalls.length, 1);                      // joylashuv topshiriq emas
  tick(10);
  await press(`sd:${sid}:5`);
  p = payload();
  assert.deepEqual(JSON.parse(p.params), { lang: 'ru', phase: 'render', style: '5', pos: 'top' });
  assert.equal(p.key.split('-')[0], sid);

  // boshqa asbobdan keyin ham dizayn tanlash ishlaydi
  await press('t:voice.tts');
  await onMessage(text('Salom, bu sinov.'));
  await press(btn('Sardor'));
  await press(btn('Oddiy'));
  assert.equal(JSON.parse(payload().params).voice, 'uz_m');
  tick(10);
  await press(`sd:${sid}:1`);
  assert.equal(JSON.parse(payload().params).style, '1');
});

test('Birlashtirish: bir nechta video va «Tayyor»', async () => {
  await press('t:edit.merge');
  await onMessage(vid());
  assert.ok(!btn('✅ Tayyor'));
  await onMessage(vid());
  assert.match(lastText(), /Qabul qilindi: <b>2<\/b>/);
  await press(btn('✅ Tayyor'));
  await press(btn('fade'));
  const p = payload();
  assert.equal(JSON.parse(p.inputs).src.length, 2);
  assert.equal(JSON.parse(p.params).transition, 'fade');
});

test('Lirik klip: o‘tkazib yuborish tugmalari', async () => {
  await press('t:lyric');
  await onMessage(aud());
  await press(btn('k:'));                                  // nom
  await onMessage(text('Qor yog‘adi oq-oppoq\nshahar uxlar jim'));
  await press(btn('To‘liq qo‘shiq'));
  await press(btn('❄️'));
  await press(btn('9:16'));
  await press(btn('🌐'));
  const p = JSON.parse(payload().params);
  assert.equal(p.title, '');
  assert.equal(p.range, '');
  assert.equal(p.season, 'winter');
  assert.equal(p.aspect, '9:16');
  assert.match(p.lyrics, /shahar uxlar jim/);
});

test('noto‘g‘ri tur va katta fayl', async () => {
  await press('t:ai.i2v');
  await onMessage(vid());
  assert.match(lastText(), /rasm kerak edi/);
  await onMessage(vid(50e6));
  assert.match(lastText(), /20 MB/);
  assert.equal(fetchCalls.length, 0);
});

test('token yo‘q bo‘lsa — keyin oxirgi tugmani qayta bosish mumkin', async () => {
  sdk.__resetDatabase(schema);
  await press('t:edit.compress');
  await onMessage(vid());
  const choice = btn('480p');
  await press(choice);
  assert.match(lastText(), /settoken/);
  assert.equal(fetchCalls.length, 0);
  await onMessage(text(`/settoken ${TOKEN}`));
  await press(choice);
  assert.equal(fetchCalls.length, 1);
  assert.equal(JSON.parse(payload().params).size, '480');
});

test('GitHub xatosi foydalanuvchiga tushunarli', async () => {
  fetchStatus = 401;
  await press('t:edit.mute');
  await onMessage(vid());
  assert.match(lastText(), /token yaroqsiz/);
});

test('bekor qilish', async () => {
  await press('t:edit.gif');
  await press(btn('x:'));
  assert.match(lastText(), /nima qilamiz/);
  await onMessage(vid());
  assert.match(lastText(), /video bilan nima qilamiz/);    // sessiya yo'q — taklif chiqadi
});

test('asboblar ta’rifi to‘g‘ri va Python bilan mos', () => {
  const py = (f) => readFileSync(new URL(`../../studio/tools/${f}.py`, import.meta.url), 'utf8');
  const ops = {};
  for (const tool of ['edit', 'voice', 'ai']) {
    ops[tool] = new Set([...py(tool).matchAll(/"(\w+)": \w+[,}]/g)].map((m) => m[1]));
  }
  const tools = new Set([...readFileSync(new URL('../../studio/tools/__init__.py', import.meta.url), 'utf8')
    .matchAll(/"(\w+)": \w+\.run/g)].map((m) => m[1]));
  for (const [id, wz] of Object.entries(WIZARDS)) {
    assert.ok(tools.has(wz.tool), `${id}: python'da ${wz.tool} yo‘q`);
    if (wz.op) assert.ok(ops[wz.tool].has(wz.op), `${id}: python'da ${wz.tool}.${wz.op} yo‘q`);
    assert.ok(wz.steps.length >= 1);
    wz.steps.forEach((st, i) => {
      assert.ok(['media', 'text', 'choice'].includes(st.type), `${id}#${i}`);
      if (st.type === 'choice') assert.ok(st.options.length >= 2, `${id}#${i}`);
      assert.ok(`c:999999:${i}:${(st.options?.length ?? 1) - 1}`.length <= 64);
    });
    assert.ok(`t:${id}`.length <= 64);
  }
  const linked = new Set(Object.values(MENUS).flatMap((m) => m.rows.flat().map(([, d]) => d)));
  for (const id of Object.keys(WIZARDS)) assert.ok(linked.has(`t:${id}`), `${id} menyuda yo‘q`);
});

test('kinolar: forward → 4 ta post kanalga, belgilash va sahifalash', async () => {
  const CHANNEL = -1001234567890;
  const fwd = () => text('salom', OWNER);
  const post = { ...fwd(), forward_origin: { type: 'channel', chat: { id: CHANNEL, title: 'Kinolarim' }, message_id: 1 } };
  await onMessage(text('/films'));
  sdk.apiCalls.length = 0;
  await onMessage(post);
  const posts = sdk.apiCalls.filter((c) => c.params.chat_id === CHANNEL);
  assert.equal(posts.length, 4);
  for (const p of posts) {
    assert.ok(p.params.text.length < 4096);
    for (const b of p.params.reply_markup.inline_keyboard.flat()) assert.ok(b.callback_data.length <= 64);
  }
  const press2 = (data) => onCallback({ id: 'x', from: { id: OWNER }, data, message: { message_id: 5, chat: { id: CHANNEL } } });
  await press2('wt:0:0');
  assert.match(lastText(), /Filmlar<\/b> — 1\/74/);
  await press2('w:0:3');
  assert.match(lastText(), /74\. The Secret Life of Walter Mitty/);
  sdk.apiCalls.length = 0;
  await onCallback({ id: 'y', from: { id: STRANGER }, data: 'wt:0:1', message: { message_id: 5, chat: { id: CHANNEL } } });
  assert.equal(sdk.apiCalls.at(-1).params.text, 'Ruxsat yo‘q');
  await onMessage(post);
  assert.equal(sdk.apiCalls.filter((c) => c.params.chat_id === CHANNEL).length, 0);
});

test('kitoblar: alohida kanalga 7 ta post, 1–100 raqamlash', async () => {
  const CHANNEL = -1009876543210;
  await press('w:books');
  sdk.apiCalls.length = 0;
  await onMessage({ ...text('post'), forward_origin: { type: 'channel', chat: { id: CHANNEL, title: 'Kitoblarim' }, message_id: 1 } });
  const posts = sdk.apiCalls.filter((c) => c.params.chat_id === CHANNEL);
  assert.equal(posts.length, 7);
  assert.match(posts[0].params.text, /1\. Atom odatlar — James Clear/);
  assert.match(posts[6].params.text, /100\. Norvegiya/);
  const last = posts[6].params.reply_markup.inline_keyboard.flat().at(-1);
  assert.equal(last.text, '100');
  await onCallback({ id: 'z', from: { id: OWNER }, data: last.callback_data, message: { message_id: 9, chat: { id: CHANNEL } } });
  assert.match(lastText(), /Badiiy<\/b> — 1\/20/);
  assert.match(lastText(), /✅ 100\./);
});

test('zayavkalar yig‘iladi va faqat egasi birdaniga qabul qiladi', async () => {
  const req = (id) => ({ chat: { id: -100500, title: 'Kanal <1>' }, from: { id } });
  for (const id of [11, 12, 13, 12]) await onJoin(req(id));   // takror zayavka bitta sanaladi

  await onMessage(text('/zayavka'));
  assert.match(lastText(), /Kanal &lt;1&gt;.*3 ta/);

  await press('jr:-100500', 777, STRANGER);
  assert.equal(sdk.apiCalls.filter((c) => c.method === 'approveChatJoinRequest').length, 0);

  await press(btn('jr:'));
  const approved = sdk.apiCalls.filter((c) => c.method === 'approveChatJoinRequest').map((c) => c.params.user_id);
  assert.deepEqual(approved.sort(), [11, 12, 13]);
  assert.match(lastText(), /Qabul qilindi: <b>3<\/b>/);

  sdk.apiCalls.length = 0;
  await onMessage(text('/zayavka'));
  assert.match(lastText(), /zayavka yo‘q/);
});

test('ruxsat xatosida zayavkalar o‘chib ketmaydi', async () => {
  await onJoin({ chat: { id: -100600, title: 'K' }, from: { id: 21 } });
  sdk.apiConfig.failChats.add(-100600);
  try {
    await press('jr:-100600');
    assert.match(lastText(), /Qoldi: <b>1<\/b>/);
  } finally {
    sdk.apiConfig.failChats.delete(-100600);
  }
  await press('jr:-100600');
  assert.match(lastText(), /Qabul qilindi: <b>1<\/b>/);
});
