'use client';
import { mapLink } from '@/lib/links';
import { useState, type CSSProperties } from 'react';
import Link from 'next/link';
import { Code2, ExternalLink, Mail, MapPin, MessageSquare, Phone } from 'lucide-react';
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

/** The colour of each network, and the colour of the letter on it. */
const BRAND: Record<string, [string, string]> = { facebook: ['#1877f2', '#fff'], youtube: ['#e00000', '#fff'], instagram: ['#c2307c', '#fff'], tiktok: ['#111111', '#fff'], whatsapp: ['#25d366', '#06281a'], x: ['#ffffff', '#111'], linkedin: ['#0a66c2', '#fff'], audiomack: ['#ffa200', '#1b1200'], soundcloud: ['#ff5500', '#1b0900'], boomplay: ['#00c8d7', '#04272a'], spotify: ['#1ed760', '#06281a'], 'apple music': ['#e0244e', '#fff'], deezer: ['#a238ff', '#fff'], telegram: ['#229ed9', '#04202c'], threads: ['#111111', '#fff'], pinterest: ['#bd081c', '#fff'], snapchat: ['#fffc00', '#111'] };
/** The first letter. Two networks with the same letter get two letters, so that nobody has to guess. */
const letters = (n: string, all: string[]) => { const a = [...n.trim()]; const up = a[0]?.toUpperCase() ?? ''; return all.filter((x) => x.trim()[0]?.toUpperCase() === up).length > 1 ? up + (a[1] ?? '').toLowerCase() : up; };
function Networks({ list }: { list: (readonly [string, string])[] }) {
  const tx = useTx(); const [more, setMore] = useState(false); const names = list.map(([n]) => n); const show = more || list.length <= 14 ? list : list.slice(0, 13);
  return <div className="mt-5 flex flex-wrap items-center gap-x-5 gap-y-2.5 border-t border-white/15 pt-4"><h2 className="font-sans text-lg font-bold text-white">{tx('Follow us')}</h2><ul aria-label={tx('Social media')} className="flex flex-wrap gap-2">{show.map(([n, u]) => { const [bg, ink] = BRAND[n.trim().toLowerCase()] ?? ['#ffd15c', '#071c46']; return <li key={n + u}><a href={u} target="_blank" rel="noopener noreferrer" aria-label={n} data-tip={n} className="foot-dot" style={{ '--hover': bg, '--on': ink } as CSSProperties}><span aria-hidden>{letters(n, names)}</span></a></li>; })}
    {show.length < list.length && <li><button type="button" className="foot-dot" style={{ '--hover': '#22345f', '--on': '#fff' } as CSSProperties} aria-label={tx('Show all networks')} data-tip={tx('Show all networks')} onClick={() => setMore(true)}><span aria-hidden>+{list.length - show.length}</span></button></li>}</ul></div>;
}
const HOVER = ['#ffd15c', '#8fd8ff', '#9af0b8', '#ffb3d1'];

