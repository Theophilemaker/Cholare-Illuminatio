'use client';
import { useEffect, useMemo, useState } from 'react';
import { Download, Pencil, Printer, Save, Trash2 } from 'lucide-react';
import { api, ApiError, download } from '@/lib/api';
import { day, month } from '@/lib/format';
import { useData, Title, Wait } from './session';
import { Confirm } from './admin/fields';
import { Check, Empty, Field, Notice, useSite, useTx } from './ui';
import { FormModal, Select } from './work';

type Col = { k: string; label: string; kind: 'text' | 'choice' | 'date' | 'time' | 'number' | 'money' };
type Src = { code: string; label: string; by_date: boolean; columns: Col[] };
type Setup = { source: string; columns: string[]; since: string | null; until: string | null; where: Record<string, string[]>; text: string; group: string };
type Saved = { id: string; name: string; is_shared: boolean; mine: boolean; by: string; setup: Setup };
type Out = { head: Col[]; rows: (string | number | null)[][]; count: number; lines: number; shown: number; cut: boolean; choices: Record<string, string[]>; totals: Record<string, number | string | null> };

const fresh = (s: Src): Setup => ({ source: s.code, columns: s.columns.slice(0, 6).map((c) => c.k), since: null, until: null, where: {}, text: '', group: '' });
const words = (v: string) => v.replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase());
const num = (v: unknown) => (v === null || v === undefined ? '–' : Number(v).toLocaleString('en-US'));

