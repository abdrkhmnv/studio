// Lokal test uchun `sdk` taqlidi: db (query builder), api (yozib boruvchi), EndpointError.
import { DatabaseSync } from 'node:sqlite';
import { SQL, getMeta, createTableSql } from './db.js';

export class EndpointError extends Error {
  constructor(description, parameters = {}) {
    super(description);
    this.name = 'EndpointError';
    this.description = description;
    this.parameters = parameters;
  }
}

export class BotApiError extends Error {
  constructor(method, code, description) {
    super(`api.${method} failed [${code}]: ${description}`);
    this.method = method; this.code = code; this.description = description;
  }
}

let raw = null;

export function __resetDatabase(schemaModule) {
  raw = new DatabaseSync(':memory:');
  for (const t of Object.values(schemaModule)) {
    if (t && typeof t === 'object' && getMeta(t)) for (const s of createTableSql(t)) raw.exec(s);
  }
  return raw;
}
export function __raw() { return raw; }

function exec(sqlObj, mode) {
  const { text, params } = sqlObj.toQuery();
  const stmt = raw.prepare(text);
  if (mode === 'all') return stmt.all(...params).map(normRow);
  if (mode === 'get') { const r = stmt.get(...params); return r ? normRow(r) : undefined; }
  if (mode === 'values') { stmt.setReturnArrays?.(true); return stmt.all(...params); }
  const res = stmt.run(...params);
  return { changes: Number(res.changes), lastInsertRowid: Number(res.lastInsertRowid) };
}

function normRow(r) {
  const o = {};
  for (const [k, v] of Object.entries(r)) o[k] = typeof v === 'bigint' ? Number(v) : v;
  return o;
}

function mapRow(table, r) {
  if (!r) return r;
  const meta = getMeta(table);
  const out = {};
  for (const [key, col] of Object.entries(meta.columns)) out[key] = col.fromDb(r[col.name]);
  return out;
}

function assignments(table, obj) {
  const meta = getMeta(table);
  const chunks = [];
  let first = true;
  for (const [key, value] of Object.entries(obj)) {
    if (value === undefined) continue;
    const col = meta.columns[key];
    if (!col) throw new Error(`Unknown column ${key} in ${meta.name}`);
    if (!first) chunks.push({ text: ', ' });
    first = false;
    chunks.push({ text: `"${col.name}" = ` });
    const v = col.toDbValue(value);
    chunks.push(v instanceof SQL ? { sql: v } : { param: v });
  }
  return chunks;
}

class Select {
  constructor() { this.parts = {}; }
  from(t) { this.t = t; return this; }
  where(c) { this.parts.where = c; return this; }
  orderBy(...o) { this.parts.order = o; return this; }
  limit(n) { this.parts.limit = n; return this; }
  offset(n) { this.parts.offset = n; return this; }
  build() {
    const meta = getMeta(this.t);
    const chunks = [{ text: `SELECT * FROM "${meta.name}"` }];
    if (this.parts.where) chunks.push({ text: ' WHERE ' }, { sql: this.parts.where });
    if (this.parts.order) {
      chunks.push({ text: ' ORDER BY ' });
      this.parts.order.forEach((o, i) => { if (i) chunks.push({ text: ', ' }); chunks.push(o instanceof SQL ? { sql: o } : { ident: o.qualified() }); });
    }
    if (this.parts.limit !== undefined) chunks.push({ text: ' LIMIT ' }, { param: this.parts.limit });
    if (this.parts.offset !== undefined) chunks.push({ text: ' OFFSET ' }, { param: this.parts.offset });
    return new SQL(chunks);
  }
  async all() { return exec(this.build(), 'all').map((r) => mapRow(this.t, r)); }
  async get() { this.parts.limit ??= 1; return mapRow(this.t, exec(this.build(), 'get')); }
}

