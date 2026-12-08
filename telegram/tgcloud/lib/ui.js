// Xabar yuborish/tahrirlash va tugmalar.
import { api } from 'sdk';
import { MENUS } from './tools.js';
import { MENU_BUTTON } from './config.js';

export async function send(chatId, text, extra = {}) {
  return api.sendMessage({
    chat_id: chatId, text, parse_mode: 'HTML', link_preview_options: { is_disabled: true }, ...extra,
  });
}

export async function edit(chatId, messageId, text, extra = {}) {
  if (!messageId) return false;
  try {
    await api.editMessageText({
      chat_id: chatId, message_id: messageId, text, parse_mode: 'HTML',
      link_preview_options: { is_disabled: true }, ...extra,
    });
    return true;
  } catch (err) {
    console.log('edit failed', err?.code ?? 'unknown');
    return false;
  }
}

export async function answer(id, text = '', alert = false) {
  try { await api.answerCallbackQuery({ callback_query_id: id, text, show_alert: alert }); } catch { /* */ }
}

export const kb = (rows) => ({ inline_keyboard: rows });

export function rowsFrom(pairs, cols = 1) {
  const rows = [];
  pairs.forEach(([text, data], i) => {
    const b = { text, callback_data: data };
    if (i % cols === 0) rows.push([b]); else rows.at(-1).push(b);
  });
  return rows;
}

export function menuMarkup(name) {
  const m = MENUS[name] ?? MENUS.main;
  return kb(m.rows.map((r) => r.map(([text, data]) => ({ text, callback_data: data }))));
}

// Pastdagi doimiy "🎬 Menyu" tugmasi
export const replyKeyboard = {
  keyboard: [[{ text: MENU_BUTTON }]], resize_keyboard: true, is_persistent: true,
};

export async function showMenu(chatId, name = 'main', messageId = 0) {
  const m = MENUS[name] ?? MENUS.main;
  if (messageId && (await edit(chatId, messageId, m.text, { reply_markup: menuMarkup(name) }))) return;
  await send(chatId, m.text, { reply_markup: menuMarkup(name) });
}

// Subtitr dizayn tugmalari — studio/tools/subtitle.py dagi design_keyboard() bilan bir xil
export function subtitleKeyboard(sid, designs, pos = 'auto') {
  const POS = { auto: 'Avto', top: '⬆️ Tepada', bottom: '⬇️ Pastda' };
  const rows = rowsFrom(designs.map((d, i) => [`${i + 1} · ${d}`, `sd:${sid}:${i + 1}`]), 2);
  rows.push(Object.entries(POS).map(([k, label]) => ({ text: (k === pos ? '✅ ' : '') + label, callback_data: `sp:${sid}:${k}` })));
  return rows;
}

export const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