/** Small on purpose: on a computer everything stands in one row, with one thin line under it. */
export function Footer() {
  const { site } = useSite(); const t = useT(); const tx = useTx(); const { identity: i, contact: c } = site; const f = site.footer; const devs = ([[f.developer_name, f.developer_url], [f.developer2_name, f.developer2_url], [f.developer3_name, f.developer3_url]] as const).filter(([n]) => n?.trim());
  const social = ([['Facebook', c.facebook], ['YouTube', c.youtube], ['Instagram', c.instagram], ['TikTok', c.tiktok], ['WhatsApp', c.whatsapp], ['X', c.x], ['LinkedIn', c.linkedin], ...(c.more_social ?? []).map((x) => [x.title, x.url] as const)] as (readonly [string, string])[]).filter(([, u]) => u);
  const head = 'mb-1.5 font-sans text-lg font-bold text-white'; const line = 'flex items-start gap-2 py-1 [&>svg]:mt-[.2rem]'; const go = 'foot-link'; const color = (h: string, i = 0) => ({ '--hover': h, '--i': i }) as CSSProperties;
  const Place = ({ text, url, label }: { text: string; url: string; label?: string }) => <li className={line}><MapPin size={18} className="shrink-0 text-gold" aria-hidden /><span>{label && <span className="block text-white/85">{label}</span>}{url ? <a href={url} target="_blank" rel="noopener noreferrer" className={go}>{text}</a> : text}</span></li>;
  return (
    <footer className="site-foot mt-auto border-t-4 border-gold bg-navy text-base text-white">
      <div className="wrap grid gap-x-10 gap-y-6 pb-5 pt-7 md:grid-cols-2 xl:grid-cols-[18.5rem_minmax(0,1fr)_19rem] big:xl:grid-cols-2">
        <div className="foot-in" style={color(HOVER[0], 0)}><span className="top-logo inline-block"><Logo onDark /></span><p className="mt-3 font-serif italic">{i.slogan}</p>
          {devs.length > 0 && <div className="mt-3 flex items-start gap-2"><Code2 size={18} className="mt-[.2rem] shrink-0 text-gold" aria-hidden /><div className="min-w-0 [overflow-wrap:anywhere]"><p className="text-sm text-white/85">{tx('Developed by')}</p><ul className="space-y-1">{devs.map(([n, u]) => <li key={n} className="flex flex-wrap items-baseline gap-x-2"><strong className="font-semibold">{n}</strong>{u && <a href={u} target="_blank" rel="noopener noreferrer" className={`whitespace-nowrap py-0.5 text-gold ${go}`}>{tx('Portfolio')}<span className="sr-only">: {n}</span><ExternalLink size={14} className="ml-1 inline align-[-.1em]" aria-hidden /></a>}</li>)}</ul></div></div>}</div>
        <div className="order-last md:col-span-2 xl:order-none xl:col-span-1 big:xl:order-last big:xl:col-span-2"><div className="grid grid-cols-2 gap-x-6 gap-y-6 md:grid-cols-[repeat(4,auto)] md:justify-between big:md:grid-cols-2 big:lg:grid-cols-[repeat(4,auto)]">{COLS.map(([h, links], n) => <nav key={h} aria-label={t(h)} className="foot-in flex flex-col" style={color(HOVER[n], n + 1)}><h2 className={head}>{t(h)}</h2><ul>{links.map(([k, u]) => <li key={k}><Link href={u} className={`inline-block py-1 ${go}`}>{t(k)}</Link></li>)}</ul></nav>)}</div>{social.length > 0 && <Networks list={social} />}</div>
        <div className="foot-in flex flex-col" style={color('#ffc48a', 5)}><h2 className={head}>{t('connected')}</h2><NewsletterForm />
          <ul className="mt-2">
            {c.email && <li className={line}><Mail size={18} className="shrink-0 text-gold" aria-hidden /><a href={`mailto:${c.email}`} className={`break-all ${go}`}>{c.email}</a></li>}
            {c.phone && <li className={line}><Phone size={18} className="shrink-0 text-gold" aria-hidden /><a href={`tel:${c.phone.replace(/[^+\d]/g, '')}`} className={go}>{c.phone}</a></li>}
            {c.location && <Place text={c.location} url={mapLink(c.map_url, c.location)} />}
            {c.rehearsal_place && <Place label={tx('We rehearse at')} text={c.rehearsal_place || tx('See the map')} url={mapLink(c.rehearsal_map_url, c.rehearsal_place)} />}
          </ul>
          <div className="flex flex-wrap gap-2 pt-3"><Reveal title={t('message')} className="inline-flex min-h-10 items-center gap-1.5 rounded-full border border-white/60 px-3.5 text-sm font-semibold transition hover:-translate-y-0.5 hover:border-gold hover:bg-gold hover:text-navy" label={<><MessageSquare size={14} aria-hidden />{t('message')}</>}><ContactForm /></Reveal><span id="install" className="scroll-mt-28"><InstallCard /></span></div></div>
      </div>
      <div className="border-t border-white/15"><div className="wrap flex flex-wrap items-center justify-between gap-x-6 gap-y-1 py-3 !pr-24 text-sm">
        <p>© {new Date().getFullYear()} {site.footer.copyright}</p>
        <ul className="flex flex-wrap gap-x-5" style={color('#d9c2ff')}>{([['privacy', '/privacy'], ['terms', '/terms'], ['sitemap', '/site-map']] as const).map(([k, h]) => <li key={k}><Link href={h} className={`inline-block py-1.5 ${go}`}>{t(k)}</Link></li>)}</ul></div></div>
    </footer>
  );
}
