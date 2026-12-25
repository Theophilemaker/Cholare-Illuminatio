'use client';
import Link from 'next/link';
import { useEffect, useRef, useState } from 'react';
import { CalendarDays, Camera, ChevronLeft, ChevronRight, Download, Info, MapPin, Maximize2, X } from 'lucide-react';
import { day } from '@/lib/format';
import type { Media } from '@/lib/types';
import { LockedDownload } from './locked';
import { Modal, Pic, useSite, useTx } from './ui';

/** The name of a file, such as IMG_2031, is not a title. */
const raw = (t: string) => !t.trim() || /^(img|dsc|pxl|image|photo|picture|screenshot|whatsapp|wa|p)?[\s_.()-]*[\d\s_.()-]*(at)?[\d\s_.()-]*(am|pm|wa\d+)?$/i.test(t.trim());

/** What a picture does not say itself, it takes from its group. */
const whole = (m: Media): Media => { const a = m.album; return a ? { ...m, title: raw(m.title) ? a.title : m.title, description: m.description || a.description, taken_on: m.taken_on ?? a.happened_on, place: m.place || a.place, credit: m.credit || a.credit } : m; };

/** The gallery page: what happened comes first, and under it all its pictures. */
export function Albums({ items, download }: { items: Media[]; download: 'yes' | 'locked' }) {
  const tx = useTx(); const groups = new Map<string, Media[]>(); const loose: Media[] = [];
  items.forEach((m) => { if (!m.album) loose.push(m); else groups.set(m.album.id, [...(groups.get(m.album.id) ?? []), m]); }); const list = [...groups.values()];
  if (!list.length) return <Gallery items={loose} download={download} />;
  return <>{list.length > 1 && <nav aria-label={tx('What happened')} className="mb-9 flex flex-wrap gap-2">{list.map(([m]) => <a key={m.id} href={`#g-${m.album!.id}`} className="btn btn-sm border border-line bg-card hover:bg-tint">{m.album!.title}</a>)}</nav>}
    <div className="space-y-14">{list.map((p) => <Group key={p[0].album!.id} pics={p} download={download} />)}{loose.length > 0 && <section><h2 className="mb-5 text-3xl">{tx('More photos')}</h2><Gallery items={loose} download={download} /></section>}</div></>;
}
const FIRST = 8;
function Group({ pics, download }: { pics: Media[]; download: 'yes' | 'locked' }) {
  const tx = useTx(); const [all, setAll] = useState(false); const [full, setFull] = useState<number | null>(null); const [info, setInfo] = useState<Media | null>(null); const a = pics[0].album!; const items = pics.map(whole); const name = (m: Media) => m.title;
  return <section id={`g-${a.id}`} className="scroll-mt-28 border-t-4 border-gold pt-5"><h2 className="text-3xl [overflow-wrap:anywhere]">{a.title}</h2><Facts m={{ ...items[0], taken_on: a.happened_on, place: a.place, credit: a.credit }} all />{a.description && <p className="mt-3 max-w-[70ch] whitespace-pre-wrap text-lg leading-relaxed">{a.description}</p>}
    <ul className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">{items.slice(0, all ? undefined : FIRST).map((m, i) => <li key={m.id} className="relative"><button type="button" onClick={() => setFull(i)} aria-label={`${tx('See the full photo: {0}', m.title)} (${i + 1})`} className="group block w-full overflow-hidden rounded-xl bg-tint"><Pic media={m} alt={m.alt} sizes="(min-width:1024px) 25vw, 50vw" className="aspect-[4/3] w-full object-cover transition-transform duration-500 group-hover:scale-[1.05]" /></button>{(m.caption || pics[i].title && m.title !== a.title) && <p className="mt-1.5 text-[.9375rem] font-medium leading-snug [overflow-wrap:anywhere]">{m.caption || m.title}</p>}</li>)}</ul>
    {items.length > FIRST && <button type="button" className="btn-soft mt-4" aria-expanded={all} onClick={() => setAll(!all)}>{all ? tx('Show fewer pictures') : tx('Show all {0} pictures', items.length)}</button>}
    {full !== null && <Full items={items} at={full} setAt={setFull} name={name} onInfo={(m) => { setFull(null); setInfo(m); }} />}{info && <Details m={info} name={name(info)} onClose={() => setInfo(null)} onFull={() => { const i = items.findIndex((x) => x.id === info.id); setInfo(null); setFull(i); }} download={download} />}</section>;
}
const Get = ({ m, name, download }: { m: Media; name: string; download?: 'yes' | 'locked' }) => { const tx = useTx(); return download === 'yes' ? <a href={`/api/media/${m.id}/file/download`} className="icon-btn" title={tx('Download')}><Download size={19} aria-hidden /><span className="sr-only">{tx('Download')}: {name}</span></a> : download === 'locked' ? <LockedDownload icon className="icon-btn" label="Download" name={name} text="Approved members can download the pictures." /> : null; };
function Details({ m, name, onClose, onFull, download }: { m: Media; name: string; onClose: () => void; onFull: () => void; download?: 'yes' | 'locked' }) { const tx = useTx();
  return <Modal open wide title={name} onClose={onClose}><Pic media={m} sizes="720px" className="max-h-[55dvh] w-full rounded-lg bg-tint object-contain" />{m.caption && <p className="mt-4 text-lg font-semibold">{m.caption}</p>}<p className="mt-2 whitespace-pre-wrap leading-relaxed">{m.description || m.alt || tx('A description will follow.')}</p><Facts m={m} all /><div className="mt-4 flex gap-2"><button type="button" className="icon-btn" title={tx('Full photo')} onClick={onFull}><Maximize2 size={18} aria-hidden /><span className="sr-only">{tx('Full photo')}</span></button><Get m={m} name={name} download={download} /></div></Modal>;
}

