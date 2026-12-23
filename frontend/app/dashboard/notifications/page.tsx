'use client';
import Link from 'next/link';
import { Title, useData, Wait } from '@/components/session';
import { Empty, useSite } from '@/components/ui';
import { api } from '@/lib/api';
import { when } from '@/lib/format';
export default function Notifications() {
  const { data: d, error, load } = useData<any>('/notifications'); const tz = useSite().site.timezone;
  if (!d) return <Wait error={error} />;
  return <><Title action={d.unread > 0 && <button className="btn-soft" onClick={() => api('/notifications/read', 'POST').then(load)}>Mark all as read</button>}>Notifications</Title>
    {d.items.length ? <ul className="card divide-y divide-line">{d.items.map((n: any) => <li key={n.id} className="flex gap-3 p-4"><span aria-hidden className={`mt-2 size-2.5 shrink-0 rounded-full ${n.read_at ? '' : 'bg-gold'}`} /><div><p className={n.read_at ? '' : 'font-semibold'}>{n.url ? <Link href={n.url} className="hover:underline">{n.title}</Link> : n.title}{!n.read_at && <span className="sr-only"> (new)</span>}</p>{n.body && <p className="text-[15px] text-muted">{n.body}</p>}<p className="mt-0.5 text-sm text-muted">{when(n.created_at, tz)}</p></div></li>)}</ul> : <Empty>You have no notifications.</Empty>}</>;
}
