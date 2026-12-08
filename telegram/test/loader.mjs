// Node module hook: `sdk`, `sdk/db`, ... importlarini lokal taqlidga yo'naltiradi.
const MAP = {
  sdk: './sdk-mock/index.js',
  'sdk/db': './sdk-mock/db.js',
  'sdk/api': './sdk-mock/api.js',
  'sdk/fetch': './sdk-mock/fetch.js',
};
export async function resolve(specifier, context, next) {
  if (MAP[specifier]) return { url: new URL(MAP[specifier], import.meta.url).href, shortCircuit: true };
  return next(specifier, context);
}
