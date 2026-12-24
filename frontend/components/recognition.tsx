'use client';
import { useState } from 'react';
import { Award, Plus } from 'lucide-react';
import { api, ApiError } from '@/lib/api';
import { day, toLocalInput } from '@/lib/format';
import { Confirm } from './admin/fields';
import { useData, useUser, Title, Wait } from './session';
import { Badge, Empty, Notice, useSite, useTx } from './ui';
import { FormModal, Select, useOptions } from './work';
import { word } from './documents';

const KIND: [string, string][] = [['attendance', 'Faithful attendance'], ['commitment', 'Commitment'], ['improvement', 'Musical progress'], ['service', 'Service'], ['leadership', 'Good leadership'], ['achievement', 'Achievement']];
const STONE: Record<string, string> = { years: 'Years in the choir', attendance: 'Activities attended', lessons: 'Lessons completed', quizzes: 'Quizzes taken' };

export function Recognition() { const tx = useTx();
  const { data: d, error, load } = useData<any>('/recognition'); const { can, user } = useUser(); const boss = can('recognition.manage'); const [edit, setEdit] = useState<any>(null); const [del, setDel] = useState<any>(null); const [err, setErr] = useState(''); const tz = useSite().site.timezone; const today = toLocalInput(new Date().toISOString(), tz).slice(0, 10);
  const blank = { user_id: '', kind: 'service', title: '', text: '', awarded_on: today };
  const share = async (a: any) => { try { await api(`/recognition/${a.id}/share`, 'POST', { shared: !a.is_shared }); load(); } catch (e) { setErr((e as ApiError).message); } };
  return <><Title sub={tx('Thank you to those who serve the choir with their voice, time and talent.')} action={boss && <button className="btn-gold" onClick={() => setEdit(blank)}><Plus size={18} aria-hidden />{tx('Recognise a member')}</button>}>{tx('Recognition')}</Title>
    {!d ? <Wait error={error} /> : <div className="space-y-10">{err && <Notice kind="bad">{err}</Notice>}
      <section><h2 className="mb-3 text-xl">{tx('My achievements')}</h2><dl className="card mb-4 grid divide-line max-lg:divide-y sm:grid-cols-2 lg:grid-cols-4 lg:divide-x">{d.milestones.map((m: any) => <div key={m.kind} className="p-5"><dt className="text-sm text-muted">{tx(STONE[m.kind])}</dt><dd className="font-serif text-4xl font-semibold tabular-nums">{m.count}</dd><dd className="mt-1 text-sm">{m.next ? <>{tx('Next milestone:')}{' '}{m.next}</> : tx('Every milestone reached')}</dd></div>)}</dl>
        {d.mine.length ? <ul className="card divide-y divide-line">{d.mine.map((a: any) => <li key={a.id} className="flex flex-wrap items-center gap-x-4 gap-y-2 p-4"><Award size={24} className="shrink-0 text-warn" aria-hidden /><div className="min-w-[min(13rem,100%)] flex-1"><p className="font-semibold">{a.title}</p>{a.text && <p>{a.text}</p>}<p className="text-sm text-muted">{tx(word(KIND, a.kind))}, {day(a.awarded_on)}, {a.by}</p></div><label className="flex min-h-11 items-center gap-2.5 text-[.9375rem]"><input type="checkbox" className="size-5 accent-[var(--link)]" checked={a.is_shared} onChange={() => share(a)} />{tx('Members can see it')}</label></li>)}</ul> : <p className="text-muted">{tx('When a leader recognises you, it appears here.')}</p>}</section>
      {boss && <Ideas pick={(x) => setEdit({ ...blank, ...x })} />}
      <section><h2 className="mb-3 text-xl">{tx('Recognised members')}</h2>{d.wall.length ? <ul className="grid gap-4 md:grid-cols-2">{d.wall.map((a: any) => <li key={a.id} className="card flex flex-col p-5"><div className="flex items-start justify-between gap-3"><h3 className="text-lg font-semibold">{a.name}</h3><Badge kind="good">{tx(word(KIND, a.kind))}</Badge></div><p className="mt-1 font-serif text-xl">{a.title}</p>{a.text && <p className="mt-1">{a.text}</p>}<p className="mt-auto pt-3 text-sm text-muted">{day(a.awarded_on)}{!a.is_shared && <>. <span>{tx('Hidden from members by')}{' '}{a.name}</span></>}</p>{boss && a.user_id !== user.id && <div className="mt-3 flex gap-2"><button className="btn-soft btn-sm" onClick={() => setEdit(a)}>{tx('Edit')}<span className="sr-only"> {a.title}</span></button><button className="btn-bad btn-sm" onClick={() => setDel(a)}>{tx('Delete')}<span className="sr-only"> {a.title}</span></button></div>}</li>)}</ul> : <Empty>{tx('No member has been recognised yet.')}</Empty>}</section></div>}
    {edit && <AwardForm a={edit} onClose={() => setEdit(null)} onSaved={load} />}{del && <Confirm text={tx('Delete this recognition?')} yes={tx('Delete')} onClose={() => setDel(null)} onYes={async () => { await api(`/recognition/${del.id}`, 'DELETE'); setDel(null); load(); }} />}</>;
}
function Ideas({ pick }: { pick: (x: any) => void }) {
  const { data } = useData<any[]>('/recognition/ideas'); const tx = useTx(); if (!data?.length) return null;
  return <section><h2 className="mb-1 text-xl">{tx('Ideas from the records')}</h2><p className="mb-3 text-muted">{tx('CIMS only counts. You decide who is recognised.')}</p><ul className="card divide-y divide-line">{data.map((x, i) => <li key={i} className="flex flex-wrap items-center gap-3 p-4"><div className="min-w-[min(13rem,100%)] flex-1"><p className="font-semibold">{x.name}</p><p className="text-sm text-muted">{x.kind === 'years' ? tx('In the choir for {0} years this month', x.a) : tx('Came to {0} of {1} activities in the last 90 days', x.a, x.b)}</p></div><button className="btn-soft btn-sm" onClick={() => pick({ user_id: x.user_id, kind: x.kind === 'years' ? 'commitment' : 'attendance', title: x.kind === 'years' ? tx("{0} years in the choir", x.a) : tx('Faithful attendance') })}>{tx('Recognise')}<span className="sr-only"> {x.name}</span></button></li>)}</ul></section>;
}
function AwardForm({ a, onClose, onSaved }: { a: any; onClose: () => void; onSaved: () => void }) { const tx = useTx();
  const opts = useOptions(); const { user } = useUser(); if (!opts) return null;
  return <FormModal title={a.id ? tx('Edit recognition') : tx('Recognise a member')} fields={['user_id', 'title', 'awarded_on']} start={{ user_id: a.user_id, kind: a.kind, title: a.title, text: a.text, awarded_on: a.awarded_on }} onClose={onClose} save={async (v) => { if (!v.user_id) throw new ApiError('Choose an active member.', 0, 'user_id'); await api('/recognition' + (a.id ? '/' + a.id : ''), a.id ? 'PUT' : 'POST', v); onSaved(); }}>{({ v, set, on, T }) => <>
    <Select label={tx('Member')} value={v.user_id} error={on('user_id')} onChange={(x) => set({ user_id: x })} options={[['', 'Choose…'], ...opts.people.filter((p) => p.id !== user.id).map((p): [string, string] => [p.id, p.name])]} /><div className="grid gap-5 sm:grid-cols-2"><Select label={tx('Reason')} value={v.kind} onChange={(x) => set({ kind: x })} options={KIND} />{T('awarded_on', tx('Date'), { type: 'date', required: true })}</div>{T('title', tx('Title'), { required: true, maxLength: 160 }, tx('For example: Prepared the Easter concert'))}{T('text', tx('A few words of thanks'), { rows: 3, maxLength: 1000 })}</>}</FormModal>;
}
