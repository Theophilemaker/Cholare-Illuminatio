'use client';
import { useState } from 'react';
import { Title, useData, Wait } from '@/components/session';
import { Badge, Empty, useSite } from '@/components/ui';
import { when as fmt } from '@/lib/format';
export default function Events() {
  const [w, setW] = useState('upcoming'); const { data, error } = useData<any[]>(`/member/events?when=${w}`); const tz = useSite().site.timezone;
  return <><Title action={<select aria-label="Period" value={w} onChange={(e) => setW(e.target.value)} className="input w-auto"><option value="upcoming">Coming up</option><option value="past">Past</option></select>}>Events and rehearsals</Title>
    {!data ? <Wait error={error} /> : data.length ? <ul className="card divide-y divide-line">{data.map((e) => <li key={e.id} className="p-5"><div className="flex flex-wrap items-center gap-2"><h2 className="text-xl">{e.title}</h2>{e.status === 'cancelled' && <Badge kind="bad">Cancelled</Badge>}{e.my_attendance && <Badge kind={e.my_attendance === 'absent' ? 'bad' : 'good'}>{e.my_attendance}</Badge>}</div><p className="text-muted">{fmt(e.starts_at, tz)}{e.venue && `, ${e.venue}`}</p>{(e.description || e.summary) && <p className="mt-2 whitespace-pre-wrap">{e.description || e.summary}</p>}</li>)}</ul> : <Empty>{w === 'past' ? 'No past activities.' : 'No activities are planned yet.'}</Empty>}</>;
}
