'use client';
import { useState } from 'react';
import { api, ApiError } from '@/lib/api';
import { day, when } from '@/lib/format';
import { Files } from './files';
import { useData, Wait } from './session';
import { Badge, Field, Modal, Notice, useSite, useTx } from './ui';
import { FormModal, PeoplePicker, Select, TASK, type Options } from './work';

const PR: [string, string][] = [['low', 'Low'], ['normal', 'Normal'], ['high', 'High'], ['urgent', 'Urgent']];
export const AREA: [string, string][] = [['', 'No category'], ['music', 'Music'], ['liturgy', 'Liturgy'], ['event', 'Activities'], ['members', 'Members'], ['finance', 'Finance'], ['communication', 'Communication'], ['logistics', 'Transport and material'], ['documents', 'Documents'], ['other', 'Other']];
const area = (k: string) => AREA.find(([x]) => x === k)?.[1] ?? k;
export const Due = ({ t }: { t: any }) => { const tx = useTx(); return t.due_on ? <span className={t.overdue ? 'font-semibold text-bad' : ''}>{t.overdue ? tx('Overdue since') : tx('Due')} {day(t.due_on)}</span> : null; };

export function TaskForm({ task, opts, onClose, onSaved, meeting }: { task?: any; opts: Options; onClose: () => void; onSaved: () => void; meeting?: { id: string; committee_id: string | null } }) { const tx = useTx();
  const start = { title: '', description: '', category: '', priority: 'normal', due_on: null, committee_id: meeting?.committee_id ?? (opts.tasks_all ? null : opts.committees[0]?.id ?? null), meeting_id: meeting?.id ?? null, assignee_ids: [] };
  const from = task ? Object.fromEntries(Object.keys(start).map((k) => [k, task[k]])) : start;
  return <FormModal title={task ? tx('Edit task') : tx('New task')} start={from} fields={['title', 'due_on', 'assignee_ids', 'committee_id']} onClose={onClose} save={async (v) => { await api('/tasks' + (task ? '/' + task.id : ''), task ? 'PUT' : 'POST', v); onSaved(); }}>{({ v, set, on, T }) => <>
    {T('title', tx('What must be done?'), { required: true, maxLength: 200 })}{T('description', tx('Details'), { rows: 4 })}
    <div className="grid gap-5 sm:grid-cols-2">{T('due_on', tx('Due date'), { type: 'date' })}<Select label={tx('Priority')} value={v.priority} onChange={(x) => set({ priority: x })} options={PR} /><Select label={tx('Category')} value={v.category} onChange={(x) => set({ category: x ?? '' })} options={AREA} /><Select label={tx('Committee')} value={v.committee_id} error={on('committee_id')} onChange={(x) => set({ committee_id: x })} options={[...(opts.tasks_all ? [['', 'None']] as [string, string][] : []), ...opts.committees.map((c): [string, string] => [c.id, c.name])]} /></div>
    <PeoplePicker label={tx('Who does it')} people={opts.people} value={v.assignee_ids} onChange={(x) => set({ assignee_ids: x })} error={on('assignee_ids') && 'Choose at least one active member.'} /></>}</FormModal>;
}

