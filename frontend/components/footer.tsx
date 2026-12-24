'use client';
import Link from 'next/link';
import { ArrowUp, Mail, MapPin, MessageSquare, Phone } from 'lucide-react';
import type { Word } from '@/lib/i18n';
import { ContactForm, NewsletterForm, Reveal } from './forms';
import { InstallCard } from './pwa';
import { Logo, useSite, useT, useTx } from './ui';

const COLS: [Word, [Word, string][]][] = [
  ['choir', [['story', '/about/our-story'], ['leadership', '/our-choir/leadership'], ['voices', '/our-choir/voices'], ['families', '/our-choir/families'], ['membership', '/our-choir/membership'], ['alumni', '/alumni']]],
  ['activities', [['events', '/activities/events'], ['rehearsals', '/activities/rehearsals'], ['performances', '/activities/performances'], ['calendar', '/activities/calendar'], ['news', '/news'], ['announcements', '/news/announcements']]],
  ['resources', [['repertoire', '/music/repertoire'], ['learning', '/music/learning'], ['videos', '/media/videos'], ['gallery', '/media/gallery'], ['documents', '/documents']]],
  ['services', [['login', '/login'], ['mentorship', '/alumni/mentorship'], ['guestbook', '/guestbook'], ['faq', '/faq'], ['help', '/help'], ['contact', '/contact']]],
];

export function Footer() {
  const { site } = useSite(); const t = useT(); const tx = useTx(); const { identity: i, contact: c } = site;
  const social = ([['Facebook', c.facebook], ['YouTube', c.youtube], ['X', c.x], ['Instagram', c.instagram], ['LinkedIn', c.linkedin]] as const).filter(([, u]) => u);
  const head = 'mb-3 font-sans text-base font-bold text-white'; const line = 'flex items-start gap-3 rounded-lg py-1.5 transition-colors hover:text-gold';
  return (
    <footer className="mt-auto bg-navy text-white">
      <svg viewBox="0 0 1440 60" preserveAspectRatio="none" aria-hidden className="block h-8 w-full bg-page sm:h-12"><path d="M0 26C260-8 470 42 760 43S1240 28 1440 3V60H0Z" fill="var(--gold)" /><path d="M0 36C260 4 480 50 770 51S1240 37 1440 14V60H0Z" fill="var(--navy)" /></svg>
      <div className="wrap grid items-center gap-x-16 gap-y-8 border-b border-white/15 pb-10 pt-8 lg:grid-cols-[1.2fr_1fr]">
        <div className="flex flex-wrap items-center gap-x-8 gap-y-5"><span className="top-logo inline-block"><Logo onDark /></span><div className="min-w-[min(16rem,100%)] flex-1"><p className="font-serif text-xl italic">{i.slogan}</p><p className="mt-1.5 max-w-[56ch] text-[.9375rem] text-white/85">{i.description}</p></div></div>
        <div><h2 className={head}>{t('connected')}</h2><p className="mb-3 text-[.9375rem] text-white/85">{tx('News and concert dates by email. You can stop at any time.')}</p><NewsletterForm /></div>
      </div>
      <div className="wrap grid gap-x-10 gap-y-10 py-10 lg:grid-cols-[2.4fr_1fr] big:lg:grid-cols-1">
        <div className="grid grid-cols-2 gap-x-6 gap-y-8 md:grid-cols-4 big:grid-cols-1 big:sm:grid-cols-2">{COLS.map(([h, links]) => <nav key={h} aria-label={t(h)}><h2 className={head}>{t(h)}</h2><ul>{links.map(([k, u]) => <li key={k}><Link href={u} className="inline-block py-1.5 text-[.9375rem] text-white/85 underline-offset-4 transition-colors hover:text-gold hover:underline">{t(k)}</Link></li>)}</ul></nav>)}</div>
        <div><h2 className={head}>{t('contact')}</h2><ul className="text-[.9375rem]">
            {c.email && <li><a href={`mailto:${c.email}`} className={`${line} break-all`}><Mail size={18} className="mt-0.5 shrink-0 text-gold" aria-hidden />{c.email}</a></li>}
            {c.phone && <li><a href={`tel:${c.phone.replace(/[^+\d]/g, '')}`} className={line}><Phone size={18} className="mt-0.5 shrink-0 text-gold" aria-hidden />{c.phone}</a></li>}
            {c.location && <li>{c.map_url ? <a href={c.map_url} target="_blank" rel="noopener noreferrer" className={line}><MapPin size={18} className="mt-0.5 shrink-0 text-gold" aria-hidden />{c.location}</a> : <span className="flex items-start gap-3 py-1.5"><MapPin size={18} className="mt-0.5 shrink-0 text-gold" aria-hidden />{c.location}</span>}</li>}</ul>
          <div className="mt-4"><Reveal title={t('message')} className="btn-gold w-full" label={<><MessageSquare size={18} aria-hidden />{t('message')}</>}><ContactForm /></Reveal></div>
          {social.length > 0 && <ul className="mt-5 flex flex-wrap gap-2">{social.map(([n, u]) => <li key={n}><a href={u} target="_blank" rel="noopener noreferrer" className="inline-flex min-h-9 items-center rounded-full border border-white/40 px-3.5 text-sm font-semibold transition-colors hover:border-gold hover:text-gold">{n}</a></li>)}</ul>}</div>
      </div>
      <div className="wrap pb-10"><InstallCard /></div>
      <div className="border-t border-white/15"><div className="wrap flex flex-wrap items-center justify-between gap-x-8 gap-y-3 py-5 pr-24 text-sm">
        <p>© {new Date().getFullYear()} {site.footer.copyright}</p><p className="font-serif text-base italic text-gold">{i.motto}</p>
        <ul className="flex flex-wrap items-center gap-x-6 gap-y-1">{([['privacy', '/privacy'], ['terms', '/terms'], ['sitemap', '/site-map']] as const).map(([k, h]) => <li key={k}><Link href={h} className="inline-block py-1 underline-offset-4 transition-colors hover:text-gold hover:underline">{t(k)}</Link></li>)}
          <li><button type="button" onClick={() => { scrollTo({ top: 0, behavior: 'smooth' }); document.querySelector<HTMLElement>('header a')?.focus({ preventScroll: true }); }} aria-label={tx('Back to the top')} title={tx('Back to the top')} className="grid size-10 place-items-center rounded-full border border-white/40 transition-colors hover:border-gold hover:text-gold"><ArrowUp size={18} /></button></li></ul></div></div>
    </footer>
  );
}
