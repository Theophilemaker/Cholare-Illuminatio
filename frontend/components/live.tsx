'use client';
import { useState } from 'react';
import { CalendarDays, CirclePlay, Radio } from 'lucide-react';
import { when } from '@/lib/format';
import type { Stream } from '@/lib/types';
import { Empty, Pic, useSite, useTx } from './ui';

export function Player({ s, start }: { s: Stream; start?: boolean }) {
  const tx = useTx(); const [on, setOn] = useState(false);
  return <div className="relative aspect-video overflow-hidden rounded-xl bg-navy text-white">{on ? <iframe src={`https://www.youtube-nocookie.com/embed/${s.youtube_id}?autoplay=1&rel=0`} title={s.title} allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowFullScreen className="absolute inset-0 size-full border-0" />
    : <button type="button" onClick={() => setOn(true)} className="group absolute inset-0 grid size-full place-items-center">{s.image ? <Pic media={s.image} alt="" sizes="(min-width:1024px) 60vw, 100vw" className="absolute inset-0 size-full object-cover opacity-70" /> : <img src={`https://i.ytimg.com/vi/${s.youtube_id}/hqdefault.jpg`} alt="" className="absolute inset-0 size-full object-cover opacity-70" />}
      <span className="relative flex items-center gap-3 rounded-full bg-navy/85 px-6 py-3 text-lg font-semibold transition-colors group-hover:bg-navy"><CirclePlay size={28} className="text-gold" aria-hidden />{start ? tx('Watch now') : tx('Watch again')}<span className="sr-only">: {s.title}</span></span></button>}</div>;
}
export function LiveNow() { const tx = useTx(); return <span className="inline-flex items-center gap-2 rounded-full bg-[#b3261e] px-3 py-1 text-sm font-bold text-white"><Radio size={15} aria-hidden />{tx('Live now')}</span>; }

export function Live({ items }: { items: Stream[] }) {
  const tx = useTx(); const tz = useSite().site.timezone; const live = items.filter((s) => s.state === 'live'), next = items.filter((s) => s.state === 'next'), past = items.filter((s) => s.state === 'past');
  return <div className="space-y-14">
    {live.map((s) => <section key={s.id} className="grid gap-6 lg:grid-cols-[1.7fr_1fr] lg:items-center">{s.youtube_id ? <Player s={s} start /> : <div className="grid aspect-video place-items-center rounded-xl bg-navy p-6 text-center text-lg text-white">{tx('The picture comes in a moment. Please open this page again.')}</div>}<div><LiveNow /><h2 className="mt-3 text-3xl">{s.title}</h2>{s.description && <p className="mt-3 whitespace-pre-line leading-relaxed">{s.description}</p>}</div></section>)}
    <section><h2 className="mb-4 text-3xl">{tx('Next livestreams')}</h2>{next.length ? <ul className="divide-y divide-line border-y border-line">{next.map((s) => <li key={s.id} className="flex flex-wrap items-start gap-x-6 gap-y-2 py-5"><span className="grid size-12 place-items-center rounded-full bg-navy text-gold"><CalendarDays size={22} aria-hidden /></span><div className="min-w-[min(16rem,100%)] flex-1"><h3 className="text-xl">{s.title}</h3><p className="font-semibold">{when(s.starts_at, tz, 'full', tx.lang)}</p>{s.description && <p className="mt-1 max-w-[65ch] text-muted">{s.description}</p>}</div></li>)}</ul> : <Empty>{live.length ? tx('The next livestream will be announced here.') : tx('Nothing is live now. The next livestream will be announced here.')}</Empty>}</section>
    {past.length > 0 && <section><h2 className="mb-4 text-3xl">{tx('Watch again')}</h2><ul className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">{past.map((s) => <li key={s.id}><Player s={s} /><h3 className="mt-2.5 text-lg">{s.title}</h3><p className="text-sm text-muted">{when(s.starts_at, tz, 'full', tx.lang)}</p></li>)}</ul></section>}</div>;
}
