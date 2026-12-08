// Database yordamchilari.
import { db } from 'sdk';
import { eq, and, gte, lt, desc } from 'sdk/db';
import { settings, jobs, sessions } from '../schema.js';
import { ADMIN_IDS, SESSION_TTL_SECONDS } from './config.js';

export const now = () => Math.floor(Date.now() / 1000);
export const isOwner = (id) => ADMIN_IDS.includes(Number(id));

export async function getSetting(key) {
  const row = await db.select().from(settings).where(eq(settings.key, key)).get();
  return row?.value ?? null;
}

export async function setSetting(key, value) {
  await db.insert(settings).values({ key, value, updatedAt: now() })
    .onConflictDoUpdate({ target: settings.key, set: { value, updatedAt: now() } }).run();
}

// Subtitr joylashuvi — keyingi videolar uchun ham eslab qolinadi.
export async function getPos(userId) {
  const v = await getSetting(`pos:${Number(userId)}`);
  return ['auto', 'top', 'bottom'].includes(v) ? v : 'auto';
}

export async function setPos(userId, pos) {
  await setSetting(`pos:${Number(userId)}`, pos);
}

// ---------- topshiriqlar ----------
export async function recordJob(userId, tool) {
  await db.insert(jobs).values({ userId: Number(userId), tool, createdAt: now() }).run();
}

export async function jobsSince(userId, sinceTs) {
  return db.$count(jobs, and(eq(jobs.userId, Number(userId)), gte(jobs.createdAt, sinceTs)));
}

// ---------- sessiyalar ----------
function randomTag(n = 10) {
  const abc = 'abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789';
  let s = '';
  for (let i = 0; i < n; i++) s += abc[Math.floor(Math.random() * abc.length)];
  return s;
}

const parse = (row) => (row ? { ...row, data: safeJson(row.data) } : null);

function safeJson(s) {
  try {
    const d = JSON.parse(s || '{}');
    return { inputs: d.inputs ?? {}, params: d.params ?? {} };
  } catch {
    return { inputs: {}, params: {} };
  }
}

/** Yangi sessiya: foydalanuvchining tugallanmagan sessiyalari va eskilari o'chiriladi. */
export async function createSession({ userId, chatId, tool, replyTo = 0, data = { inputs: {}, params: {} } }) {
  await db.delete(sessions).where(and(eq(sessions.userId, Number(userId)), eq(sessions.done, 0))).run();
  await db.delete(sessions).where(lt(sessions.createdAt, now() - SESSION_TTL_SECONDS)).run();
  const r = await db.insert(sessions).values({
    userId: Number(userId), chatId: Number(chatId), tool, key: 'tmp', step: 0, data: JSON.stringify(data),
    replyTo: Number(replyTo) || 0, createdAt: now(), updatedAt: now(),
  }).returning().run();
  const row = Array.isArray(r) ? r[0] : r;
  const key = `${row.id}-${randomTag()}`;
  await db.update(sessions).set({ key }).where(eq(sessions.id, row.id)).run();
  return parse({ ...row, key });
}

/** Foydalanuvchining joriy (tugallanmagan) sessiyasi. */
export async function activeSession(userId) {
  const row = await db.select().from(sessions)
    .where(and(eq(sessions.userId, Number(userId)), eq(sessions.done, 0)))
    .orderBy(desc(sessions.id)).limit(1).get();
  if (!row || now() - row.updatedAt > SESSION_TTL_SECONDS) return null;
  return parse(row);
}

export async function getSession(id, userId) {
  const row = await db.select().from(sessions).where(eq(sessions.id, Number(id))).get();
  if (!row || row.userId !== Number(userId) || now() - row.createdAt > SESSION_TTL_SECONDS) return null;
  return parse(row);
}

export async function saveSession(s, fields = {}) {
  const set = { step: s.step, data: JSON.stringify(s.data), replyTo: Number(s.replyTo) || 0, updatedAt: now(), ...fields };
  await db.update(sessions).set(set).where(eq(sessions.id, s.id)).run();
}

export async function dropActive(userId) {
  const r = await db.delete(sessions).where(and(eq(sessions.userId, Number(userId)), eq(sessions.done, 0))).run();
  return Number(r?.changes ?? 0) > 0;
}
