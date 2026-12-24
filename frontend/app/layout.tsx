import './globals.css';
import type { Metadata, Viewport } from 'next';
import { cookies } from 'next/headers';
import type { ReactNode } from 'react';
import { PwaBoot } from '@/components/pwa';
import { ReadingLine } from '@/components/access';
import { ThemeProvider } from '@/components/theme';
import { SiteProvider } from '@/components/ui';
import { COOKIE, htmlData, palette, pickTheme, readLook, standardLook, themeCss } from '@/lib/themes';
import { getLang, getSite, getWords } from '@/lib/server';

async function getLook() {
  const [site, jar] = [await getSite(), await cookies()];
  const look = readLook(jar.get(COOKIE)?.value, standardLook(site.identity), { theme: jar.get('cims_theme')?.value, text: jar.get('cims_text')?.value });
  return { ...look, theme: pickTheme(site.themes, look.theme, site.identity.default_theme)?.code ?? look.theme };
}
export async function generateMetadata(): Promise<Metadata> {
  const { identity: i } = await getSite();
  return {
    metadataBase: new URL(process.env.SITE_URL || 'http://localhost:3000'),
    title: { default: `${i.name} – ${i.motto}`, template: `%s – ${i.name}` }, description: i.description, applicationName: 'CIMS',
    icons: { icon: '/icons/favicon-48.png', apple: '/icons/apple-touch-icon.png' }, appleWebApp: { capable: true, title: 'CIMS', statusBarStyle: 'black-translucent' },
  };
}
export async function generateViewport(): Promise<Viewport> {
  const [{ themes, identity }, look] = [await getSite(), await getLook()]; const t = pickTheme(themes, look.theme, identity.default_theme);
  return { themeColor: t ? palette(t, look.mode === 'dark', identity).primary : identity.navy };
}

export default async function Root({ children }: { children: ReactNode }) {
  const [site, lang, words, look] = [await getSite(), await getLang(), await getWords(), await getLook()];
  return (
    <html lang={lang} {...htmlData(look)} style={{ fontSize: `${look.text}%` }} suppressHydrationWarning>
      {/* The colours come with the first bytes of the page, so a wrong theme never flashes. */}
      <head><style id="cims-theme" dangerouslySetInnerHTML={{ __html: themeCss(site.themes, look, site.identity) }} suppressHydrationWarning /></head>
      <body><SiteProvider site={site} lang={lang} words={words}><ThemeProvider start={look}><PwaBoot />{children}<ReadingLine /></ThemeProvider></SiteProvider></body>
    </html>
  );
}