export function TaskDetail({ id, opts, onClose, onChange }: { id: string; opts: Options | null; onClose: () => void; onChange: () => void }) { const tx = useTx();
  const { data: t, error, setData } = useData<any>(`/tasks/${id}`); const [note, setNote] = useState(''); const [err, setErr] = useState(''); const [busy, setBusy] = useState(false); const [edit, setEdit] = useState(false); const tz = useSite().site.timezone;
  if (!t) return <Modal open onClose={onClose} title={tx('Task')}><Wait error={error} /></Modal>;
  const go = async (status: string) => { setBusy(true); setErr(''); try { setData(await api(`/tasks/${id}/progress`, 'POST', { status, note })); setNote((n) => (n === note ? '' : n)); // keep text typed meanwhile
     onChange(); } catch (e) { setErr((e as ApiError).message); } setBusy(false); };
  const closed = ['completed', 'cancelled'].includes(t.status);
  const moves: [string, string][] = t.can_manage ? (closed ? [['in_progress', 'Open again']] : [...(t.status === 'under_review' ? [['in_progress', 'Send back']] : t.status === 'pending' ? [['in_progress', 'Start']] : []), ['completed', 'Mark as completed'], ['cancelled', 'Cancel task']] as [string, string][])
    : closed || !t.mine ? [] : [...(t.status !== 'in_progress' ? [['in_progress', t.status === 'pending' ? 'Start' : 'Continue working']] : []), ...(t.status !== 'under_review' ? [['under_review', 'Ready to check']] : [])] as [string, string][];
  if (edit && opts) return <TaskForm task={t} opts={opts} onClose={() => setEdit(false)} onSaved={async () => { setData(await api(`/tasks/${id}`)); onChange(); }} />;
  return <Modal open wide onClose={onClose} title={t.title}><div className="space-y-5"><p className="flex flex-wrap items-center gap-x-3 gap-y-2"><Badge kind={TASK[t.status][1]}>{TASK[t.status][0]}</Badge>{['high', 'urgent'].includes(t.priority) && <Badge kind="bad">{t.priority === 'urgent' ? tx('Urgent') : tx('High priority')}</Badge>}{t.category && <Badge>{tx(area(t.category))}</Badge>}<Due t={t} /></p>
    {t.description && <p className="whitespace-pre-wrap leading-relaxed">{t.description}</p>}<p className="text-[.9375rem] text-muted">{tx('For')}{' '}{t.assignees.join(', ')}. {t.creator && tx('Created by {0}. ', t.creator)}{t.committee && tx('Committee: {0}.', t.committee)}</p>
    {(t.mine || t.can_manage) && <div className="border-t border-line pt-4"><Field label={tx('Progress note, link or proof of completion')}>{(x) => <textarea {...x} rows={2} maxLength={4000} value={note} onChange={(e) => setNote(e.target.value)} className="input" />}</Field><div className="mt-3 flex flex-wrap gap-2">{note.trim() && !(closed && !t.can_manage) && <button disabled={busy} className="btn-gold btn-sm" onClick={() => go(t.status)}>{tx('Save note')}</button>}{moves.map(([k, l], i) => <button key={k} disabled={busy} className={k === 'cancelled' ? 'btn-bad btn-sm' : i === 0 && !note.trim() ? 'btn-gold btn-sm' : 'btn-soft btn-sm'} onClick={() => go(k)}>{l}</button>)}{t.can_manage && opts && <button className="btn-soft btn-sm" onClick={() => setEdit(true)}>{tx('Edit')}</button>}</div></div>}
    {err && <Notice kind="bad">{err}</Notice>}<Files kind="task" id={id} plain />
    <div><h3 className="mb-2 font-semibold">{tx('History')}</h3><ul className="space-y-2 text-[.9375rem]">{t.updates.map((u: any, i: number) => <li key={i}><span className="text-muted">{when(u.created_at, tz)}, {u.by}:</span> {TASK[u.status][0]}{u.note && <span className="block whitespace-pre-wrap">{u.note}</span>}</li>)}</ul></div></div></Modal>;
}
export const TaskRow = ({ t, open }: { t: any; open: () => void }) => { const tx = useTx(); return <li className="flex flex-wrap items-center gap-x-4 gap-y-2 p-4"><div className="min-w-[min(13rem,100%)] flex-1"><p className="font-semibold">{t.title}</p><p className="text-sm text-muted">{t.assignees.join(', ')}{t.committee && `, ${t.committee}`}{t.category && `. ${tx(area(t.category))}`}</p></div><span className="text-sm"><Due t={t} /></span>{['high', 'urgent'].includes(t.priority) && <Badge kind="bad">{t.priority === 'urgent' ? tx('Urgent') : tx('High priority')}</Badge>}<Badge kind={TASK[t.status][1]}>{TASK[t.status][0]}</Badge><button className="btn-soft btn-sm" onClick={open}>{tx('Open')}<span className="sr-only"> {t.title}</span></button></li>; };
