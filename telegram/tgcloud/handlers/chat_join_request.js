// VAQTINCHALIK: kanalga kelgan zayavkani yig‘ib qo‘yadi (qabul qilish — /zayavka).
import { saveRequest } from '../lib/join.js';

export default async function (request) {
  await saveRequest(request);
}
