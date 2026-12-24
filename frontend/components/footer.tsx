'use client';
import Link from 'next/link';
import { Mail, MapPin, MessageSquare, Phone } from 'lucide-react';
import type { Word } from '@/lib/i18n';
import { ContactForm, NewsletterForm, Reveal } from './forms';
import { InstallCard } from './pwa';
import { Logo, useSite, useT, useTx } from './ui';

const COLS: [Word, [Word, string][]][] = [
  ['choir', [['story', '/about/our-story'], ['leadership', '/our-choir/leadership'], ['voices', '/our-choir/voices'], ['families', '/our-choir/families'], ['alumni', '/alumni']]],
  ['activities', [['events', '/activities/events'], ['rehearsals', '/activities/rehearsals'], ['performances', '/activities/performances'], ['calendar', '/activities/calendar'], ['news', '/news']]],
  ['resources', [['repertoire', '/music/repertoire'], ['learning', '/music/learning'], ['videos', '/media/videos'], ['gallery', '/media/gallery'], ['documents', '/documents']]],
  ['services', [['login', '/login'], ['membership', '/our-choir/membership'], ['guestbook', '/guestbook'], ['help', '/help'], ['contact', '/contact']]],
];

/** Small on purpose: on a computer everything stands in one row, with one thin line under it. */
export function Footer() {
  const { site } = useSite(); const t = useT(); const tx = useTx(); const { identity: i, contact: c } = site;
  const social = ([['Facebook', c.facebook], ['YouTube', c.youtube], ['Instagram', c.instagram], ['TikTok', c.tiktok], ['WhatsApp', c.whatsapp], ['X', c.x], ['LinkedIn', c.linkedin], ...(c.more_social ?? []).map((x) => [x.title, x.url] as const)] as (readonly [string, string])[]).filter(([, u]) => u);
  const head = 'mb-1.5 font-sans text-sm font-bold text-white'; const line = 'flex items-center gap-2 py-1'; const go = 'underline-offset-4 transition-colors hover:text-gold hover:underline';
  const Place = ({ text, url, label }: { text: string; url: string; label?: string }) => <li className={line}><MapPin size={15} className="shrink-0 text-gold" aria-hidden /><span>{label && <span className="text-white/85">{label} </span>}{url ? <a href={url} target="_blank" rel="noopener noreferrer" className={`underline ${go}`}>{text}</a> : text}</span></li>;
  return (
    <footer className="mt-auto border-t-4 border-gold bg-navy text-sm text-white">
      <div className="wrap grid gap-x-8 gap-y-7 py-7 md:grid-cols-[1fr_1fr] lg:grid-cols-[13rem_minmax(0,1fr)_17.5rem] xl:gap-x-12 big:lg:grid-cols-2">
        <div><span className="top-logo inline-block"><Logo onDark /></span><p className="mt-2.5 font-serif italic">{i.slogan}</p>
          {social.length > 0 && <ul aria-label={tx('Social media')} className="mt-3 flex flex-wrap gap-1.5">{social.map(([n, u]) => <li key={n + u}><a href={u} target="_blank" rel="noopener noreferrer" className="inline-flex min-h-7 items-center rounded-full border border-white/45 px-2.5 text-xs font-semibold transition-colors hover:border-gold hover:text-gold">{n}</a></li>)}</ul>}</div>
        <div className="order-last grid grid-cols-2 gap-x-5 gap-y-5 sm:grid-cols-4 md:col-span-2 lg:order-none lg:col-span-1 big:grid-cols-2 big:lg:order-last big:lg:col-span-2 big:lg:grid-cols-4">{COLS.map(([h, links]) => <nav key={h} aria-label={t(h)}><h2 className={head}>{t(h)}</h2><ul>{links.map(([k, u]) => <li key={k}><Link href={u} className={`inline-block py-1 text-white/85 ${go}`}>{t(k)}</Link></li>)}</ul></nav>)}</div>
        <div><h2 className={head}>{t('connected')}</h2><NewsletterForm />
          <ul className="mt-2">
            {c.email && <li className={line}><Mail size={15} className="shrink-0 text-gold" aria-hidden /><a href={`mailto:${c.email}`} className={`break-all ${go}`}>{c.email}</a></li>}
            {c.phone && <li className={line}><Phone size={15} className="shrink-0 text-gold" aria-hidden /><a href={`tel:${c.phone.replace(/[^+\d]/g, '')}`} className={go}>{c.phone}</a></li>}
            {c.location && <Place text={c.location} url={c.map_url} />}
            {(c.rehearsal_place || c.rehearsal_map_url) && <Place label={tx('We rehearse at')} text={c.rehearsal_place || tx('See the map')} url={c.rehearsal_map_url} />}
          </ul>
          <div className="mt-2.5 flex flex-wrap gap-2"><Reveal title={t('message')} className="inline-flex min-h-8 items-center gap-1.5 rounded-full border border-white/60 px-3 text-xs font-semibold transition-colors hover:border-gold hover:text-gold" label={<><MessageSquare size={14} aria-hidden />{t('message')}</>}><ContactForm /></Reveal><InstallCard /></div></div>
      </div>
      <div className="border-t border-white/15"><div className="wrap flex flex-wrap items-center justify-between gap-x-6 gap-y-1 py-3 text-xs sm:pr-24">
        <p>© {new Date().getFullYear()} {site.footer.copyright}</p>
        <ul className="flex flex-wrap gap-x-5">{([['privacy', '/privacy'], ['terms', '/terms'], ['sitemap', '/site-map']] as const).map(([k, h]) => <li key={k}><Link href={h} className={`inline-block py-1.5 ${go}`}>{t(k)}</Link></li>)}</ul></div></div>
    </footer>
  );
}
