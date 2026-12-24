'use client';
import { useState } from 'react';
import Link from 'next/link';
import { Title, useData, Wait } from '@/components/session';
import { Check, Empty, Notice, useSite, useTx } from '@/components/ui';
import { PhoneSwitch } from '@/components/push';
import { api, ApiError } from '@/lib/api';
import { dates, when } from '@/lib/format';
export default function Notifications() { const tx = useTx();
  const { data: d, error, load } = useData<any>('/notifications'); const tz = useSite().site.timezone;
  const say = (t: string) => { const i = t.indexOf(': '); return i < 0 ? tx(t) : `${tx(t.slice(0, i))}: ${t.slice(i + 2)}`; };
  if (!d) return <Wait error={error} />;
  return <><Title action={d.unread > 0 && <button className="btn-soft" onClick={() => api('/notifications/read', 'POST').then(load)}>{tx('Mark all as read')}</button>}>{tx('Notifications')}</Title>
    {d.items.length ? <ul className="card divide-y divide-line">{d.items.map((n: any) => <li key={n.id} className="flex gap-3 p-4"><span aria-hidden className={`mt-2 size-2.5 shrink-0 rounded-full ${n.read_at ? '' : 'bg-gold'}`} /><div><p className={n.read_at ? '' : 'font-semibold'}>{n.url ? <Link href={n.url} className="hover:underline">{say(n.title)}</Link> : say(n.title)}{!n.read_at && <span className="sr-only"> ({tx('new)')}</span>}</p>{n.body && <p className="whitespace-pre-line text-[.9375rem] text-muted">{dates(tx(n.body))}</p>}<p className="mt-0.5 text-sm text-muted">{when(n.created_at, tz)}</p></div></li>)}</ul> : <Empty>{tx('You have no notifications.')}</Empty>}<Topics d={d} onSaved={load} /><div className="mt-6"><PhoneSwitch /></div></>;
}
const TOPIC: Record<string, string> = { birthdays: 'Birthdays', practice: 'Music and practice', polls: 'Polls and surveys', news: 'News and announcements', recognition: 'Recognition' };
function Topics({ d, onSaved }: { d: any; onSaved: () => void }) { const tx = useTx();
  const [err, setErr] = useState(''); const [muted, setMuted] = useState<string[]>(d.muted); const flip = async (t: string, on: boolean) => { const next = on ? muted.filter((x) => x !== t) : [...muted, t]; setMuted(next); try { await api('/notifications/settings', 'PUT', { muted: next }); setErr(''); onSaved(); } catch (e) { setMuted(muted); setErr((e as ApiError).message); } };
  return <section className="card mt-8 max-w-xl p-5"><h2 className="text-xl">{tx('What I want to hear about')}</h2><p className="mb-2 text-[.9375rem] text-muted">{tx('Tasks, activities, decisions and answers always arrive.')}</p>{d.topics.map((t: string) => <Check key={t} label={tx(TOPIC[t])} checked={!muted.includes(t)} onChange={(v) => flip(t, v)} />)}{err && <Notice kind="bad">{err}</Notice>}</section>;
}
