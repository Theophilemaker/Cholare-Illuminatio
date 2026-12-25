import { notFound } from 'next/navigation';
import { Download } from 'lucide-react';
import { edition } from '@/components/journey';
import Markdown from 'react-markdown';
import { Pic } from '@/components/ui';
import { day } from '@/lib/format';
import { getTx } from '@/lib/server';

type Props = { params: Promise<{ id: string }> };
const load = async (id: string) => (/^[0-9a-f-]{36}$/.test(id) ? edition(id) : null);
export async function generateMetadata({ params }: Props) { const e = await load((await params).id); return e ? { title: e.title, description: e.theme || e.about.slice(0, 150) } : {}; }
export default async function Edition({ params }: Props) {
  const tx = await getTx(); const { id } = await params; const e = await load(id); if (!e) notFound();
  return <><header className="relative overflow-hidden bg-navy text-white">{e.image && <><Pic media={e.image} eager sizes="100vw" className="absolute inset-0 h-full w-full object-cover" /><span aria-hidden className="absolute inset-0 bg-gradient-to-r from-navy via-navy/90 to-navy/50" /></>}<div className="wrap relative py-20"><p className="text-lg text-gold">{tx(e.type)}, {e.year}</p><h1 className="mt-2 max-w-[18ch] text-[clamp(2.6rem,6vw,4.6rem)] leading-[1.05] text-white">{e.title}</h1>{e.theme && <p className="mt-4 max-w-[45ch] font-serif text-2xl text-white">{e.theme}</p>}<a href={`/api/site/publications/${id}/pdf?lang=${tx.lang}`} target="_blank" rel="noopener" className="btn-gold mt-8"><Download size={18} aria-hidden />{tx('Save as PDF')}</a></div></header>
    <div className="wrap grid items-start gap-12 py-14 lg:grid-cols-[16rem_1fr]"><nav aria-label={tx('In this edition')} className="lg:sticky lg:top-28 lg:max-h-[75dvh] lg:overflow-y-auto"><h2 className="font-sans text-base font-bold">{tx('In this edition')}</h2><ol className="mt-2 border-l-2 border-gold pl-4 text-[.9375rem]">{e.stories.map((s: any) => <li key={s.id}><a href={`#s-${s.id}`} className="block py-1.5 hover:text-link hover:underline">{s.title}</a></li>)}</ol></nav>
      <div className="min-w-0 max-w-[70ch] space-y-16"><section><h2 className="mb-4 text-3xl">{tx('Welcome')}</h2><div className="prose"><Markdown components={{ h1: 'h3', h2: 'h3' }}>{e.about}</Markdown></div></section>
        {e.stories.map((s: any) => <article key={s.id} id={`s-${s.id}`} className="scroll-mt-28"><h2 className="text-[clamp(1.8rem,3.4vw,2.6rem)] leading-tight">{s.title}</h2><p className="mt-2 text-muted">{[tx(s.type), s.writer].filter(Boolean).join(', ')}</p>{s.image && <figure className="my-6"><Pic media={s.image} sizes="(min-width:1024px) 60vw, 100vw" className="h-auto max-h-[34rem] w-full rounded-xl object-cover" />{s.image.caption && <figcaption className="mt-2 text-sm text-muted">{s.image.caption}</figcaption>}</figure>}<div className="mt-5"><div className="prose"><Markdown components={{ h1: 'h3', h2: 'h3' }}>{s.about}</Markdown></div></div>{s.source && <p className="mt-4 text-sm text-muted">{tx('Source')}: {s.source}</p>}</article>)}
        {e.timeline.length > 0 && <section><h2 className="text-3xl">{tx('Milestones of the year')}</h2><ol className="mt-5 space-y-5 border-l-2 border-gold pl-6">{e.timeline.map((h: any, i: number) => <li key={i}><p className="text-sm font-semibold text-link">{day(h.on, tx.lang)}</p><p className="font-serif text-xl">{h.title}</p></li>)}</ol></section>}
        {e.thanks && <section><h2 className="mb-3 text-3xl">{tx('Who did what')}</h2><div className="prose"><Markdown components={{ h1: 'h3', h2: 'h3' }}>{e.thanks}</Markdown></div></section>}</div></div></>;
}
