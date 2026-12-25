import Link from 'next/link';
import { ArrowRight } from 'lucide-react';
import { get, getTx } from '@/lib/server';
import type { Media } from '@/lib/types';
import { Pic } from './ui';

export type Stat = { code: string; label: string; source: string; value: number; on: string };
export type Sponsor = { id: string; title: string; website: string; image: Media | null };
/** Approved numbers. They stand in one line, like a sentence about the choir. */
export async function Numbers({ list, sources }: { list: Stat[]; sources?: boolean }) {
  const tx = await getTx(); const own = (x: Stat) => x.code.startsWith('own-');
  return <dl className="grid grid-cols-2 gap-x-6 gap-y-9 md:grid-cols-3">{list.map((x) => <div key={x.code} className="flex flex-col border-l-4 border-gold pl-4 sm:pl-5"><dd className="order-first font-serif text-[clamp(2.4rem,5vw,3.8rem)] font-semibold leading-none">{x.value.toLocaleString('en')}</dd><dt className="mt-2 text-lg font-semibold leading-snug">{own(x) ? x.label : tx(x.label)}</dt>{sources && <dd className="mt-1.5 max-w-[40ch] text-[.9375rem] opacity-90">{own(x) ? x.source : tx(x.source)}</dd>}</div>)}</dl>;
}
export async function NumbersStrip({ list }: { list: Stat[] }) {
  const tx = await getTx(); return <section className="bg-navy text-white"><div className="wrap py-14"><div className="mb-9 flex flex-wrap items-center justify-between gap-4"><h2 className="text-3xl text-white">{tx('Our Journey in Numbers')}</h2><Link href="/numbers" className="flex min-h-11 items-center gap-1.5 font-semibold text-gold hover:underline">{tx('Where do these numbers come from?')}<ArrowRight size={17} aria-hidden /></Link></div><Numbers list={list} /></div></section>;
}
export async function SponsorStrip({ list }: { list: Sponsor[] }) {
  const tx = await getTx(); return <section className="wrap py-14"><div className="mb-6 flex flex-wrap items-center justify-between gap-4"><h2 className="text-3xl">{tx('They carry the music with us')}</h2><Link href="/sponsors" className="flex min-h-11 items-center gap-1.5 font-semibold text-link hover:underline">{tx('Support our choir')}<ArrowRight size={17} aria-hidden /></Link></div><ul className="flex flex-wrap items-center gap-x-10 gap-y-6">{list.map((s) => { const body = s.image ? <Pic media={s.image} sizes="180px" alt={s.title} className="h-16 w-auto max-w-44 object-contain" /> : <span className="font-serif text-xl font-semibold text-heading">{s.title}</span>; return <li key={s.id}>{s.website ? <a href={s.website} target="_blank" rel="noopener noreferrer" className="block py-1 hover:underline">{body}</a> : body}</li>; })}</ul></section>;
}
export const edition = (id: string) => get<any>(`/site/publications/${id}`);
