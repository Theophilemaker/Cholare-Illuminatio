'use client';
import { useState } from 'react';
import { weekday } from '@/lib/format';
import { useData, Title, Wait } from './session';
import { Empty, useTx } from './ui';
import { ForWhom } from './work';

const PARTS: [string, string][] = [['morning', 'Morning'], ['afternoon', 'Afternoon'], ['evening', 'Evening']]; const DAYS = [0, 1, 2, 3, 4, 5, 6];
/** The member marks the usual free times of a week. */
export function FreeTimes({ value, onChange }: { value: string[]; onChange: (v: string[]) => void }) {
  const tx = useTx();
  return <div className="relative overflow-x-auto" tabIndex={0} role="group" aria-label={tx("My free times")}><table className="w-full max-w-2xl text-center"><thead><tr><th className="sr-only">{tx('Day')}</th>{PARTS.map(([k, l]) => <th key={k} scope="col" className="px-2 py-2 text-sm font-semibold">{tx(l)}</th>)}</tr></thead><tbody>{DAYS.map((d) => <tr key={d} className="border-t border-line"><th scope="row" className="py-1 pr-3 text-left font-medium">{weekday(d)}</th>{PARTS.map(([k, l]) => { const s = `${d}-${k}`; const on = value.includes(s); return <td key={k} className="p-1"><label className={`grid min-h-10 cursor-pointer place-items-center rounded-lg border ${on ? 'border-good bg-good text-card' : 'border-line hover:bg-tint'}`}><input type="checkbox" className="sr-only" checked={on} aria-label={`${weekday(d)}, ${tx(l)}`} onChange={() => onChange(on ? value.filter((x) => x !== s) : [...value, s])} /><span aria-hidden className="text-sm font-semibold">{on ? tx('Free') : '–'}</span></label></td>; })}</tr>)}</tbody></table></div>;
}
/** Leaders see when most people can come. */
export function FreeOverview() {
  const tx = useTx(); const [w, setW] = useState<{ section_id: string | null; family_id: string | null }>({ section_id: null, family_id: null }); const [open, setOpen] = useState('');
  const { data: d, error } = useData<any>(`/free-times?${new URLSearchParams(Object.entries(w).filter(([, v]) => v) as [string, string][])}`); if (!d) return <Wait error={error} />;
  const max = Math.max(1, ...Object.values<any>(d.slots).map((s) => s.count)); const chosen = d.slots[open]; const [od, op] = open.split('-');
  return <><Title sub={tx('Members mark their usual free times in their profile. Use it to choose a good day for a rehearsal.')}>{tx('When people are free')}</Title><div className="mb-5 max-w-xs"><ForWhom value={w} onChange={(v) => { setW(v); setOpen(''); }} /></div><p className="mb-3 text-muted">{tx('{0} of {1} members answered.', d.answered, d.members)}</p>
    {!d.answered ? <Empty>{tx('Nobody has marked free times yet.')}</Empty> : <div className="grid items-start gap-6 lg:grid-cols-[1.5fr_1fr]"><div className="card overflow-x-auto p-4" tabIndex={0} role="group" aria-label={tx('When people are free')}><table className="w-full text-center"><thead><tr><th className="sr-only">{tx('Day')}</th>{PARTS.map(([k, l]) => <th key={k} scope="col" className="px-2 py-2 text-sm font-semibold">{tx(l)}</th>)}</tr></thead><tbody>{DAYS.map((x) => <tr key={x} className="border-t border-line"><th scope="row" className="pr-3 text-left font-medium">{weekday(x)}</th>{PARTS.map(([k, l]) => { const s = `${x}-${k}`, n = d.slots[s]?.count ?? 0; return <td key={k} className="p-1"><button aria-pressed={open === s} disabled={!n} onClick={() => setOpen(s)} aria-label={`${weekday(x)}, ${tx(l)}: ${n}`} className={`relative min-h-11 w-full overflow-hidden rounded-lg border font-semibold ${open === s ? 'border-link ring-2 ring-link' : 'border-line'}`}><span aria-hidden className="absolute inset-x-0 bottom-0 bg-gold/35" style={{ height: `${(100 * n) / max}%` }} /><span className="relative">{n}</span></button></td>; })}</tr>)}</tbody></table></div>
      {chosen && <section className="card p-5"><h2 className="text-xl">{weekday(+od)}, {tx(PARTS.find(([k]) => k === op)![1])}: {chosen.count}</h2>{chosen.names.length > 0 && <ul className="mt-2 columns-2 gap-6 text-[.9375rem] leading-loose">{chosen.names.map((n: string, i: number) => <li key={i}>{n}</li>)}</ul>}</section>}</div>}</>;
}
