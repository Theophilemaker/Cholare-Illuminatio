import type { MetadataRoute } from 'next';
import { getSite } from '@/lib/server';

export const dynamic = 'force-dynamic';
export default async function manifest(): Promise<MetadataRoute.Manifest> {
  const { identity: i } = await getSite();
  return {
    id: '/', name: `CIMS – ${i.name}`, short_name: 'CIMS', description: i.description, start_url: '/', scope: '/', display: 'standalone',
    background_color: i.navy, theme_color: i.navy, lang: 'en', categories: ['music', 'productivity'],
    icons: [
      { src: '/icons/icon-192.png', sizes: '192x192', type: 'image/png' }, { src: '/icons/icon-512.png', sizes: '512x512', type: 'image/png' },
      { src: '/icons/maskable-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' }],
    shortcuts: [{ name: 'My Dashboard', url: '/dashboard' }, { name: 'Events', url: '/activities/events' }],
  };
}
