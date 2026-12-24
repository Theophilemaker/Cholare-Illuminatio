import type { Metadata } from 'next';
import { CircleCheck, CircleX } from 'lucide-react';
import { day } from '@/lib/format';
import { get, getTx } from '@/lib/server';
export async function generateMetadata(): Promise<Metadata> { return { title: (await getTx())('Check a member card'), robots: { index: false, follow: false } }; }
export default async function CardPage({ params }: { params: Promise<{ number: string; seal: string }> }) { const { number, seal } = await params; const tx = await getTx();
  const d = await get<{ valid: boolean; name?: string; number?: string; since?: string | null; voice?: string; choir?: string }>(`/site/card/${encodeURIComponent(number)}/${encodeURIComponent(seal)}`);
  return <div className="wrap max-w-xl py-14 text-center"><h1 className="mb-8 text-3xl">{tx('Check a member card')}</h1>{d?.valid ? <div className="card p-8"><CircleCheck size={64} className="mx-auto text-good" aria-hidden /><p className="mt-3 text-xl font-semibold text-good">{tx('This card is real.')}</p><p className="mt-5 font-serif text-3xl font-semibold text-heading">{d.name}</p><p className="mt-1">{tx('Active member of {0}', d.choir ?? '')}</p><p className="mt-3 text-muted">{[d.number, d.voice && tx(d.voice), d.since && tx('Since {0}', day(d.since, tx.lang))].filter(Boolean).join(', ')}</p></div> : <div className="card p-8"><CircleX size={64} className="mx-auto text-bad" aria-hidden /><p className="mt-3 text-xl font-semibold text-bad">{tx('This card is not valid.')}</p><p className="mt-3">{tx('The person is not an active member now, or the code is wrong.')}</p></div>}</div>;
}
