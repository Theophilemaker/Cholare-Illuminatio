import 'server-only';
import { cookies } from 'next/headers';
import { cache } from 'react';
import { asLang, loadWords, makeTx, type Words } from './i18n';
import type { Site } from './types';

const BACKEND = (process.env.BACKEND_URL || 'http://localhost:8000').replace(/\/$/, '');

export const getLang = cache(async () => asLang((await cookies()).get('cims_lang')?.value));

/** Public data for server-rendered pages. Never cached, so dashboard changes appear at once. */
export async function get<T>(path: string): Promise<T | null> {
  const lang = await getLang();
  const r = await fetch(`${BACKEND}/api${path}${lang === 'en' ? '' : `${path.includes('?') ? '&' : '?'}lang=${lang}`}`, { cache: 'no-store' });
  if (r.status === 404 || r.status === 422) return null;
  if (!r.ok) throw new Error(`The CIMS server answered ${r.status}`);
  return r.json();
}
/** The same page shows more to a member who is signed in, so the session goes along. */
export async function getMine<T>(path: string): Promise<T | null> {
  const lang = await getLang(); const cookie = (await cookies()).toString();
  const r = await fetch(`${BACKEND}/api${path}${lang === 'en' ? '' : `${path.includes('?') ? '&' : '?'}lang=${lang}`}`, { cache: 'no-store', headers: { cookie } });
  if (r.status === 404 || r.status === 422) return null;
  if (!r.ok) throw new Error(`The CIMS server answered ${r.status}`);
  return r.json();
}
export const getSite = cache(async () => (await get<Site>('/site'))!);
/** Built-in translations, with the corrections that leaders made in the dashboard on top. */
export const getWords = cache(async (): Promise<Words> => {
  const lang = await getLang();
  if (lang === 'en') return {};
  return { ...(await loadWords(lang)), ...((await get<Words>(`/site/interface/${lang}`)) ?? {}) };
});
export const getTx = cache(async () => makeTx(await getLang(), await getWords()));
