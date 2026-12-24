import { Empty, Pic } from '@/components/ui';
import { KIND } from '@/lib/outreach';
import { day } from '@/lib/format';
import { get, getTx } from '@/lib/server';
import type { Media } from '@/lib/types';
export async function generateMetadata() { return { title: (await getTx())('Service to others') }; }
type P = { id: string; title: string; kind: string; place: string; ends_on: string | null; helped: number; outcome: string; image: Media | null };
export default async function ServicePage() { const tx = await getTx(); const list = (await get<P[]>('/site/outreach')) ?? [];
  return <div className="wrap py-12"><h1 className="text-4xl">{tx('Service to others')}</h1><p className="mb-9 mt-2 text-lg text-muted">{tx('We sing with our voice, and we serve with our hands.')}</p>{list.length ? <ul className="space-y-12">{list.map((p) => <li key={p.id} className="grid items-start gap-6 md:grid-cols-[1fr_1.3fr]">{p.image ? <Pic media={p.image} sizes="(min-width:768px) 42vw, 100vw" className="aspect-[4/3] w-full rounded-xl object-cover" /> : <div aria-hidden className="hidden aspect-[4/3] rounded-xl bg-tint md:block" />}<article><h2 className="text-2xl">{p.title}</h2><p className="mt-1 text-muted">{[tx(KIND.find(([k]) => k === p.kind)?.[1] ?? 'Other'), p.place, p.ends_on && day(p.ends_on, tx.lang)].filter(Boolean).join(', ')}</p>{p.helped > 0 && <p className="mt-4 text-lg font-semibold">{tx('{0} people helped', p.helped)}</p>}<p className="mt-3 max-w-[65ch] whitespace-pre-wrap leading-relaxed">{p.outcome}</p></article></li>)}</ul> : <Empty>{tx('The first project will appear here soon.')}</Empty>}</div>;
}
