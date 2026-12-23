import type { MetadataRoute } from 'next';
import { get } from '@/lib/server';
export const dynamic = 'force-dynamic';
export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const url = process.env.SITE_URL || 'http://localhost:3000';
  const pages = (await get<{ slug: string; updated_at: string }[]>('/site/page-list')) ?? [];
  return [{ url }, { url: `${url}/register` }, { url: `${url}/documents` }, { url: `${url}/guestbook` }, ...pages.map((p) => ({ url: `${url}/${p.slug}`, lastModified: p.updated_at }))];
}
