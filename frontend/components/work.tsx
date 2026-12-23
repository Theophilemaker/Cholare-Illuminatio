'use client';
import { useState, type FormEvent, type ReactNode } from 'react';
import { ApiError } from '@/lib/api';
import { useData } from './session';
import { Field, Modal, Notice, useTx } from './ui';

export type Person = { id: string; name: string; family: string };
export type Options = { people: Person[]; committees: { id: string; name: string; members: string[] }[]; tasks: boolean; meetings: boolean; tasks_all: boolean; meetings_all: boolean };
export const useOptions = () => useData<Options>('/work/options').data;

export const TASK: Record<string, [string, 'good' | 'bad' | 'warn' | 'info']> = { pending: ['Not started', 'info'], in_progress: ['In progress', 'warn'], under_review: ['Ready to check', 'warn'], completed: ['Completed', 'good'], cancelled: ['Cancelled', 'bad'] };

export function PeoplePicker({ label, people, value, onChange, error }: { label: string; people: Person[]; value: string[]; onChange: (v: string[]) => void; error?: string }) { const tx = useTx();
  const [q, setQ] = useState('');
  const shown = people.filter((p) => (p.name + ' ' + p.family).toLowerCase().includes(q.toLowerCase()));
  return <fieldset><legend className="label">{label} <span className="font-normal text-muted">({value.length} {tx('chosen)')}</span></legend><input type="search" aria-label={tx('Search: {0}', label)} placeholder={tx('Search a name or family')} value={q} onChange={(e) => setQ(e.target.value)} className="input rounded-b-none" />
    <div className="max-h-48 overflow-y-auto rounded-b-lg border border-t-0 border-line px-3 py-1.5" tabIndex={0} role="group" aria-label={label}>{shown.map((p) => <label key={p.id} className="flex min-h-10 items-center gap-3"><input type="checkbox" className="size-5 accent-[var(--navy)]" checked={value.includes(p.id)} onChange={(e) => onChange(e.target.checked ? [...value, p.id] : value.filter((x) => x !== p.id))} /><span>{p.name}{p.family && <span className="text-sm text-muted">, {p.family}</span>}</span></label>)}{!shown.length && <p className="py-2 text-muted">{tx('No one matches.')}</p>}</div>
    {shown.length > 1 && <button type="button" className="link mt-1 py-1.5 text-sm" onClick={() => onChange(shown.every((p) => value.includes(p.id)) ? value.filter((v) => !shown.some((p) => p.id === v)) : [...new Set([...value, ...shown.map((p) => p.id)])])}>{shown.every((p) => value.includes(p.id)) ? tx('Clear') : tx('Choose all shown')}</button>}
    {error && <p role="alert" className="mt-1 text-sm font-medium text-bad">{error}</p>}</fieldset>;
}

/** A dialog form that keeps what was typed and shows the server's message beside the right field. */
export function FormModal({ title, start, save, onClose, children, saveLabel = 'Save', fields }: { title: string; start: any; save: (v: any) => Promise<unknown>; onClose: () => void; saveLabel?: string; fields: string[]; children: (c: { v: any; set: (p: object) => void; on: (f: string) => string | undefined; T: (k: string, label: string, p?: any, hint?: string) => ReactNode }) => ReactNode }) { const tx = useTx();
  const [v, setV] = useState(start); const [err, setErr] = useState<ApiError | null>(null); const [busy, setBusy] = useState(false);
  const set = (p: object) => setV((o: any) => ({ ...o, ...p })); const on = (f: string) => (err?.field === f ? err.message : undefined);
  const T = (k: string, label: string, p: any = {}, hint?: string) => <Field label={label} required={p.required} error={on(k)} hint={hint}>{(x) => p.rows ? <textarea {...x} {...p} className="input" value={v[k] ?? ''} onChange={(e) => set({ [k]: e.target.value })} /> : <input {...x} {...p} className="input" value={v[k] ?? ''} onChange={(e) => set({ [k]: e.target.value || (p.type === 'date' ? null : '') })} />}</Field>;
  const submit = async (e: FormEvent) => { e.preventDefault(); setBusy(true); setErr(null); try { await save(v); onClose(); } catch (x) { setErr(x as ApiError); setBusy(false); } };
  return <Modal open wide onClose={onClose} title={title}><form onSubmit={submit} className="space-y-5">{children({ v, set, on, T })}{err && !fields.includes(err.field) && <Notice kind="bad">{err.message}</Notice>}<button disabled={busy} className="btn-gold">{busy ? tx('Saving…') : tx(saveLabel)}</button></form></Modal>;
}
export const Select = ({ label, value, onChange, options, error }: { label: string; value: string | null; onChange: (v: string | null) => void; options: [string, string][]; error?: string }) => { const tx = useTx(); return <Field label={label} error={error}>{(x) => <select {...x} className="input" value={value ?? ''} onChange={(e) => onChange(e.target.value || null)}>{options.map(([k, l]) => <option key={k} value={k}>{tx(l)}</option>)}</select>}</Field>; };
