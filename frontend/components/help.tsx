'use client';
import Link from 'next/link';
import { useState } from 'react';
import { Search } from 'lucide-react';
import { GUIDES, PROBLEMS, type Guide } from '@/lib/help';
import { Empty, useTx } from './ui';

const PARTS: [Guide['who'], string][] = [['all', 'First steps'], ['member', 'For members'], ['alumni', 'For alumni'], ['lead', 'For leaders'], ['admin', 'For the Admin']];
const plain = (s: string) => s.toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '');

/** `can` is given inside the dashboard. A visitor sees the guides for everybody. */
export function HelpCentre({ can }: { can?: (p: string) => boolean }) {
  const tx = useTx(); const [q, setQ] = useState('');
  const mine = GUIDES.filter((g) => (g.need ? can && g.need.some(can) : true)); const w = plain(q.trim()); const hit = (...t: string[]) => !w || t.some((x) => plain(tx(x)).includes(w));
  const list = mine.filter((g) => hit(g.title, ...g.steps)); const bad = PROBLEMS.filter((p) => hit(...p));
  return <div className="max-w-4xl"><label className="relative mb-8 block max-w-md"><span className="sr-only">{tx('Search in the help')}</span><Search size={19} aria-hidden className="absolute left-3.5 top-1/2 -translate-y-1/2 text-muted" /><input type="search" className="input pl-11" placeholder={tx('Search in the help')} value={q} onChange={(e) => setQ(e.target.value)} /></label>
    {!list.length && !bad.length && <Empty>{tx('Nothing found. Try another word, or write to us.')}</Empty>}
    {PARTS.map(([k, name]) => { const a = list.filter((g) => g.who === k); return a.length > 0 && <section key={k} className="mb-8"><h2 className="mb-2 text-2xl">{tx(name)}</h2><div className="divide-y divide-line border-y border-line">{a.map((g) => <details key={g.id + (w ? 1 : 0)} id={g.id} open={!!w && list.length < 4} className="py-1"><summary className="min-h-11 cursor-pointer py-3 text-lg font-semibold">{tx(g.title)}</summary>
      <ol className="mb-4 max-w-[70ch] list-decimal space-y-2 pl-6 leading-relaxed marker:font-semibold">{g.steps.map((s) => <li key={s} className="pl-1.5">{tx(s)}</li>)}</ol>{g.href && (can || !g.href.startsWith('/dashboard')) && <p className="mb-4"><Link href={g.href} className="btn-soft btn-sm">{tx(g.open!)}</Link></p>}</details>)}</div></section>; })}
    {bad.length > 0 && <section className="mb-8"><h2 className="mb-2 text-2xl">{tx('If something does not work')}</h2><dl className="divide-y divide-line border-y border-line">{bad.map(([a, b]) => <div key={a} className="py-3.5"><dt className="font-semibold">{tx(a)}</dt><dd className="mt-1 max-w-[70ch] leading-relaxed">{tx(b)}</dd></div>)}</dl></section>}</div>;
}