class Insert {
  constructor(t) { this.t = t; this.conflict = null; this.ret = false; }
  values(v) { this.rows = Array.isArray(v) ? v : [v]; return this; }
  onConflictDoNothing() { this.conflict = { nothing: true }; return this; }
  onConflictDoUpdate(o) { this.conflict = o; return this; }
  returning() { this.ret = true; return this; }
  build() {
    const meta = getMeta(this.t);
    const keys = [...new Set(this.rows.flatMap((r) => Object.keys(r).filter((k) => r[k] !== undefined)))];
    const cols = keys.map((k) => { const c = meta.columns[k]; if (!c) throw new Error(`Unknown column ${k}`); return c; });
    const chunks = [{ text: `INSERT INTO "${meta.name}" (${cols.map((c) => `"${c.name}"`).join(', ')}) VALUES ` }];
    this.rows.forEach((r, i) => {
      if (i) chunks.push({ text: ', ' });
      chunks.push({ text: '(' });
      cols.forEach((c, j) => {
        if (j) chunks.push({ text: ', ' });
        const v = c.toDbValue(r[c.key]);
        chunks.push(v instanceof SQL ? { sql: v } : { param: v });
      });
      chunks.push({ text: ')' });
    });
    if (this.conflict?.nothing) chunks.push({ text: ' ON CONFLICT DO NOTHING' });
    else if (this.conflict) {
      const targets = [].concat(this.conflict.target).map((c) => `"${c.name}"`).join(', ');
      chunks.push({ text: ` ON CONFLICT (${targets}) DO UPDATE SET ` }, ...assignments(this.t, this.conflict.set));
    }
    if (this.ret) chunks.push({ text: ' RETURNING *' });
    return new SQL(chunks);
  }
  async run() { return this.ret ? exec(this.build(), 'all').map((r) => mapRow(this.t, r)) : exec(this.build(), 'run'); }
  async all() { return this.run(); }
  async get() { const r = await this.run(); return Array.isArray(r) ? r[0] : r; }
}

class Update {
  constructor(t) { this.t = t; this.ret = false; }
  set(o) { this.values = o; return this; }
  where(c) { this.cond = c; return this; }
  returning() { this.ret = true; return this; }
  build() {
    const meta = getMeta(this.t);
    const chunks = [{ text: `UPDATE "${meta.name}" SET ` }, ...assignments(this.t, this.values)];
    if (this.cond) chunks.push({ text: ' WHERE ' }, { sql: this.cond });
    if (this.ret) chunks.push({ text: ' RETURNING *' });
    return new SQL(chunks);
  }
  async run() { return this.ret ? exec(this.build(), 'all').map((r) => mapRow(this.t, r)) : exec(this.build(), 'run'); }
}

class Delete {
  constructor(t) { this.t = t; }
  where(c) { this.cond = c; return this; }
  build() {
    const chunks = [{ text: `DELETE FROM "${getMeta(this.t).name}"` }];
    if (this.cond) chunks.push({ text: ' WHERE ' }, { sql: this.cond });
    return new SQL(chunks);
  }
  async run() { return exec(this.build(), 'run'); }
}

export const db = {
  select: () => new Select(),
  insert: (t) => new Insert(t),
  update: (t) => new Update(t),
  delete: (t) => new Delete(t),
  async $count(t, where) {
    const chunks = [{ text: `SELECT COUNT(*) AS c FROM "${getMeta(t).name}"` }];
    if (where) chunks.push({ text: ' WHERE ' }, { sql: where });
    return Number(exec(new SQL(chunks), 'get').c);
  },
  async all(q) { return exec(q, 'all'); },
  async get(q) { return exec(q, 'get'); },
  async run(q) { return exec(q, 'run'); },
  async values(q) { return exec(q, 'values'); },
};

// ---------- Bot API taqlidi ----------
export const apiCalls = [];
export const apiConfig = {
  username: 'kundalik_test_bot',
  menuUrl: 'https://app123.tgcloud.ai/',
  failChats: new Set(),
  chatMenus: new Map(),
};

export const api = new Proxy({}, {
  get(_, method) {
    return async (params = {}) => {
      apiCalls.push({ method, params });
      if (params.chat_id && apiConfig.failChats.has(params.chat_id)) throw new BotApiError(method, 403, 'Forbidden: bot was blocked by the user');
      if (method === 'getMe') return { id: 1, is_bot: true, username: apiConfig.username };
      if (method === 'getChatMenuButton') {
        // Haqiqiy Bot API kabi: chat uchun alohida tugma bo'lmasa — 'default'; umumiy tugma alohida so'raladi.
        if (params.chat_id) return apiConfig.chatMenus.has(params.chat_id) ? { type: 'web_app', text: 'Kundalik', web_app: { url: apiConfig.chatMenus.get(params.chat_id) } } : { type: 'default' };
        return apiConfig.menuUrl ? { type: 'web_app', text: 'Kundalik', web_app: { url: apiConfig.menuUrl } } : { type: 'default' };
      }
      if (method === 'sendMessage') return { message_id: apiCalls.length, chat: { id: params.chat_id }, text: params.text };
      return true;
    };
  },
});

export class InputFile { constructor(bytes, name, opts) { Object.assign(this, { bytes, name, opts }); } }
export const fetch = globalThis.fetch;
