import './globals.css';
import type { Metadata, Viewport } from 'next';
import { cookies } from 'next/headers';
import type { CSSProperties, ReactNode } from 'react';
import { PwaBoot } from '@/components/pwa';
import { SiteProvider } from '@/components/ui';
import { asSize, asTheme } from '@/lib/themes';
import { getLang, getSite, getWords } from '@/lib/server';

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
  const [lang, words] = [await getLang(), await getWords()];
  const size = asSize(jar.get('cims_text')?.value);
  return (
    <html lang={lang} data-text={size} data-size={size > 100 ? 'big' : 'normal'} data-theme={asTheme(jar.get('cims_theme')?.value, site.identity.default_theme)} style={{ '--navy': site.identity.navy, '--gold': site.identity.gold, fontSize: `${size}%` } as CSSProperties} suppressHydrationWarning>
      <body><SiteProvider site={site} lang={lang} words={words}><PwaBoot />{children}</SiteProvider></body>
    </html>
  );
}
