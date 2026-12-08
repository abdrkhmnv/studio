// GitHub Actions'ni repository_dispatch orqali ishga tushirish.
import { fetch } from 'sdk';
import { GITHUB_REPO, DISPATCH_EVENT } from './config.js';

export async function dispatchJob(token, payload) {
  const res = await fetch(`https://api.github.com/repos/${GITHUB_REPO}/dispatches`, {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: 'application/vnd.github+json',
      'X-GitHub-Api-Version': '2022-11-28',
      'User-Agent': 'studio-telegram-bot',
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ event_type: DISPATCH_EVENT, client_payload: payload }),
  });
  if (res.status === 204 || res.ok) return { ok: true };
  return { ok: false, status: res.status };
}

export function looksLikeGithubToken(s) {
  return /^(ghp_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{50,255})$/.test(String(s ?? ''));
}
