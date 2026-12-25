'use client';
import Link from 'next/link';
import { useState } from 'react';
import { Copy, Shirt, UserRound } from 'lucide-react';
import { day, when } from '@/lib/format';
import { Bar } from '../motion';
import { Badge, Pic, useSite, useTx } from '../ui';
import { FeedbackPanel, Risks } from './accountability-panels';
import { FamilyDay, Legacy } from './community-panels';
import { Excellence, Production } from './music-panels';

/** Facts from other parts of CIMS: the look, the offices, the pillars and the risks. */
export function Panel({ code, p, onOpen, lead, reload }: { code: string; p: any; onOpen: (id: string) => void; lead: boolean; reload: () => void }) {
  if (!p) return null; return code === 'excellence' ? <Excellence p={p} lead={lead} /> : code === 'risk' ? <Risks p={p} onOpen={onOpen} /> : code === 'feedback' ? <FeedbackPanel p={p} onOpen={onOpen} /> : code === 'familyday' ? <FamilyDay p={p} lead={lead} onOpen={onOpen} reload={reload} /> : code === 'legacy' ? <Legacy p={p} /> : code === 'production' ? <Production p={p} lead={lead} onOpen={onOpen} reload={reload} /> : code === 'brand' ? <Look p={p} /> : code === 'governance' ? <Offices list={p.offices} /> : code === 'uniform' ? <Undressed list={p.undressed} /> : code === 'strategy' ? <Strategy p={p} /> : null;
}
function Look({ p }: { p: any }) {
  const tx = useTx(); const [said, setSaid] = useState(''); const { site } = useSite();
  return <section className="card grid gap-7 p-6 lg:grid-cols-[14rem_1fr_1fr]"><div><h2 className="mb-3 text-lg">{tx('Official logo')}</h2><div className="grid aspect-square max-w-52 place-items-center rounded-xl bg-navy p-5"><Pic media={p.logo} fallback="/brand/logo-mark.svg" alt={site.identity.name} className="max-h-full object-contain" sizes="220px" /></div></div>
    <div><h2 className="mb-3 text-lg">{tx('Colours')}</h2><ul className="grid grid-cols-2 gap-3">{p.colours.map(([n, c]: [string, string]) => <li key={n}><button className="w-full overflow-hidden rounded-xl border border-line text-left" title={tx('Copy')} onClick={() => { navigator.clipboard?.writeText(c); setSaid(tx('Copied: {0}', c)); }}><span aria-hidden className="block h-14" style={{ background: c }} /><span className="flex items-center justify-between gap-2 bg-card px-3 py-2"><span><span className="block text-sm font-semibold">{tx(n)}</span><span className="font-mono text-sm text-muted">{c}</span></span><Copy size={15} aria-hidden className="text-muted" /></span></button></li>)}</ul><p role="status" className="mt-2 min-h-5 text-sm text-good">{said}</p></div>
    <div><h2 className="mb-3 text-lg">{tx('Words and letters')}</h2><dl className="space-y-2">{p.words.filter((x: string[]) => x[1]).map(([n, w]: [string, string]) => <div key={n}><dt className="text-sm text-muted">{tx(n)}</dt><dd className="font-serif text-lg leading-snug">{w}</dd></div>)}</dl><p className="mt-4 text-sm text-muted">{tx('Titles use the letters “Source Serif”, normal text uses “Inter”.')}</p></div></section>;
}
function Offices({ list }: { list: any[] }) {
  const tx = useTx(); if (!list.length) return null;
  return <section className="card p-6"><div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-xl">{tx('Offices and leaders')}</h2><div className="flex flex-wrap gap-x-5"><Link className="link py-1" href="/dashboard/organisation">{tx('The choir as a map')}</Link><Link className="link py-1" href="/dashboard/elections">{tx('Elections and leadership')}</Link><Link className="link py-1" href="/dashboard/handover">{tx('Leadership handover')}</Link></div></div><p className="mt-1 text-sm text-muted">{tx('The names come from the Leadership page. An office is free when nobody stands there.')}</p><ul className="mt-4 grid gap-4 md:grid-cols-2 xl:grid-cols-3">{list.map((o) => <li key={o.id} className="rounded-xl border border-line p-4"><p className="flex items-start justify-between gap-2"><strong>{tx(o.name)}</strong>{o.free > 0 && <Badge kind="warn">{o.free > 1 ? tx('{0} free places', o.free) : tx('Free')}</Badge>}</p>{o.people.map((h: any) => <p key={h.name} className="mt-1.5 flex items-center gap-2"><UserRound size={16} aria-hidden className="text-muted" />{h.name}{h.until && <span className="text-sm text-muted">{tx('until {0}', day(h.until))}</span>}</p>)}{o.about && <p className="mt-2 line-clamp-3 text-sm text-muted">{tx(o.about)}</p>}</li>)}</ul></section>;
}
function Undressed({ list }: { list?: any[] }) {
  const tx = useTx(); const tz = useSite().site.timezone;
  return <section className="card flex flex-wrap items-start justify-between gap-5 p-5"><div className="min-w-[min(18rem,100%)] flex-1"><h2 className="flex items-center gap-2 text-lg"><Shirt size={20} aria-hidden />{list?.length ? tx('Activities without a dress') : tx('Uniforms that you can borrow')}</h2>{list?.length ? <ul className="mt-2 divide-y divide-line">{list.map((e) => <li key={e.id} className="flex flex-wrap justify-between gap-2 py-2"><span className="font-semibold">{e.title}</span><span className="text-muted">{when(e.starts_at, tz)}</span></li>)}</ul> : <p className="mt-1 text-muted">{tx('Ask for a uniform, see what you borrowed, and report damage.')}</p>}</div><Link className="btn-soft" href="/dashboard/inventory">{tx('Open the inventory')}</Link></section>;
}
const LEVEL = ['Low', 'Medium', 'High'];
export function RiskMap({ p, onOpen }: { p: any; onOpen: (id: string) => void }) {
  const tx = useTx(); const tone = (c: number, h: number) => (c + h >= 3 ? 'border-bad bg-bad/10' : c + h === 2 ? 'border-warn bg-warn/10' : 'border-good bg-good/10');
  return <section className="card p-5"><h2 className="text-xl">{tx('Risk map')}</h2><p className="text-sm text-muted">{tx('Right means more serious, up means more likely. Only leaders see it.')}</p><div className="mt-4 overflow-x-auto" tabIndex={0} role="group" aria-label={tx('Risk map')}><table className="w-full table-fixed border-separate border-spacing-1 text-sm"><tbody>{[2, 1, 0].map((c) => <tr key={c}><th scope="row" className="w-[5.2rem] pr-1 text-right font-normal text-muted">{tx(LEVEL[c])}</th>{[0, 1, 2].map((h) => <td key={h} className={`h-20 rounded-lg border p-1.5 align-top ${tone(c, h)}`}>{p.risks.filter((r: any) => r.chance === LEVEL[c] && r.harm === LEVEL[h]).map((r: any) => <button key={r.id} className="block w-full truncate rounded bg-card px-2 py-1 text-left font-semibold hover:underline [&+&]:mt-1" title={r.title} onClick={() => onOpen(r.id)}>{r.title}</button>)}</td>)}</tr>)}</tbody><tfoot><tr><td />{LEVEL.map((l) => <th key={l} scope="col" className="text-xs font-normal text-muted sm:text-sm">{tx(l)}</th>)}</tr></tfoot></table></div></section>;
}
function Strategy({ p }: { p: any }) {
  const tx = useTx(); const { site } = useSite();
  return <div className="grid items-start gap-6 lg:grid-cols-2"><section className="card p-5"><h2 className="text-xl">{tx('Ten strategic pillars')}</h2><p className="text-sm text-muted">{tx('Average progress of the accepted goals.')}{p.money > 0 && ` ${tx('Planned money: {0}', `${p.money.toLocaleString('en')} ${(site as any).currency ?? ''}`.trim())}`}</p><ul className="mt-4 grid gap-x-8 gap-y-3 sm:grid-cols-2">{p.areas.map((a: any) => <li key={a.name}><p className="mb-1 flex justify-between gap-2 text-sm"><span>{tx(a.name)}</span><span className="tabular-nums text-muted">{a.goals ? `${a.progress}%` : tx('no goal')}</span></p><Bar value={a.progress} label={tx(a.name)} /></li>)}</ul></section>
    <section className="card flex flex-wrap items-center justify-between gap-4 p-5"><div><h2 className="text-xl">{tx('Risks')}</h2><p className="text-muted">{tx('Risks have their own page now, with incidents and dates.')}</p></div><Link className="btn-soft" href="/dashboard/centre/risk">{tx('Open')}</Link></section></div>;
}
