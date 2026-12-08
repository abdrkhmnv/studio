// Bot sozlamalari. Tokenlar bu yerda SAQLANMAYDI (GitHub token — /settoken orqali database'da).

// Bot faqat shu Telegram ID(lar) uchun ishlaydi (/id buyrug'i bilan bilib olinadi)
export const ADMIN_IDS = [5375243478];

// Ishlov beradigan GitHub repo va hodisa nomi (.github/workflows/job.yml)
export const GITHUB_REPO = 'abdrkhmnv/studio';
export const DISPATCH_EVENT = 'studio';

// Telegram botlar foydalanuvchi faylini 20 MB gacha yuklab oladi
export const MAX_FILE_MB = 20;
export const MAX_TEXT = 3500;

// Ehtiyot chegaralari (GitHub Actions bepul daqiqalari tejalsin)
export const JOBS_PER_DAY = 150;
export const SESSION_TTL_SECONDS = 24 * 3600;   // subtitr namunalaridan keyin dizaynni shu vaqt ichida tanlash mumkin
export const PICK_TTL_SECONDS = 3600;           // yuborilgan fayl uchun «nima qilamiz?» tugmalari amal qiladi

export const MENU_BUTTON = '🎬 Menyu';
