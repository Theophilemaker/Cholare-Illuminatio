'use client';
import Link from 'next/link';
import { ArrowRight, Mail, MapPin, MessageSquare, Phone } from 'lucide-react';
import type { Word } from '@/lib/i18n';
import { ContactForm, NewsletterForm, Reveal } from './forms';
import { InstallCard } from './pwa';
import { Logo, useSite, useT } from './ui';

export function Footer() {
  const { site } = useSite();
  const t = useT();
  const { identity: i, contact: c } = site;
  const Col = ({ title, links }: { title: Word; links: [Word | string, string][] }) => (
    <nav aria-label={t(title)}><h2 className="mb-3 font-sans text-base font-bold text-white">{t(title)}</h2>
      <ul>{links.map(([k, h]) => <li key={k}><Link href={h} className="flex items-center gap-2 py-1.5 text-[.9375rem] text-white/90 hover:text-gold"><ArrowRight size={15} className="shrink-0 text-gold" aria-hidden />{k.includes(' ') || /^[A-Z]/.test(k) ? k : t(k as Word)}</Link></li>)}</ul></nav>
  );
  const social = ([['Facebook', c.facebook], ['YouTube', c.youtube], ['X', c.x], ['Instagram', c.instagram], ['LinkedIn', c.linkedin]] as const).filter(([, u]) => u);
  return (
    <footer className="bg-navy text-white">
      <div className="wrap grid gap-10 py-12 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-[1.4fr_1fr_1fr_1fr_1.6fr_1.3fr] big:xl:grid-cols-3 xl:gap-7">
        <div className="sm:col-span-2 lg:col-span-1"><span className="top-logo inline-block"><Logo onDark /></span><p className="mt-4 font-serif italic">{i.slogan}</p><p className="mt-2 text-sm text-white/85">{i.description}</p>
          {social.length > 0 && <ul className="mt-4 flex flex-wrap gap-x-4 gap-y-2">{social.map(([n, u]) => <li key={n}><a href={u} target="_blank" rel="noopener noreferrer" className="text-sm font-semibold underline underline-offset-4 hover:text-gold">{n}</a></li>)}</ul>}</div>
        <Col title="quick" links={[['home', '/'], ['about', '/about/our-story'], ['choir', '/our-choir/leadership'], ['activities', '/activities/events'], ['music', '/music/repertoire'], ['media', '/media/gallery'], ['news', '/news'], ['alumni', '/alumni'], ['contact', '/contact']]} />
        <Col title="services" links={[['membership', '/our-choir/membership'], ['development', '/music/development'], ['events', '/activities/events'], ['calendar', '/activities/calendar'], ['mentorship', '/alumni/mentorship'], ['help', '/help']]} />
        <Col title="resources" links={[['repertoire', '/music/repertoire'], ['videos', '/media/videos'], ['gallery', '/media/gallery'], ['learning', '/music/learning'], ['announcements', '/news/announcements'], ['documents', '/documents'], ['guestbook', '/guestbook'], ['faq', '/faq']]} />
        <div><h2 className="mb-3 font-sans text-base font-bold text-white">{t('connected')}</h2>
          <ul className="mb-4 space-y-2.5 text-[.9375rem]">
            {c.email && <li><a href={`mailto:${c.email}`} className="flex items-center gap-2.5 break-all hover:text-gold"><Mail size={18} className="shrink-0 text-gold" aria-hidden />{c.email}</a></li>}
            {c.phone && <li><a href={`tel:${c.phone.replace(/[^+\d]/g, '')}`} className="flex items-center gap-2.5 hover:text-gold"><Phone size={18} className="shrink-0 text-gold" aria-hidden />{c.phone}</a></li>}
            {c.location && <li className="flex items-center gap-2.5"><MapPin size={18} className="shrink-0 text-gold" aria-hidden />{c.location}</li>}
          </ul>
          <NewsletterForm />
          <div className="mt-4"><Reveal title={t('message')} className="btn-line w-full rounded-lg" label={<><MessageSquare size={18} aria-hidden />{t('message')}</>}><ContactForm /></Reveal></div></div>
        <div className="sm:col-span-2 lg:col-span-1"><InstallCard /></div>
      </div>
      <div className="border-t border-gold/70"><div className="wrap flex flex-wrap items-center justify-between gap-x-8 gap-y-2 py-4 text-sm">
        <p>© {new Date().getFullYear()} {site.footer.copyright}</p>
        <ul className="flex flex-wrap gap-x-6 gap-y-1">{([['privacy', '/privacy'], ['terms', '/terms'], ['sitemap', '/site-map']] as const).map(([k, h]) => <li key={k}><Link href={h} className="inline-block py-1 hover:text-gold">{t(k)}</Link></li>)}</ul>
        <p className="font-serif italic text-gold">{i.motto}</p></div></div>
    </footer>
  );
}
