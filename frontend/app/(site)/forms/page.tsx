import Link from 'next/link';
import { Empty } from '@/components/ui';
import { get, getTx } from '@/lib/server';
export const metadata = { title: 'Forms' };
export default async function Forms() { const tx = await getTx();
  const f = (await get<{ id: string; title: string; summary: string }[]>('/site/forms'))!;
  return <div className="wrap py-12"><h1 className="mb-3 text-4xl">{tx('Forms')}</h1><p className="mb-8 max-w-[65ch] text-lg text-muted">{tx('Send a request to the choir. You get a number for your request.')}</p>{f.length ? <ul className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">{f.map((x) => <li key={x.id} className="card p-6"><h2 className="text-xl"><Link href={`/forms/${x.id}`} className="link">{x.title}</Link></h2>{x.summary && <p className="mt-2 text-muted">{x.summary}</p>}</li>)}</ul> : <Empty>{tx('No form is open now. Please write to us on the Contact page.')}</Empty>}</div>;
}
