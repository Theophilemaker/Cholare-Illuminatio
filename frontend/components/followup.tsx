'use client';
import { useState } from 'react';
import { ArrowLeft, Phone } from 'lucide-react';
import { api, ApiError } from '@/lib/api';
import { day, toLocalInput, when } from '@/lib/format';
import { useData, Title, Wait } from './session';
import { Badge, Check, Empty, Notice, useSite, useTx } from './ui';
import { FormModal, Select } from './work';

const KIND: [string, string][] = [['call', 'Phone call'], ['visit', 'Visit'], ['message', 'Message'], ['talk', 'Talk at rehearsal']];
const MARK: Record<string, [string, 'good' | 'bad' | 'warn']> = { present: ['Present', 'good'], late: ['Late', 'warn'], excused: ['Excused', 'warn'], absent: ['Absent', 'bad'] };
const Tel = ({ n }: { n: string }) => <a className="link inline-flex items-center gap-1" href={`tel:${n.replace(/[^+\d]/g, '')}`}><Phone size={15} aria-hidden />{n}</a>;

/** Suivi des membres. */
export function FollowUp() {
  const tx = useTx(); const { data: d, error, load } = useData<any[]>('/followup'); const [open, setOpen] = useState<string | null>(null); const [all, setAll] = useState(false); const [q, setQ] = useState('');
  if (open) return <Person id={open} onBack={() => { setOpen(null); load(); }} />;
  const rows = d?.filter((x) => (all || q || x.attention || x.due) && (x.name + ' ' + x.section + ' ' + x.family).toLowerCase().includes(q.toLowerCase()));
  return <><Title sub={tx('See who was often absent, contact the person kindly, and note when to call again. An excused absence does not count.')}>{tx('Follow-up of members')}</Title>
    <div className="mb-5 flex flex-wrap items-center gap-x-6 gap-y-3"><input type="search" className="input max-w-sm" aria-label={tx('Search members')} placeholder={tx('Name, voice or family')} value={q} onChange={(e) => setQ(e.target.value)} /><Check label={tx('Show all members')} checked={all} onChange={setAll} /></div>
    {!rows ? <Wait error={error} /> : rows.length ? <ul className="card divide-y divide-line">{rows.map((x) => <li key={x.id} className="flex flex-wrap items-center gap-x-4 gap-y-2 p-4"><div className="min-w-[min(13rem,100%)] flex-1"><p className="font-semibold">{x.name}</p><p className="text-sm text-muted">{[x.section && tx(x.section), x.family].filter(Boolean).join(', ')}{x.phone && <> <Tel n={x.phone} /></>}</p><p className="text-sm text-muted">{x.recorded ? tx('Absent {0} of the last {1} activities', x.absent, x.recorded) : tx('No attendance recorded yet')}{x.last && `. ${tx('Last contact: {0}', day(x.last.at))}`}</p></div>
      {x.due ? <Badge kind="warn">{tx('Contact again: {0}', day(x.next_on))}</Badge> : x.in_a_row >= 2 ? <Badge kind="bad">{tx('Absent {0} times in a row', x.in_a_row)}</Badge> : x.attention && <Badge kind="warn">Often absent</Badge>}<button className={`${x.due || x.attention ? 'btn-gold' : 'btn-soft'} btn-sm`} onClick={() => setOpen(x.id)}>{tx('Open')}<span className="sr-only"> {x.name}</span></button></li>)}</ul> : <Empty>{q ? tx('No one matches.') : tx('Nobody needs a contact now.')}</Empty>}</>;
}
function Person({ id, onBack }: { id: string; onBack: () => void }) {
  const tx = useTx(); const tz = useSite().site.timezone; const { data: d, error, setData } = useData<any>(`/followup/${id}`); const [add, setAdd] = useState(false); const [err, setErr] = useState('');
  const back = <button className="link mb-4 inline-flex items-center gap-2 py-2" onClick={onBack}><ArrowLeft size={17} aria-hidden />{tx('Follow-up of members')}</button>; if (!d) return <>{back}<Wait error={error} /></>;
  const soon = toLocalInput(new Date(Date.now() + 86400000).toISOString(), tz).slice(0, 10);
  return <>{back}<Title action={<button className="btn-gold" onClick={() => setAdd(true)}>{tx('Note a contact')}</button>}>{d.name}</Title>{d.phone && <p className="-mt-3 mb-6"><Tel n={d.phone} /></p>}{err && <div className="mb-4"><Notice kind="bad">{err}</Notice></div>}
    <div className="grid items-start gap-6 lg:grid-cols-[1.5fr_1fr]"><section className="card p-5"><h2 className="text-xl">{tx('Contacts')}</h2>{d.contacts.length ? <ul className="mt-2 divide-y divide-line">{d.contacts.map((c: any) => <li key={c.id} className="py-3"><p className="font-semibold">{tx(KIND.find(([k]) => k === c.kind)![1])}<span className="font-normal text-muted">, {when(c.at, tz)}, {c.by}</span></p>{c.note && <p className="mt-1 whitespace-pre-wrap">{c.note}</p>}<div className="mt-1 flex flex-wrap items-center gap-4 text-sm">{c.next_on && <span className={c.is_done ? 'text-muted line-through' : 'font-semibold'}>{tx('Contact again: {0}', day(c.next_on))}</span>}<button className="link py-1" onClick={() => api(`/followup/${id}/${c.id}`, 'DELETE').then((r) => { setErr(''); setData(r); }).catch((e: ApiError) => setErr(e.message))}>{tx('Delete')}</button></div></li>)}</ul> : <p className="mt-2 text-muted">{tx('Nobody has contacted this member yet.')}</p>}</section>
      <section className="card p-5"><h2 className="text-xl">{tx('Last activities')}</h2>{d.activities.length ? <ul className="mt-2 divide-y divide-line">{d.activities.map((a: any, i: number) => <li key={i} className="flex flex-wrap items-center justify-between gap-2 py-2.5"><span>{a.title}<span className="block text-sm text-muted">{day(a.starts_at)}</span></span><Badge kind={MARK[a.status][1]}>{MARK[a.status][0]}</Badge></li>)}</ul> : <p className="mt-2 text-muted">{tx('No attendance recorded yet')}</p>}</section></div>
    {add && <FormModal title={tx('Note a contact')} fields={['next_on']} start={{ kind: 'call', note: '', next_on: null }} onClose={() => setAdd(false)} save={async (v) => { setData(await api(`/followup/${id}`, 'POST', v)); }}>{({ v, set, T }) => <><div className="grid gap-5 sm:grid-cols-2"><Select label={tx('How?')} value={v.kind} onChange={(k) => set({ kind: k })} options={KIND} />{T('next_on', tx('Contact again on (optional)'), { type: 'date', min: soon })}</div>{T('note', tx('Short note'), { rows: 3, maxLength: 1000 }, tx('Write only what is needed, with respect. The member can read it in the download of their own data. For health or family problems, use Feedback and care.'))}</>}</FormModal>}</>;
}
