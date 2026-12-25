import Link from 'next/link';
import { BookText } from 'lucide-react';
import { day } from '@/lib/format';
import { get, getTx } from '@/lib/server';

type Paper = { code: string; title: string; about: string; approved_at: string };
/** The official documents that the leaders show to visitors. */
export async function OfficialList() {
  const tx = await getTx(); const list = (await get<Paper[]>('/site/papers')) ?? []; if (!list.length) return null;
  return <section><h2 className="mb-4 text-2xl">{tx('Official documents')}</h2><ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{list.map((x) => <li key={x.code}><Link href={`/official/${x.code}`} className="card lift flex h-full gap-4 p-5"><BookText size={26} aria-hidden className="mt-0.5 shrink-0 text-warn" /><span><strong className="block font-serif text-lg leading-snug text-heading">{x.title}</strong><span className="mt-1 block text-[.9375rem]">{x.about}</span><span className="mt-2 block text-sm text-muted">{day(x.approved_at.slice(0, 10), tx.lang)}</span></span></Link></li>)}</ul></section>;
}