export function ReportBuilder() {
  const tx = useTx(); const { identity } = useSite().site; const { data: d, error, load } = useData<{ sources: Src[]; saved: Saved[]; currency: string }>('/report-builder');
  const [s, setS] = useState<Setup | null>(null); const [open, setOpen] = useState<Saved | null>(null); const [out, setOut] = useState<Out | null>(null); const [err, setErr] = useState(''); const [ask, setAsk] = useState(''); const [ok, setOk] = useState(''); const [busy, setBusy] = useState(false);
  const setup = s ?? (d?.sources.length ? fresh(d.sources[0]) : null); const key = JSON.stringify(setup);
  useEffect(() => { if (!setup?.columns.length) return; let live = true; setErr(''); const t = setTimeout(() => { api<Out>('/report-builder/preview', 'POST', setup).then((x) => live && setOut(x)).catch((e) => live && setErr((e as ApiError).message)); }, 300); return () => { live = false; clearTimeout(t); }; }, [key]); // eslint-disable-line
  const src = useMemo(() => d?.sources.find((x) => x.code === setup?.source), [d, setup?.source]);
  if (!d || !setup || !src) return d && !d.sources.length ? <Notice>{tx('Your role does not allow this page. Ask the President or the Admin.')}</Notice> : <Wait error={error} />;
  const set = (p: Partial<Setup>) => { setS({ ...setup, ...p }); setOk(''); };
  const show = (c: Col, v: string | number | null) => { if (v === null || v === '') return c.kind === 'choice' ? tx('Not set') : '–';
    if (c.kind === 'number' || c.kind === 'money') return num(v); const t = String(v);
    if (/^\d{4}-\d\d$/.test(t)) return `${month(+t.slice(5) - 1)} ${t.slice(0, 4)}`;
    if (c.kind === 'date') return day(t); if (c.kind === 'time') return `${day(t)}, ${t.slice(11, 16)}`; return c.kind === 'choice' ? tx(words(t)) : t; };
  const flip = (k: string, on: boolean) => set({ columns: on ? src.columns.map((c) => c.k).filter((x) => x === k || setup.columns.includes(x)) : setup.columns.filter((x) => x !== k) });
  const pick = (k: string, v: string, on: boolean) => { const a = on ? [...(setup.where[k] ?? []), v] : (setup.where[k] ?? []).filter((x) => x !== v); const w = { ...setup.where, [k]: a }; if (!a.length) delete w[k]; set({ where: w }); };
  const file = async (ext: string) => { setBusy(true); setErr(''); try { await download(`/report-builder/file.${ext}`, setup, `cims-${setup.source}.${ext}`); } catch (e) { setErr((e as ApiError).message); } setBusy(false); };
  const right = (c: Col) => (c.kind === 'number' || c.kind === 'money' ? 'text-right tabular-nums' : ''); const most = setup.group && out ? Math.max(1, ...out.rows.map((r) => Number(r[1]))) : 1;
  const name = open?.name ?? tx(src.label);
  return <><div className="no-print"><Title sub={tx('Choose what you want to know. The table below changes at once. Save it to use it again, or download it.')}>{tx('Report builder')}</Title>
    {d.saved.length > 0 && <section className="mb-6"><h2 className="mb-2 text-xl">{tx('Saved reports')}</h2><ul className="flex flex-wrap gap-2">{d.saved.map((r) => <li key={r.id}><button aria-pressed={open?.id === r.id} onClick={() => { setS(r.setup); setOpen(r); setOk(''); }} className={`btn btn-sm border ${open?.id === r.id ? 'border-link bg-navy text-white' : 'border-line bg-card hover:bg-tint'}`}>{r.name}{!r.mine && <span className="font-normal opacity-85">({r.by})</span>}</button></li>)}</ul></section>}
    <section className="card mb-6 space-y-5 p-5"><div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4"><Select label={tx('Report about')} value={setup.source} onChange={(v) => { setS(fresh(d.sources.find((x) => x.code === v)!)); setOpen(null); setOut(null); }} options={d.sources.map((x) => [x.code, x.label])} />
        {src.by_date && <><Field label="From">{(p) => <input {...p} type="date" className="input" value={setup.since ?? ''} onChange={(e) => set({ since: e.target.value || null })} />}</Field><Field label="To">{(p) => <input {...p} type="date" className="input" value={setup.until ?? ''} onChange={(e) => set({ until: e.target.value || null })} />}</Field></>}
        <Field label="Contains the words">{(p) => <input {...p} type="search" className="input" maxLength={80} value={setup.text} onChange={(e) => set({ text: e.target.value })} />}</Field>
        <Select label={tx('Count by')} value={setup.group} onChange={(v) => set({ group: v ?? '' })} options={[['', 'No, show every line'], ...src.columns.filter((c) => c.kind !== 'number' && c.kind !== 'money').map((c): [string, string] => [c.k, c.label])]} /></div>
      <fieldset><legend className="label">{tx('Columns')}</legend><div className="flex flex-wrap gap-x-5">{src.columns.map((c) => <Check key={c.k} label={tx(c.label)} checked={setup.columns.includes(c.k)} onChange={(v) => flip(c.k, v)} />)}</div></fieldset>
      {out && <div className="flex flex-wrap items-start gap-3">{src.columns.filter((c) => c.kind === 'choice' && (out.choices[c.k]?.length ?? 0) > 1).map((c) => <details key={setup.source + c.k} className="rounded-xl border border-line px-3"><summary className="min-h-11 cursor-pointer py-2.5 font-semibold">{tx('Only')}: {tx(c.label)}{setup.where[c.k] && ` (${setup.where[c.k].length})`}</summary><div className="max-h-60 overflow-y-auto pb-2">{out.choices[c.k].map((v) => <Check key={v} label={show(c, v)} checked={!!setup.where[c.k]?.includes(v)} onChange={(on) => pick(c.k, v, on)} />)}</div></details>)}</div>}</section>
    <div className="mb-5 flex flex-wrap gap-3"><button className="btn-gold" disabled={busy || !setup.columns.length} onClick={() => file('xlsx')}><Download size={17} aria-hidden />Excel</button><button className="btn-soft" disabled={busy || !setup.columns.length} onClick={() => file('csv')}><Download size={17} aria-hidden />CSV</button><button className="btn-soft" onClick={() => window.print()}><Printer size={17} aria-hidden />{tx('Print or save as PDF')}</button>
      <button className="btn-soft" disabled={!setup.columns.length} onClick={() => setAsk('new')}><Save size={17} aria-hidden />{tx('Save as a new report')}</button>{open?.mine && <><button className="btn-soft" onClick={() => setAsk('edit')}><Pencil size={17} aria-hidden />{tx('Save the changes')}</button><button className="btn-bad" onClick={() => setAsk('delete')}><Trash2 size={17} aria-hidden />{tx('Delete')}</button></>}</div>
    <div aria-live="polite" className="empty:hidden">{ok && <div className="mb-4"><Notice kind="good">{ok}</Notice></div>}{err && <div className="mb-4"><Notice kind="bad">{err}</Notice></div>}{!setup.columns.length && <Notice kind="warn">{tx('Choose at least one column.')}</Notice>}{out?.cut && <Notice kind="warn">{tx('There are too many records. Only the first 10,000 are counted. Choose shorter dates.')}</Notice>}</div></div>
    <div className="mb-5 hidden border-b-4 border-gold pb-4 print:block"><p className="font-serif text-lg">{identity.name}</p><h1 className="text-3xl">{name}</h1>{(setup.since || setup.until) && <p>{setup.since ? day(setup.since) : '…'} – {setup.until ? day(setup.until) : '…'}</p>}</div>
    {!out ? !err && <Wait /> : !out.rows.length ? <Empty>{tx('No record fits these choices.')}</Empty> : <section aria-label={name}><p className="mb-3 text-muted" role="status">{tx('Records: {0}', num(out.count))}{out.lines > out.shown && <>. {tx('You see the first {0} lines. The file has all of them.', out.shown)}</>}</p>
      <div className="card overflow-x-auto print:overflow-visible print:border-0" tabIndex={0} role="group" aria-label={tx('Table')}><table className="w-full text-left text-[.9375rem]"><thead><tr className="border-b-2 border-line">{out.head.map((c) => <th key={c.k} scope="col" className={`whitespace-nowrap px-3 py-2.5 ${right(c)}`}>{tx(c.label)}{c.kind === 'money' && ` (${d.currency})`}</th>)}</tr></thead>
        <tbody>{out.rows.map((r, i) => <tr key={i} className="border-b border-line last:border-0 print:break-inside-avoid">{out.head.map((c, j) => <td key={c.k} className={`px-3 py-2 ${right(c)} ${c.k === 'number' || c.kind === 'date' || c.kind === 'time' ? 'whitespace-nowrap' : ''}`}>{setup.group && j === 1 ? <span className="flex items-center justify-end gap-3"><span aria-hidden className="hidden h-2 w-32 rounded bg-tint sm:block"><span className="block h-full rounded bg-gold" style={{ width: `${(100 * Number(r[1])) / most}%` }} /></span>{num(r[1])}</span> : show(c, r[j])}</td>)}</tr>)}</tbody>
        {Object.keys(out.totals).length > 0 && <tfoot><tr className="border-t-2 border-line font-semibold">{out.head.map((c, j) => <td key={c.k} className={`px-3 py-2.5 ${right(c)}`}>{c.k in out.totals ? num(out.totals[c.k]) : c.k === 'n' ? num(out.count) : j === 0 ? tx('Total') : ''}</td>)}</tr></tfoot>}</table></div>
      {'amount' in out.totals && <p className="mt-2 text-sm text-muted">{tx('The total is income minus expenses, from approved records only.')}</p>}</section>}
    {(ask === 'new' || ask === 'edit') && <FormModal title={tx(ask === 'new' ? 'Save as a new report' : 'Save the changes')} fields={['name']} start={{ name: ask === 'edit' ? open!.name : '', is_shared: ask === 'edit' ? open!.is_shared : false }} onClose={() => setAsk('')} save={async (v) => { const r = await api<Saved>(ask === 'new' ? '/report-builder/saved' : `/report-builder/saved/${open!.id}`, ask === 'new' ? 'POST' : 'PUT', { ...v, setup }); await load(); setOpen(r); setS(r.setup); setOk(tx('Saved.')); }}>{({ v, set: put, T }) => <>{T('name', tx('Name'), { required: true, maxLength: 120 })}<Check label={tx('Other leaders who may see these records can use it too')} checked={v.is_shared} onChange={(x) => put({ is_shared: x })} /></>}</FormModal>}
    {ask === 'delete' && <Confirm text={tx('Delete “{0}”? The records stay.', open!.name)} yes={tx('Delete')} onClose={() => setAsk('')} onYes={async () => { await api(`/report-builder/saved/${open!.id}`, 'DELETE'); setOpen(null); setS(null); await load(); }} />}</>;
}
