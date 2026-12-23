import Link from 'next/link';
import { Badge, Empty } from '@/components/ui';
import { get, getTx } from '@/lib/server';
export const metadata = { title: 'Search', robots: { index: false } };
export default async function Search({ searchParams }: { searchParams: Promise<{ q?: string }> }) { const tx = await getTx();
  const q = ((await searchParams).q ?? '').slice(0, 80);
  const r = q.length > 1 ? (await get<{ type: string; title: string; text: string; url: string }[]>(`/site/search?q=${encodeURIComponent(q)}`))! : [];
  return <div className="wrap max-w-4xl py-12"><h1 className="text-4xl">{tx('Search')}</h1>
    <form className="my-6 flex gap-2"><input name="q" defaultValue={q} aria-label={tx('Search words')} className="input" /><button className="btn-gold">{tx('Search')}</button></form>
    {r.length ? <ul>{r.map((x, i) => <li key={i} className="border-b border-line py-4"><Badge>{x.type}</Badge><h2 className="mt-1.5 text-xl"><Link href={x.url} className="hover:underline">{x.title}</Link></h2><p className="line-clamp-2 text-muted">{x.text}</p></li>)}</ul> : <Empty>{q.length > 1 ? tx('Nothing was found for “{0}”.', q) : tx('Type at least two letters.')}</Empty>}</div>;
}
