import { notFound } from 'next/navigation';
import { Download } from 'lucide-react';
import { PaperText, type Part } from '@/components/paper-text';
import { day } from '@/lib/format';
import { get, getTx } from '@/lib/server';

type Paper = { code: string; title: string; about: string; number: number; approved_at: string; sections: Part[] };
type Props = { params: Promise<{ code: string }> };
const load = async (code: string) => (/^[a-z-]{2,30}$/.test(code) ? get<Paper>(`/site/papers/${code}`) : null);
export async function generateMetadata({ params }: Props) { const p = await load((await params).code); return p ? { title: p.title, description: p.about } : {}; }
export default async function Official({ params }: Props) {
  const tx = await getTx(); const p = await load((await params).code); if (!p) notFound();
  return <><header className="bg-navy text-white"><div className="wrap py-14"><h1 className="max-w-[22ch] text-[clamp(2.2rem,5vw,3.6rem)] leading-tight text-white">{p.title}</h1><p className="mt-3 max-w-[60ch] text-lg text-white/90">{p.about}</p><p className="mt-5 text-[.9375rem] text-gold">{tx('Edition {0}, approved on {1}', p.number, day(p.approved_at.slice(0, 10), tx.lang))}</p><a href={`/api/site/papers/${p.code}/pdf`} className="btn-gold mt-6"><Download size={17} aria-hidden />{tx('Save as PDF')}</a></div></header>
    <div className="wrap grid items-start gap-10 py-12 lg:grid-cols-[16rem_1fr]"><nav aria-label={tx('Contents')} className="card p-5 lg:sticky lg:top-28 lg:max-h-[75dvh] lg:overflow-y-auto"><h2 className="font-sans text-base font-bold">{tx('Contents')}</h2><ol className="mt-2 text-[.9375rem]">{p.sections.map((s, i) => <li key={i}><a href={`#part-${i + 1}`} className="block py-1.5 hover:text-link hover:underline">{i + 1}. {s.title}</a></li>)}</ol></nav><PaperText parts={p.sections} lang="en" /></div></>;
}
