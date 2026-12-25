'use client';
import { mapLink } from '@/lib/links';
import { useState, type ReactNode } from 'react';
import { Building2, Clock, ExternalLink, Mail, MapPin, MapPinned, MessageCircle, Music, Phone } from 'lucide-react';
import { ContactForm } from './forms';
import { Pic, useSite, useTx } from './ui';

const Item = ({ icon: I, title, children }: { icon: typeof Mail; title: string; children: ReactNode }) => <li className="flex gap-3.5 py-4"><span className="grid size-10 shrink-0 place-items-center rounded-full bg-navy text-gold"><I size={19} aria-hidden /></span><div className="min-w-0"><h3 className="font-sans text-sm font-semibold text-muted">{title}</h3><div className="text-[1.0625rem] leading-relaxed">{children}</div></div></li>;
const Lines = ({ t }: { t: string }) => <>{t.split('\n').filter(Boolean).map((l, i) => <span key={i} className="block">{l}</span>)}</>;

/** The form and the office belong together: how to write, how to call, and how to come. */
export function ContactPage() {
  const tx = useTx(); const { contact: c } = useSite().site; const [map, setMap] = useState(false);
  const office = mapLink(c.map_url, c.location), wa = c.whatsapp;
  const Map = ({ href, children }: { href: string; children: string }) => <a href={href} target="_blank" rel="noopener noreferrer" className="btn-gold"><MapPinned size={18} aria-hidden />{children}</a>;
  return <><div className="grid items-start gap-8 lg:grid-cols-[minmax(0,1.35fr)_minmax(0,1fr)] lg:gap-12">
      <section id="message" className="card scroll-mt-28 p-6 sm:p-8"><h2 className="text-2xl">{tx('Send us a message')}</h2>{c.reply_text && <p className="mb-5 mt-1 text-muted">{tx(c.reply_text)}</p>}<ContactForm />
        {office && <p className="mt-6 flex flex-wrap items-center gap-x-4 gap-y-2 border-t border-line pt-5"><span>{tx('Would you like to meet us?')}</span><a href="#office" className="btn-soft btn-sm"><MapPin size={16} aria-hidden />{tx('See the office on the map')}</a></p>}</section>
      <ul className="divide-y divide-line border-y border-line">
        {c.email && <Item icon={Mail} title={tx('Email')}><a className="link break-all" href={`mailto:${c.email}`}>{c.email}</a></Item>}
        {c.phone && <Item icon={Phone} title={tx('Phone')}><a className="link" href={`tel:${c.phone.replace(/[^+\d]/g, '')}`}>{c.phone}</a></Item>}
        {wa && <Item icon={MessageCircle} title="WhatsApp"><a className="link" href={wa} target="_blank" rel="noopener noreferrer">{tx('Write to us on WhatsApp')}</a></Item>}
        {c.office_hours && <Item icon={Clock} title={tx('The office is open')}><Lines t={c.office_hours} /></Item>}
        {(c.rehearsal_place || c.rehearsal_times) && <Item icon={Music} title={tx('Rehearsals')}>{c.rehearsal_place}{c.rehearsal_times && <Lines t={c.rehearsal_times} />}{(c.rehearsal_place || c.rehearsal_map_url) && <a className="link inline-flex items-center gap-1.5 py-1" href={mapLink(c.rehearsal_map_url, c.rehearsal_place)} target="_blank" rel="noopener noreferrer">{tx('Map of the rehearsal place')}<ExternalLink size={15} aria-hidden /></a>}</Item>}
      </ul></div>
    <section id="office" className="card mt-10 scroll-mt-28 overflow-hidden"><div className="grid lg:grid-cols-[minmax(0,1fr)_minmax(0,1.35fr)]"><div className="p-6 sm:p-8"><h2 className="flex items-center gap-2.5 text-2xl"><Building2 size={24} className="text-warn" aria-hidden />{c.office_name || tx('Our office')}</h2>{c.location && <p className="mt-2 text-lg">{c.location}</p>}{c.office_text && <p className="mt-3 max-w-[60ch] whitespace-pre-line leading-relaxed">{c.office_text}</p>}
        <div className="mt-5 flex flex-wrap gap-3">{office && <Map href={office}>{tx('Open the map')}</Map>}{c.map_embed && !map && <button type="button" className="btn-soft" onClick={() => setMap(true)}>{tx('Show the map here')}</button>}</div>{c.map_embed && !map && <p className="mt-2 text-sm text-muted">{tx('The map comes from an outside service. It loads only when you ask for it.')}</p>}</div>
      <div className="relative min-h-64 bg-tint">{map && c.map_embed ? <iframe src={c.map_embed} title={tx('Map of our office')} loading="lazy" referrerPolicy="no-referrer" className="absolute inset-0 size-full border-0" /> : c.image ? <Pic media={c.image} sizes="(min-width: 1024px) 55vw, 100vw" className="absolute inset-0 size-full object-cover" /> : <div className="absolute inset-0 grid place-items-center text-muted"><MapPin size={56} strokeWidth={1.2} aria-hidden /></div>}</div></div></section></>;
}
