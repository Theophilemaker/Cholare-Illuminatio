'use client';
import { useState } from 'react';
import { Plus, Trash2 } from 'lucide-react';
import { api, ApiError } from '@/lib/api';
import { useData, Wait } from './session';
import { Modal, Notice, useTx } from './ui';

/** What must be ready before an activity, and who does it. */
export function Checklist({ e, onClose }: { e: { id: string; title: string }; onClose: () => void }) {
  const tx = useTx(); const { data: d, error } = useData<any>(`/events/${e.id}/checklist`);
  return <Modal open wide onClose={onClose} title={tx('Checklist for {0}', e.title)}>{d ? <Rows id={e.id} start={d.items} people={d.people} onClose={onClose} /> : <Wait error={error} />}</Modal>;
}
function Rows({ id, start, people, onClose }: { id: string; start: any[]; people: any[]; onClose: () => void }) {
  const tx = useTx(); const [rows, setRows] = useState<any[]>(start.length ? start : [{ id: '', label: '', user_id: null, done: false }]); const [err, setErr] = useState(''); const [busy, setBusy] = useState(false); const ch = (i: number, p: object) => setRows(rows.map((r, n) => (n === i ? { ...r, ...p } : r)));
  const save = async () => { setBusy(true); try { await api(`/events/${id}/checklist`, 'PUT', rows.filter((r) => r.label.trim()).map(({ id: i, label, user_id, done }) => ({ id: i, label, user_id, done }))); onClose(); } catch (e) { setErr((e as ApiError).message); setBusy(false); } };
  return <div className="space-y-4"><p className="text-muted">{tx('Give each point to a person. They get a notice and can tick it themselves.')}</p><ul className="space-y-3">{rows.map((r, i) => <li key={i} className="flex flex-wrap items-center gap-2"><input type="checkbox" className="size-5 accent-[var(--navy)]" aria-label={tx('Done: {0}', r.label || i + 1)} checked={r.done} onChange={(e) => ch(i, { done: e.target.checked })} /><input className="input min-w-[min(12rem,100%)] flex-1" aria-label={tx('Point {0}', i + 1)} placeholder={tx('For example: bring the sound system')} maxLength={200} value={r.label} onChange={(e) => ch(i, { label: e.target.value })} /><select className="input w-auto" aria-label={tx('Person for point {0}', i + 1)} value={r.user_id ?? ''} onChange={(e) => ch(i, { user_id: e.target.value || null })}><option value="">{tx('Nobody yet')}</option>{people.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</select><button type="button" className="grid size-11 place-items-center text-bad" aria-label={tx('Remove point {0}', i + 1)} onClick={() => setRows(rows.filter((_, n) => n !== i))}><Trash2 size={18} /></button></li>)}</ul>
    <button type="button" className="btn-soft btn-sm" disabled={rows.length > 59} onClick={() => setRows([...rows, { id: '', label: '', user_id: null, done: false }])}><Plus size={16} aria-hidden />{tx('Add point')}</button>{err && <Notice kind="bad">{err}</Notice>}<div><button className="btn-gold" disabled={busy} onClick={save}>{tx('Save')}</button></div></div>;
}
/** The points of the signed-in person. */
export function MyPoints({ id, rows, onDone }: { id: string; rows: any[]; onDone: () => void }) {
  const tx = useTx(); const [err, setErr] = useState('');
  return <fieldset className="mt-3 rounded-lg border border-line p-3"><legend className="px-1 text-sm font-semibold">{tx('You prepare')}</legend>{rows.map((r) => <label key={r.id} className="flex min-h-10 items-center gap-3"><input type="checkbox" className="size-5 accent-[var(--navy)]" checked={r.done} onChange={(e) => api(`/events/${id}/checklist/${r.id}`, 'PUT', { done: e.target.checked }).then(() => { setErr(''); onDone(); }).catch((x: ApiError) => setErr(x.message))} /><span>{r.label}</span></label>)}{err && <p role="alert" className="text-sm text-bad">{err}</p>}</fieldset>;
}
