// Lokal test uchun `sdk/db` taqlidi (node:sqlite asosida).
// Faqat loyihada ishlatiladigan API qismi amalga oshirilgan. Production'da
// tgcloud runtime o'zining haqiqiy `sdk/db` modulini beradi.

const META = Symbol('tableMeta');

// ---------- SQL fragmentlari ----------
export class SQL {
  constructor(chunks = []) { this.chunks = chunks; }
  append(...more) { this.chunks.push(...more); return this; }
  toQuery() {
    let text = '';
    const params = [];
    const walk = (chunks) => {
      for (const c of chunks) {
        if (c.text !== undefined) text += c.text;
        else if (c.ident) text += c.ident;
        else if (c.sql) walk(c.sql.chunks);
        else if ('param' in c) { text += '?'; params.push(toDb(c.param)); }
      }
    };
    walk(this.chunks);
    return { text, params };
  }
  where() { return this; }
}

function toDb(v) {
  if (v === undefined) return null;
  if (typeof v === 'boolean') return v ? 1 : 0;
  if (v instanceof Date) return Math.floor(v.getTime() / 1000);
  if (v !== null && typeof v === 'object' && !(v instanceof Uint8Array)) return JSON.stringify(v);
  return v;
}

function chunkFor(value) {
  if (value instanceof SQL) return { sql: value };
  if (value instanceof Column) return { ident: value.qualified() };
  return { param: value };
}

export function sql(strings, ...values) {
  const chunks = [];
  strings.forEach((s, i) => {
    chunks.push({ text: s });
    if (i < values.length) chunks.push(chunkFor(values[i]));
  });
  return new SQL(chunks);
}
sql.raw = (s) => new SQL([{ text: s }]);

// ---------- Ustunlar ----------
class Column {
  constructor(name, type, opts = {}) {
    this.name = name; this.type = type; this.mode = opts.mode ?? null;
    this.pk = false; this.auto = false; this.isNotNull = false; this.isUnique = false;
    this.hasDefault = false; this.defaultValue = undefined; this.table = null;
  }
  primaryKey(o = {}) { this.pk = true; this.auto = Boolean(o.autoIncrement); return this; }
  notNull() { this.isNotNull = true; return this; }
  unique() { this.isUnique = true; return this; }
  default(v) { this.hasDefault = true; this.defaultValue = v; return this; }
  references() { throw new Error('Foreign keys are not supported'); }
  qualified() { return `"${this.table}"."${this.name}"`; }
  fromDb(v) {
    if (v === null || v === undefined) return v ?? null;
    if (this.mode === 'boolean') return Boolean(v);
    if (this.mode === 'json') { try { return JSON.parse(v); } catch { return v; } }
    if (this.mode === 'timestamp') return new Date(Number(v) * 1000);
    if (typeof v === 'bigint') return Number(v);
    return v;
  }
  toDbValue(v) { return v instanceof SQL ? v : toDb(v); }
}

export const integer = (name, opts) => new Column(name, 'INTEGER', opts);
export const text = (name, opts) => new Column(name, 'TEXT', opts);
export const real = (name, opts) => new Column(name, 'REAL', opts);
export const float = real;
export const numeric = (name, opts) => new Column(name, 'NUMERIC', opts);
export const blob = (name, opts) => new Column(name, 'BLOB', opts);
export const boolean = (name) => new Column(name, 'INTEGER', { mode: 'boolean' });
export const json = (name) => new Column(name, 'TEXT', { mode: 'json' });

function makeIndex(kind) {
  return (name) => ({ on: (...cols) => ({ kind, name, cols, where() { return this; } }) });
}
export const index = makeIndex('index');
export const uniqueIndex = makeIndex('unique');
export const unique = makeIndex('unique');
export const check = () => ({ kind: 'check' });

export function table(name, columns, extras) {
  const t = { [META]: { name, columns: {}, indexes: [] } };
  for (const [key, col] of Object.entries(columns)) {
    col.table = name; col.key = key;
    t[key] = col; t[META].columns[key] = col;
  }
  if (extras) t[META].indexes = Object.values(extras(t)).filter((x) => x.kind !== 'check');
  t.strict = () => t; t.withoutRowid = () => t; t.deprecated = () => t;
  return t;
}