/** Photos with their words, and three symbols: full view, details, download. */
export function Gallery({ items: given, download }: { items: Media[]; download?: 'yes' | 'locked' }) {
  const tx = useTx(); const { site } = useSite(); const items = given.map(whole); const [full, setFull] = useState<number | null>(null); const [info, setInfo] = useState<Media | null>(null);
  const name = (m: Media) => (raw(m.title) ? site.identity.name : m.title);
  return <><ul className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">{items.map((m, i) => <li key={m.id} className="card flex flex-col overflow-hidden"><button type="button" onClick={() => setFull(i)} className="group block overflow-hidden bg-tint" aria-label={tx('See the full photo: {0}', name(m))}><Pic media={m} sizes="(min-width:1024px) 33vw, (min-width:640px) 50vw, 100vw" className="aspect-[4/3] w-full object-cover transition-transform duration-500 group-hover:scale-[1.05]" /></button>
      <div className="flex flex-1 flex-col p-4"><h3 className="font-serif text-lg font-semibold leading-snug [overflow-wrap:anywhere]">{name(m)}</h3>{m.caption && <p className="mt-1 text-[.9375rem]">{m.caption}</p>}<Facts m={m} /><div className="mt-auto flex gap-2 pt-3"><button type="button" className="icon-btn" title={tx('Full photo')} onClick={() => setFull(i)}><Maximize2 size={18} aria-hidden /><span className="sr-only">{tx('Full photo')}: {name(m)}</span></button><button type="button" className="icon-btn" title={tx('Details of the photo')} onClick={() => setInfo(m)}><Info size={20} aria-hidden /><span className="sr-only">{tx('Details of the photo')}: {name(m)}</span></button><Get m={m} name={name(m)} download={download} /></div>{(m.album?.count ?? 0) > 1 && <Link href={`/media/gallery#g-${m.album!.id}`} className="link mt-3 inline-block py-1">{tx('See all {0} pictures', m.album!.count)}</Link>}</div></li>)}</ul>
    {full !== null && items[full] && <Full items={items} at={full} setAt={setFull} name={name} onInfo={(m) => { setFull(null); setInfo(m); }} />}
    {info && <Details m={info} name={name(info)} onClose={() => setInfo(null)} onFull={() => { const i = items.findIndex((x) => x.id === info.id); setInfo(null); setFull(i); }} download={download} />}</>;
}
function Facts({ m, all }: { m: Media; all?: boolean }) {
  const tx = useTx(); const rows = [[CalendarDays, 'Date of the photo', m.taken_on && day(m.taken_on, tx.lang)], [MapPin, 'Place', m.place], ...(all ? [[Camera, 'Photographer', m.credit]] : [])] as [typeof Camera, string, string | null][]; const list = rows.filter(([, , v]) => v); if (!list.length) return null;
  return <dl className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-sm text-muted">{list.map(([I, l, v]) => <div key={l} className="flex items-center gap-1.5"><dt><I size={15} aria-hidden /><span className="sr-only">{tx(l)}</span></dt><dd>{v}</dd></div>)}</dl>;
}
/** The whole photo on the whole screen. Arrow keys and buttons go to the next one. */
function Full({ items, at, setAt, name, onInfo }: { items: Media[]; at: number; setAt: (i: number | null) => void; name: (m: Media) => string; onInfo: (m: Media) => void }) {
  const tx = useTx(); const ref = useRef<HTMLDialogElement>(null); const m = items[at]; const n = items.length; const go = (d: number) => setAt((at + d + n) % n); useEffect(() => { if (!ref.current?.open) ref.current?.showModal(); }, []);
  const b = 'grid size-12 shrink-0 place-items-center rounded-full bg-white/15 text-white hover:bg-gold hover:text-navy';
  return <dialog ref={ref} aria-label={name(m)} onClose={() => setAt(null)} onKeyDown={(e) => { if (e.key === 'ArrowRight') go(1); if (e.key === 'ArrowLeft') go(-1); }} className="m-0 h-dvh max-h-none w-screen max-w-none bg-[#040b1e] p-0 text-white backdrop:bg-black"><div className="flex h-full flex-col">
    <div className="flex items-center gap-2 p-3"><p className="min-w-0 flex-1 truncate pl-1 font-serif text-lg">{name(m)}</p><span className="text-sm tabular-nums text-white/80">{at + 1} / {n}</span><button type="button" className={b} title={tx('Details of the photo')} aria-label={tx('Details of the photo')} onClick={() => onInfo(m)}><Info size={21} /></button><button type="button" className={b} title={tx('Close')} aria-label={tx('Close')} onClick={() => setAt(null)}><X size={22} /></button></div>
    <div className="relative min-h-0 flex-1"><img key={m.id} src={`/api/media/${m.id}/2200`} alt={m.alt || name(m)} className="absolute inset-0 size-full object-contain" />{n > 1 && <><button type="button" className={`${b} absolute left-3 top-1/2 -translate-y-1/2 !bg-[#040b1e]/70 hover:!bg-gold`} title={tx('Previous picture')} aria-label={tx('Previous picture')} onClick={() => go(-1)}><ChevronLeft size={26} /></button><button type="button" className={`${b} absolute right-3 top-1/2 -translate-y-1/2 !bg-[#040b1e]/70 hover:!bg-gold`} title={tx('Next picture')} aria-label={tx('Next picture')} onClick={() => go(1)}><ChevronRight size={26} /></button></>}</div>
    {m.caption && <p className="px-5 py-3 text-center">{m.caption}</p>}</div></dialog>;
}
