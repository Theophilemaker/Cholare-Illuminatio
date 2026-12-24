'use client';
import { useEffect, useState } from 'react';
import Link from 'next/link';
import { useSearchParams } from 'next/navigation';
import { api, ApiError } from '@/lib/api';
import { day } from '@/lib/format';
import { Title } from './session';
import { Empty, Notice, useTx } from './ui';

/** One search over everything that this person may open. */
export function Finder() {
  const tx = useTx(); const asked = useSearchParams().get('q') ?? ''; const [q, setQ] = useState(asked); useEffect(() => setQ(asked), [asked]); const [d, setD] = useState<any>(null); const [err, setErr] = useState('');
  useEffect(() => { if (q.trim().length < 2) { setD(null); return; } let live = true; const t = setTimeout(() => api(`/search?q=${encodeURIComponent(q)}`).then((r) => { if (live) { setD(r); setErr(''); } }).catch((e: ApiError) => live && setErr(e.message)), 300); return () => { live = false; clearTimeout(t); }; }, [q]);
  return <><Title sub={tx('Finds only what your role may open.')}>{tx('Search in CIMS')}</Title><input type="search" autoFocus className="input mb-6 max-w-xl" aria-label={tx('Search in CIMS')} placeholder={tx('Name, activity, document, song…')} value={q} onChange={(e) => setQ(e.target.value)} />{err && <Notice kind="bad">{err}</Notice>}
    <div aria-live="polite" className="space-y-6">{d && (d.groups.length ? d.groups.map((g: any) => <section key={g.name}><h2 className="mb-2 text-xl">{tx(g.name)}</h2><ul className="card divide-y divide-line">{g.items.map((x: any, i: number) => <li key={i}><Link href={x.url} className="flex min-h-12 flex-wrap items-center justify-between gap-x-4 px-4 py-3 hover:bg-tint"><span className="font-semibold">{x.title}</span><span className="text-sm text-muted">{/^\d{4}-\d\d-\d\d$/.test(x.note) ? day(x.note) : x.note}</span></Link></li>)}</ul></section>) : <Empty>{tx('Nothing matches your search.')}</Empty>)}</div></>;
}
