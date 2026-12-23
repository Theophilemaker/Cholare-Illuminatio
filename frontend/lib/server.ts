import 'server-only';
import { cache } from 'react';
import type { Site } from './types';

const BACKEND = (process.env.BACKEND_URL || 'http://localhost:8000').replace(/\/$/, '');

/** Public data for server-rendered pages. Never cached, so dashboard changes appear at once. */
export async function get<T>(path: string): Promise<T | null> {
  const r = await fetch(`${BACKEND}/api${path}`, { cache: 'no-store' });
  if (r.status === 404 || r.status === 422) return null;
  if (!r.ok) throw new Error(`The CIMS server answered ${r.status}`);
  return r.json();
}
export const getSite = cache(async () => (await get<Site>('/site'))!);
