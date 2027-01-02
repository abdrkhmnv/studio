// Studio bot — database sxemasi (tgcloud SDK, SQLite). Foreign key ishlatilmaydi.
import { table, integer, text, index, sql } from 'sdk/db';

// Kalit–qiymat sozlamalar (GitHub token, subtitr joylashuvi — kodda emas).
export const settings = table('settings', {
  key:       text('key').primaryKey(),
  value:     text('value').notNull(),
  updatedAt: integer('updated_at').notNull().default(sql`(unixepoch())`),
});

// GitHub'ga yuborilgan topshiriqlar — kunlik chegara va /status uchun.
export const jobs = table('jobs', {
  id:        integer('id').primaryKey({ autoIncrement: true }),
  userId:    integer('user_id').notNull(),
  tool:      text('tool').notNull(),
  createdAt: integer('created_at').notNull().default(sql`(unixepoch())`),
}, (t) => ({
  userTimeIdx: index('idx_jobs_user_time').on(t.userId, t.createdAt),
}));

// Sehrgar sessiyalari: qaysi asbob, nechanchi qadam, yig'ilgan fayllar va tanlovlar.
// done=1 — topshiriq yuborilgan (subtitr dizaynini keyin tanlash uchun saqlanib turadi).
export const sessions = table('sessions', {
  id:        integer('id').primaryKey({ autoIncrement: true }),
  key:       text('key').notNull(),          // "<id>-<tasodifiy>" — Actions kesh kaliti
  userId:    integer('user_id').notNull(),
  chatId:    integer('chat_id').notNull(),
  tool:      text('tool').notNull(),         // tools.js dagi WIZARDS kaliti yoki 'pick'
  step:      integer('step').notNull().default(0),
  data:      text('data').notNull().default('{}'),   // {"inputs": {...}, "params": {...}}
  done:      integer('done').notNull().default(0),
  replyTo:   integer('reply_to').notNull().default(0),
  createdAt: integer('created_at').notNull().default(sql`(unixepoch())`),
  updatedAt: integer('updated_at').notNull().default(sql`(unixepoch())`),
}, (t) => ({
  userIdx: index('idx_sessions_user').on(t.userId, t.done),
}));

// VAQTINCHALIK: kanalga qo‘shilish zayavkalari (lib/join.js).
export const joinRequests = table('join_requests', {
  key:       text('key').primaryKey(),          // "<kanal>:<user>"
  channelId: integer('channel_id').notNull(),
  userId:    integer('user_id').notNull(),
  title:     text('title').notNull().default(''),
  createdAt: integer('created_at').notNull().default(sql`(unixepoch())`),
}, (t) => ({
  channelIdx: index('idx_join_channel').on(t.channelId),
}));
