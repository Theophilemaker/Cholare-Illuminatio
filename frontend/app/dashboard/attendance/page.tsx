'use client';
import { useState } from 'react';
import { Title, useData, Wait } from '@/components/session';
import { Empty, Notice, useSite, useTx } from '@/components/ui';
import { api, ApiError } from '@/lib/api';
import { when } from '@/lib/format';
const ST = [['present', 'Present'], ['late', 'Late'], ['excused', 'Excused'], ['absent', 'Absent']] as const;
export default function Attendance() { const tx = useTx();
  const { data, error, load } = useData<any[]>('/attendance/events'); const [id, setId] = useState<string | null>(null); const tz = useSite().site.timezone;
  if (id) return <Sheet id={id} back={() => { setId(null); load(); }} />;
  return <><Title sub={tx('Choose an activity from the last weeks or for today.')}>{tx('Attendance')}</Title>{!data ? <Wait error={error} /> : data.length ? <ul className="card divide-y divide-line">{data.map((e) => <li key={e.id} className="flex flex-wrap items-center gap-3 p-4"><div className="min-w-[min(13rem,100%)] flex-1"><p className="font-semibold">{e.title}</p><p className="text-sm text-muted">{when(e.starts_at, tz)}. {e.recorded ? tx('{0} recorded', e.recorded) : tx('Not recorded yet')}</p></div><button className="btn-soft btn-sm" onClick={() => setId(e.id)}>{tx('Open sheet')}</button></li>)}</ul> : <Empty>{tx('There is no published activity to record yet.')}</Empty>}</>;
}
function Sheet({ id, back }: { id: string; back: () => void }) { const tx = useTx();
  const { data: d, error, setData } = useData<any>(`/attendance/events/${id}`); const [msg, setMsg] = useState<{ ok: boolean; t: string } | null>(null); const [busy, setBusy] = useState(false); const tz = useSite().site.timezone;
  if (!d) return <Wait error={error} />;
  const set = (uid: string, p: object) => { setData({ ...d, people: d.people.map((x: any) => x.id === uid ? { ...x, ...p } : x) }); setMsg(null); };
  const save = async () => { setBusy(true); try { const r = await api(`/attendance/events/${id}`, 'PUT', { marks: d.people.filter((x: any) => x.status).map((x: any) => ({ user_id: x.id, status: x.status, note: x.note })) }); setMsg({ ok: true, t: r.saved ? tx('Saved {0} marks.', r.saved) : tx('Everything was already saved.') }); } catch (e) { setMsg({ ok: false, t: (e as ApiError).message }); } setBusy(false); };
  return <><button className="link mb-4 py-2" onClick={back}>{tx('Back to activities')}</button><Title sub={when(d.event.starts_at, tz)} action={<button className="btn-soft" onClick={() => setData({ ...d, people: d.people.map((x: any) => ({ ...x, status: x.status ?? 'present' })) })}>{tx('Mark the rest present')}</button>}>{d.event.title}</Title>
    {d.people.length ? <ul className="card divide-y divide-line">{d.people.map((p: any) => <li key={p.id} className="flex flex-wrap items-center gap-x-4 gap-y-2 p-3.5"><div className="min-w-[min(11rem,100%)] flex-1"><p className="font-semibold">{p.full_name}</p><p className="text-sm text-muted">{p.family}</p></div><div role="radiogroup" aria-label={p.full_name} className="flex overflow-hidden rounded-lg border border-line">{ST.map(([k, l]) => <label key={k} className={`cursor-pointer px-3 py-2.5 text-sm font-semibold focus-within:outline-3 focus-within:outline-gold ${p.status === k ? 'bg-navy text-white' : 'hover:bg-tint'}`}><input type="radio" name={p.id} className="sr-only" checked={p.status === k} onChange={() => set(p.id, { status: k })} />{l}</label>)}</div><input aria-label={tx('Note for {0}', p.full_name)} placeholder={tx('Note')} value={p.note} maxLength={200} onChange={(e) => set(p.id, { note: e.target.value })} className="input w-40" /></li>)}</ul> : <Empty>{tx('There are no approved members to list yet.')}</Empty>}
    <div className="sticky bottom-0 mt-4 flex flex-wrap items-center gap-4 border-t border-line bg-page py-4"><button disabled={busy} className="btn-gold" onClick={save}>{busy ? tx('Saving…') : tx('Save attendance')}</button>{msg && <Notice kind={msg.ok ? 'good' : 'bad'}>{msg.t}</Notice>}</div></>;
}