export function getMeta(t) { return t[META]; }

export function createTableSql(t) {
  const m = t[META];
  const cols = Object.values(m.columns).map((c) => {
    let s = `"${c.name}" ${c.type}`;
    if (c.pk) s += ' PRIMARY KEY' + (c.auto ? ' AUTOINCREMENT' : '');
    if (c.isNotNull) s += ' NOT NULL';
    if (c.isUnique) s += ' UNIQUE';
    if (c.hasDefault) {
      const d = c.defaultValue;
      if (d instanceof SQL) s += ` DEFAULT ${d.toQuery().text}`;
      else if (typeof d === 'string') s += ` DEFAULT '${d.replace(/'/g, "''")}'`;
      else s += ` DEFAULT ${toDb(d)}`;
    }
    return s;
  });
  const stmts = [`CREATE TABLE IF NOT EXISTS "${m.name}" (${cols.join(', ')})`];
  for (const ix of m.indexes) {
    stmts.push(`CREATE ${ix.kind === 'unique' ? 'UNIQUE ' : ''}INDEX IF NOT EXISTS "${ix.name}" ON "${m.name}" (${ix.cols.map((c) => `"${c.name}"`).join(', ')})`);
  }
  return stmts;
}

// ---------- Operatorlar ----------
function operand(col, v) {
  if (v instanceof Column || v instanceof SQL) return chunkFor(v);
  return { param: col instanceof Column && col.mode === 'boolean' ? (v ? 1 : 0) : v };
}
const binary = (op) => (a, b) => new SQL([chunkFor(a), { text: ` ${op} ` }, operand(a, b)]);
export const eq = binary('=');
export const ne = binary('<>');
export const gt = binary('>');
export const gte = binary('>=');
export const lt = binary('<');
export const lte = binary('<=');
export const like = binary('LIKE');
export const notLike = binary('NOT LIKE');
export const isNull = (a) => new SQL([chunkFor(a), { text: ' IS NULL' }]);
export const isNotNull = (a) => new SQL([chunkFor(a), { text: ' IS NOT NULL' }]);
function join(op, conds) {
  const list = conds.filter(Boolean);
  if (!list.length) return undefined;
  const chunks = [{ text: '(' }];
  list.forEach((c, i) => { if (i) chunks.push({ text: ` ${op} ` }); chunks.push({ sql: c }); });
  chunks.push({ text: ')' });
  return new SQL(chunks);
}
export const and = (...c) => join('AND', c);
export const or = (...c) => join('OR', c);
export const not = (c) => new SQL([{ text: 'NOT (' }, { sql: c }, { text: ')' }]);
export const between = (a, x, y) => new SQL([chunkFor(a), { text: ' BETWEEN ' }, operand(a, x), { text: ' AND ' }, operand(a, y)]);
export const notBetween = (a, x, y) => new SQL([chunkFor(a), { text: ' NOT BETWEEN ' }, operand(a, x), { text: ' AND ' }, operand(a, y)]);
function list(a, arr, op) {
  const chunks = [chunkFor(a), { text: ` ${op} (` }];
  arr.forEach((v, i) => { if (i) chunks.push({ text: ', ' }); chunks.push(operand(a, v)); });
  chunks.push({ text: ')' });
  return new SQL(chunks);
}
export const inArray = (a, arr) => (arr.length ? list(a, arr, 'IN') : sql`0`);
export const notInArray = (a, arr) => (arr.length ? list(a, arr, 'NOT IN') : sql`1`);
export const asc = (a) => new SQL([chunkFor(a), { text: ' ASC' }]);
export const desc = (a) => new SQL([chunkFor(a), { text: ' DESC' }]);
const agg = (fn) => (a) => new SQL([{ text: `${fn}(` }, a ? chunkFor(a) : { text: '*' }, { text: ')' }]);
export const count = agg('COUNT');
export const sum = agg('SUM');
export const avg = agg('AVG');
export const min = agg('MIN');
export const max = agg('MAX');
