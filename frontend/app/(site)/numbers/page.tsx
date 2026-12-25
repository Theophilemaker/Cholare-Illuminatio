import Link from 'next/link';
import { Numbers, type Stat } from '@/components/journey';
import { Empty } from '@/components/ui';
import { day } from '@/lib/format';
import { get, getTx } from '@/lib/server';

type Page = { items: Stat[]; years: { year: number; count: number }[]; milestones: { on: string; precision: string; title: string }[]; achievements: { title: string; slug: string; on: string | null }[] };
export async function generateMetadata() { return { title: (await getTx())('Our Journey in Numbers') }; }
export default async function Journey() {
  const tx = await getTx(); const d = (await get<Page>('/site/numbers'))!; const top = Math.max(1, ...d.years.map((y) => y.count)); const on = (m: Page['milestones'][number]) => (m.precision === 'year' ? m.on.slice(0, 4) : day(m.on, tx.lang)); const last = d.items.map((x) => x.on).sort().at(-1);
  return <><header className="bg-navy text-white"><div className="wrap py-14"><h1 className="text-[clamp(2.3rem,5vw,3.8rem)] leading-tight text-white">{tx('Our Journey in Numbers')}</h1><p className="mt-3 max-w-[60ch] text-lg text-white/90">{tx('Every number has a source, and a leader checked it before it came here.')}</p></div></header>
    <div className="wrap space-y-16 py-14">{d.items.length ? <section aria-label={tx('Our Journey in Numbers')}><Numbers list={d.items} sources />{last && <p className="mt-8 text-sm text-muted">{tx('Last approved on {0}', day(last, tx.lang))}</p>}</section> : <Empty>{tx('The leaders have not approved numbers yet.')}</Empty>}
      {d.years.length > 1 && <section><h2 className="text-3xl">{tx('Masses and concerts in each year')}</h2><ol className="mt-6 space-y-3">{d.years.map((y) => <li key={y.year} className="grid grid-cols-[3.5rem_1fr_2.5rem] items-center gap-3"><span className="tabular-nums text-muted">{y.year}</span><span aria-hidden className="h-6 overflow-hidden rounded-r bg-tint"><span className="block h-full rounded-r bg-gold" style={{ width: `${(y.count / top) * 100}%` }} /></span><strong className="tabular-nums">{y.count}</strong></li>)}</ol></section>}
      <div className="grid items-start gap-14 lg:grid-cols-2">{d.milestones.length > 0 && <section><h2 className="text-3xl">{tx('Milestones')}</h2><ol className="mt-5 space-y-6 border-l-2 border-gold pl-6">{d.milestones.map((m, i) => <li key={i}><p className="text-sm font-semibold text-link">{on(m)}</p><p className="font-serif text-xl leading-snug">{m.title}</p></li>)}</ol><Link href="/about/history" className="link mt-5 inline-block py-1">{tx('The whole history')}</Link></section>}
        {d.achievements.length > 0 && <section><h2 className="text-3xl">{tx('Achievements')}</h2><ul className="mt-4 divide-y divide-line">{d.achievements.map((a) => <li key={a.slug} className="py-3"><Link href={`/news/${a.slug}`} className="font-serif text-xl hover:text-link hover:underline">{a.title}</Link>{a.on && <p className="text-sm text-muted">{day(a.on, tx.lang)}</p>}</li>)}</ul></section>}</div></div></>;
}
