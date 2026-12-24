import { GuestForm } from '@/components/guestbook';
import { Empty } from '@/components/ui';
import { day } from '@/lib/format';
import { get, getTx } from '@/lib/server';
export const metadata = { title: 'Guestbook' };
type G = { open: boolean; total: number; items: { id: string; name: string; place: string; event: string; note: string; created_at: string }[]; events: { id: string; title_of_event: string }[] };
export default async function Guestbook({ searchParams }: { searchParams: Promise<{ page?: string }> }) { const tx = await getTx();
  const page = Math.max(1, Number((await searchParams).page) || 1); const g = (await get<G>(`/site/guestbook?page=${page}`))!;
  return <div className="wrap py-12"><h1 className="text-4xl">{tx('Guestbook')}</h1><p className="mt-2 max-w-[70ch] text-lg text-muted">{tx('Were you at one of our concerts or Masses? Leave a few words for the choir.')}</p>
    <div className={`mt-8 grid items-start gap-10 ${g.open ? 'lg:grid-cols-[1.5fr_1fr]' : ''}`}><section className="max-lg:order-2"><h2 className="sr-only">{tx('Messages')}</h2>{g.items.length ? <ul className="divide-y divide-line border-y border-line">{g.items.map((x) => <li key={x.id} className="py-6"><p className="whitespace-pre-wrap font-serif text-xl leading-relaxed">{x.note}</p><p className="mt-3 text-[.9375rem]"><strong>{x.name}</strong>{x.place && `, ${x.place}`}</p><p className="text-sm text-muted">{x.event && `${x.event}, `}{day(x.created_at, tx.lang)}</p></li>)}</ul> : <Empty>{tx('No messages yet. Be the first to write.')}</Empty>}
      {g.total > 30 && <nav aria-label={tx('More messages')} className="mt-6 flex gap-4">{page > 1 && <a className="btn-soft" href={`/guestbook?page=${page - 1}`}>{tx('Newer')}</a>}{page * 30 < g.total && <a className="btn-soft" href={`/guestbook?page=${page + 1}`}>{tx('Older')}</a>}</nav>}</section>
      {g.open && <section className="card p-6"><h2 className="mb-4 text-2xl">{tx('Write a message')}</h2><GuestForm events={g.events} /></section>}</div></div>;
}
