'use client';
import { useRef, useState } from 'react';
import { api, ApiError } from '@/lib/api';
import { Field, Notice, useTx } from '../ui';
import { Grid } from './fields';

/** Another choir writes to us. The leaders read it in the dashboard. */
export function AskForm({ code, form }: { code: string; form: any }) {
  const tx = useTx(); const [title, setTitle] = useState(''); const [data, setData] = useState<any>({}); const [err, setErr] = useState<ApiError | null>(null); const [busy, setBusy] = useState(false); const [done, setDone] = useState(false); const trap = useRef<HTMLInputElement>(null); const on = (k: string) => (err?.field === k ? err.message : undefined);
  if (done) return <Notice kind="good">{tx('Thank you. Your request was sent. A leader will answer you by email.')}</Notice>;
  return <section className="card max-w-3xl border-t-4 border-t-gold p-6 sm:p-8"><h2 className="mb-5 text-2xl">{tx(form.title)}</h2><form className="space-y-5" onSubmit={async (e) => { e.preventDefault(); setBusy(true); setErr(null); try { await api(`/site/centres/${code}/ask`, 'POST', { title, data, website_url: trap.current?.value ?? '' }); setDone(true); } catch (x) { setErr(x as ApiError); } setBusy(false); }}><Field label={code === 'sponsors' ? 'Name of your company or organisation, or your own name' : 'Name of your choir or organisation'} required error={on('title')}>{(p) => <input {...p} className="input" minLength={2} maxLength={200} value={title} onChange={(e) => setTitle(e.target.value)} />}</Field><Grid fields={form.fields.map((f: any) => ({ ...f, private: false }))} data={data} set={setData} on={on} /><input ref={trap} tabIndex={-1} autoComplete="off" aria-hidden className="absolute -left-[9999px] size-px" />{err && !err.field && <Notice kind="bad">{err.message}</Notice>}<button className="btn-gold" disabled={busy}>{busy ? tx('Sending…') : tx('Send')}</button></form></section>;
}
const LANG: [string, string][] = [['rw', 'Kinyarwanda'], ['en', 'English'], ['fr', 'Français'], ['sw', 'Kiswahili']];
/** The listener chooses the language of the programme. */
export function Texts({ data }: { data: any }) {
  const tx = useTx(); const has = LANG.filter(([k]) => data[k]); const [at, setAt] = useState(data[tx.lang] ? tx.lang : has[0]?.[0]); if (!has.length) return null;
  return <div><div className="mb-4 flex flex-wrap gap-2" role="group" aria-label={tx('Language')}>{has.map(([k, l]) => <button key={k} type="button" aria-pressed={at === k} onClick={() => setAt(k as typeof at)} className={`btn btn-sm border ${at === k ? 'border-link bg-navy text-white' : 'border-line bg-card hover:bg-tint'}`}>{l}</button>)}</div><p lang={at} className="max-w-[68ch] whitespace-pre-wrap text-lg leading-relaxed">{data[at!]}</p></div>;
}
