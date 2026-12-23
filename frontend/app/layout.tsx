import './globals.css';
import type { Metadata, Viewport } from 'next';
import { cookies } from 'next/headers';
import type { CSSProperties, ReactNode } from 'react';
import { PwaBoot } from '@/components/pwa';
import { SiteProvider } from '@/components/ui';
import { asLang } from '@/lib/i18n';
import { getSite } from '@/lib/server';

export async function generateMetadata(): Promise<Metadata> {
  const { identity: i } = await getSite();
  return {
    metadataBase: new URL(process.env.SITE_URL || 'http://localhost:3000'),
    title: { default: `${i.name} – ${i.motto}`, template: `%s – ${i.name}` }, description: i.description, applicationName: 'CIMS',
    icons: { icon: '/icons/favicon-48.png', apple: '/icons/apple-touch-icon.png' }, appleWebApp: { capable: true, title: 'CIMS', statusBarStyle: 'black-translucent' },
  };
}
export async function generateViewport(): Promise<Viewport> {
  return { themeColor: (await getSite()).identity.navy };
}

export default async function Root({ children }: { children: ReactNode }) {
  const [site, jar] = [await getSite(), await cookies()];
  const lang = asLang(jar.get('cims_lang')?.value);
  return (
    <html lang={lang} data-theme={jar.get('cims_theme')?.value === 'dark' ? 'dark' : 'light'} style={{ '--navy': site.identity.navy, '--gold': site.identity.gold } as CSSProperties} suppressHydrationWarning>
      <body><SiteProvider value={{ site, lang }}><PwaBoot />{children}</SiteProvider></body>
    </html>
  );
}
