'use client';
import { useState } from 'react';
import { Title, useData, Wait } from '@/components/session';
import { Badge, Empty, useSite, useTx } from '@/components/ui';
import { when as fmt } from '@/lib/format';
import { MyPoints } from '@/components/checklist';
import { api, ApiError } from '@/lib/api';
export default function Events() { const tx = useTx();
  const [w, setW] = useState('upcoming'); const { data, error, load } = useData<any[]>(`/member/events?when=${w}`); const tz = useSite().site.timezone;
  return <><Title action={<select aria-label={tx('Period')} value={w} onChange={(e) => setW(e.target.value)} className="input w-auto"><option value="upcoming">{tx('Coming up')}</option><option value="past">{tx('Past')}</option></select>}>{tx('Events and rehearsals')}</Title>
    {!data ? <Wait error={error} /> : data.length ? <ul className="card divide-y divide-line">{data.map((e) => <li key={e.id} className="p-5"><div className="flex flex-wrap items-center gap-2"><h2 className="text-xl">{e.title}</h2>{e.status === 'cancelled' && <Badge kind="bad">{tx('Cancelled')}</Badge>}{e.my_attendance && <Badge kind={e.my_attendance === 'absent' ? 'bad' : 'good'}>{e.my_attendance}</Badge>}</div><p className="text-muted">{fmt(e.starts_at, tz)}{e.venue && `, ${e.venue}`}</p>{(e.description || e.summary) && <p className="mt-2 whitespace-pre-wrap">{e.description || e.summary}</p>}{e.checklist?.length > 0 && <MyPoints id={e.id} rows={e.checklist} onDone={load} />}{w === 'upcoming' && e.status === 'published' && <Reply e={e} onDone={load} />}</li>)}</ul> : <Empty>{w === 'past' ? tx('No past activities.') : tx('No activities are planned yet.')}</Empty>}</>;
}

function Reply({ e, onDone }: { e: any; onDone: () => void }) { const tx = useTx();
  const [err, setErr] = useState('');
  return <div className="mt-3"><div role="group" aria-label={tx('Can you come to {0}?', e.title)} className="flex flex-wrap items-center gap-2"><span className="mr-1 text-[.9375rem] font-semibold">{tx('Can you come?')}</span>{[['yes', 'Yes'], ['maybe', 'Not sure'], ['no', 'No']].map(([k, l]) => <button key={k} aria-pressed={e.my_reply === k} className={`btn btn-sm border ${e.my_reply === k ? 'border-navy bg-navy text-white dark:border-gold' : 'border-line bg-card hover:bg-tint'}`} onClick={() => api(`/member/events/${e.id}/reply`, 'PUT', { answer: k }).then(() => { setErr(''); onDone(); }).catch((x: ApiError) => setErr(x.message))}>{tx(l)}</button>)}</div>{err && <p role="alert" className="mt-1.5 text-sm font-medium text-bad">{err}</p>}</div>;
}
