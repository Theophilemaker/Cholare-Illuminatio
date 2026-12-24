import { getTx } from '@/lib/server';
import Link from 'next/link';
import { CalendarDays, MapPin, Download } from 'lucide-react';
import { day, when } from '@/lib/format';
import type { EventItem, Family, LeaderItem, Media, NewsItem, VideoItem } from '@/lib/types';
import { LockedDownload } from './locked';
import { Badge, Pic } from './ui';
import { VideoCard } from './video';

export const EventRow = async ({ e, tz }: { e: EventItem; tz: string }) => { const tx = await getTx(); return (
  <article className="flex gap-4 border-b border-line py-5 last:border-0">
    <div className="grid h-20 w-16 shrink-0 content-center rounded-lg bg-navy text-center text-white"><span className="text-sm font-semibold text-gold">{when(e.starts_at, tz, 'monthshort', tx.lang)}</span><span className="font-serif text-2xl leading-none">{when(e.starts_at, tz, 'daynumber')}</span></div>
    <div className="min-w-0"><h3 className="font-serif text-xl font-semibold"><Link href={`/activities/events/${e.id}`} className="hover:underline">{e.title}</Link> {e.status === 'cancelled' && <Badge kind="bad">{tx('Cancelled')}</Badge>}</h3>
      <p className="mt-1 flex flex-wrap gap-x-5 gap-y-1 text-[.9375rem] text-muted"><span className="flex items-center gap-1.5"><CalendarDays size={16} aria-hidden />{when(e.starts_at, tz, 'full', tx.lang)}</span>{e.venue && <span className="flex items-center gap-1.5"><MapPin size={16} aria-hidden />{e.venue}</span>}</p>
      {e.summary && <p className="mt-1.5">{e.summary}</p>}</div>
  </article>
); };
export const NewsRow = async ({ n }: { n: NewsItem }) => { const tx = await getTx(); return (
  <article className="flex gap-4 border-b border-line py-5 last:border-0">
    {n.image && <Pic media={n.image} sizes="160px" className="h-24 w-32 shrink-0 rounded-lg object-cover sm:w-40" />}
    <div className="min-w-0"><h3 className="font-serif text-xl font-semibold"><Link href={`/news/${n.slug}`} className="hover:underline">{n.title}</Link></h3><p className="mt-0.5 text-sm text-muted">{day(n.published_on ?? n.created_at, tx.lang)}</p>{n.summary && <p className="mt-1.5">{n.summary}</p>}{n.link_url && <p className="mt-2"><a href={n.link_url} className="btn-gold btn-sm" {...(n.link_url.startsWith('/') ? {} : { target: '_blank', rel: 'noopener noreferrer' })}>{n.link_label ? tx(n.link_label) : tx('Open the form')}<span className="sr-only">: {n.title}</span></a></p>}</div>
  </article>
); };
export const Families = ({ items }: { items: Family[] }) => (
  <ul className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">{items.map((f) => (
    <li key={f.id} className="card overflow-hidden">{f.image && <Pic media={f.image} sizes="(min-width:1024px) 25vw, 50vw" className="aspect-[4/3] w-full object-cover" />}<div className="p-6"><h3 className="font-serif text-2xl font-semibold">{f.name}</h3><p className="mt-2 text-muted">{f.description}</p></div></li>))}</ul>
);
export const Leaders = async ({ items }: { items: LeaderItem[] }) => { const tx = await getTx();
  return <ul className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">{items.map((l) => (
    <li key={l.id} className="card overflow-hidden"><div className="aspect-square overflow-hidden bg-navy">{l.image ? <Pic media={l.image} alt={l.name} sizes="(min-width:1280px) 18vw, (min-width:640px) 45vw, 92vw" className="size-full object-cover" y={25} /> : <span aria-hidden className="grid size-full place-items-center font-serif text-7xl text-gold">{l.name.split(' ').map((x) => x[0]).slice(0, 2).join('')}</span>}</div>
      <div className="border-t-4 border-gold p-5"><h3 className="font-serif text-xl font-semibold">{l.name}</h3><p className="font-semibold text-link">{l.role_title.split(', ').map((r) => tx(r)).join(', ')}</p>{l.voice && <p className="text-[.9375rem] text-muted">{tx('Sings {0}', tx(l.voice))}</p>}{l.message && <p className="mt-2 text-[.9375rem]">{l.message}</p>}</div></li>))}</ul>;
};
export const Gallery = async ({ items, download, small }: { items: Media[]; download?: boolean; small?: boolean }) => { const tx = await getTx(); return (
  <ul className="columns-2 gap-3 md:columns-3">{items.map((m) => (
    <li key={m.id} className="mb-3 break-inside-avoid"><figure><a href={`/api/media/${m.id}/${small ? 960 : 2200}`} target="_blank" rel="noopener"><Pic media={m} sizes="(min-width:768px) 33vw, 50vw" className="h-auto w-full rounded-lg" /></a>{(m.caption || download || small) && <figcaption className="mt-1 flex items-start justify-between gap-2 text-sm text-muted"><span>{m.caption}</span>{download && <a href={`/api/media/${m.id}/file/download`} className="link inline-flex shrink-0 items-center gap-1 py-1"><Download size={15} aria-hidden />{tx('Download')}<span className="sr-only"> {m.title}</span></a>}{!download && small && <LockedDownload className="link inline-flex shrink-0 items-center gap-1 py-1" label="Download" name={m.title} text="Approved members can download the pictures." />}</figcaption>}</figure></li>))}</ul>
); };
export const Videos = ({ items }: { items: VideoItem[] }) => <ul className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">{items.map((v) => <li key={v.id}><VideoCard v={v} /></li>)}</ul>;
