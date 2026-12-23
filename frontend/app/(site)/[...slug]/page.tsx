import type { Metadata } from 'next';
import Link from 'next/link';
import { notFound } from 'next/navigation';
import { cookies, headers } from 'next/headers';
import type { ReactNode } from 'react';
import { CalendarDays, MapPin } from 'lucide-react';
import Markdown from 'react-markdown';
import { AlumniForm, ContactForm, EventForm, Reveal } from '@/components/forms';
import { Ribbon } from '@/components/hero';
import { EventRow, Families, Gallery, Leaders, NewsRow, Videos } from '@/components/lists';
import { Badge, Empty, Pic } from '@/components/ui';
import { asLang, translate, type Word } from '@/lib/i18n';
import { day, when } from '@/lib/format';
import { NAV } from '@/lib/nav';
import { get, getSite } from '@/lib/server';
import type { EventItem, Family, LeaderItem, Media, NewsItem, VideoItem } from '@/lib/types';

type Page = { slug: string; title: string; subtitle: string; body: string; image: Media | null };
type Props = { params: Promise<{ slug: string[] }>; searchParams: Promise<Record<string, string | undefined>> };

async function load(slug: string[]): Promise<{ page?: Page; event?: EventItem; article?: NewsItem }> {
  const path = slug.join('/');
  if (!/^[a-z0-9/-]+$/.test(path)) return {};
  if (slug[0] === 'activities' && slug[1] === 'events' && slug.length === 3) return { event: (await get<EventItem>(`/site/events/${slug[2]}`)) ?? undefined };
  const page = await get<Page>(`/site/pages/${path}`);
  if (page) return { page };
  if (slug[0] === 'news' && slug.length === 2) {
    const cookie = (await headers()).get('cookie') ?? ''; // members may open members-only articles
    const r = await fetch(`${process.env.BACKEND_URL || 'http://localhost:8000'}/api/site/news/${slug[1]}`, { cache: 'no-store', headers: { cookie } });
    return r.ok ? { article: await r.json() } : {};
  }
  return {};
}
export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const d = await load((await params).slug);
  const x = d.page ?? d.event ?? d.article;
  return x ? { title: x.title, description: ('subtitle' in x ? x.subtitle : x.summary) || undefined } : { title: 'Page not found' };
}

const Text = ({ children }: { children: string }) => <div className="prose"><Markdown components={{ h1: 'h2' }}>{children}</Markdown></div>;

async function Events({ kind, tz, empty }: { kind?: string; tz: string; empty: string }) {
  const q = kind ? `&kind=${kind}` : '';
  const [next, past] = await Promise.all([get<EventItem[]>(`/site/events?when=upcoming${q}`), get<EventItem[]>(`/site/events?when=past${q}`)]);
  return <>{next!.length ? next!.map((e) => <EventRow key={e.id} e={e} tz={tz} />) : <Empty>{empty}</Empty>}
    {past!.length > 0 && <><h2 className="mt-12 text-2xl">Past activities</h2>{past!.map((e) => <EventRow key={e.id} e={e} tz={tz} />)}</>}</>;
}

async function Calendar({ month, tz }: { month?: string; tz: string }) {
  const today = when(new Date().toISOString(), tz, { year: 'numeric', month: '2-digit', day: '2-digit' }).split('/').reverse().join('-');
  const m = month && /^20\d\d-(0[1-9]|1[0-2])$/.test(month) ? month : today.slice(0, 7);
  const [y, mo] = m.split('-').map(Number);
  const all = [...(await get<EventItem[]>('/site/events?when=upcoming'))!, ...(await get<EventItem[]>('/site/events?when=past'))!];
  const by: Record<string, EventItem[]> = {};
  for (const e of all) (by[when(e.starts_at, tz, { year: 'numeric', month: '2-digit', day: '2-digit' }).split('/').reverse().join('-')] ??= []).push(e);
  const lead = (new Date(Date.UTC(y, mo - 1, 1)).getUTCDay() + 6) % 7, days = new Date(Date.UTC(y, mo, 0)).getUTCDate();
  const shift = (d: number) => new Date(Date.UTC(y, mo - 1 + d, 1)).toISOString().slice(0, 7);
  const list = all.filter((e) => when(e.starts_at, tz, { year: 'numeric', month: '2-digit' }).split('/').reverse().join('-') === m).sort((a, b) => a.starts_at.localeCompare(b.starts_at));
  return <>
    <div className="mb-4 flex items-center justify-between"><Link href={`?month=${shift(-1)}`} className="btn-soft btn-sm">Previous</Link><h2 className="text-2xl">{new Intl.DateTimeFormat('en-GB', { month: 'long', year: 'numeric', timeZone: 'UTC' }).format(new Date(Date.UTC(y, mo - 1, 1)))}</h2><Link href={`?month=${shift(1)}`} className="btn-soft btn-sm">Next</Link></div>
    <table className="hidden w-full table-fixed border-collapse bg-card md:table"><thead><tr>{['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].map((d) => <th key={d} className="border border-line py-2 text-sm">{d}</th>)}</tr></thead>
      <tbody>{Array.from({ length: Math.ceil((lead + days) / 7) }, (_, w) => <tr key={w}>{Array.from({ length: 7 }, (_, i) => { const n = w * 7 + i - lead + 1; const key = `${m}-${String(n).padStart(2, '0')}`;
        return <td key={i} className="h-24 border border-line p-1.5 align-top">{n > 0 && n <= days && <><span className={`text-sm ${key === today ? 'rounded-full bg-gold px-2 py-0.5 font-bold text-navy' : 'text-muted'}`}>{n}</span>{by[key]?.map((e) => <Link key={e.id} href={`/activities/events/${e.id}`} className="mt-1 block truncate rounded bg-navy px-1.5 py-1 text-xs text-white">{e.title}</Link>)}</>}</td>; })}</tr>)}</tbody></table>
    <div className="mt-6">{list.length ? list.map((e) => <EventRow key={e.id} e={e} tz={tz} />) : <Empty>No public activities in this month.</Empty>}</div></>;
}

type Song = { id: string; title: string; composer: string; arranger: string; language: string; category: string; difficulty: string; voice_parts: string };
type Alum = { full_name: string; years_active: string; voice_family: string; occupation: string; location: string; story: string; offers_mentorship: boolean };

async function extra(slug: string, q: Record<string, string | undefined>): Promise<ReactNode> {
  const site = await getSite(), tz = site.timezone;
  switch (slug) {
    case 'about/mission-and-vision': return <div className="grid max-w-4xl gap-10 md:grid-cols-2"><div className="border-t-4 border-gold pt-5"><h2 className="text-2xl">Our Mission</h2><p className="mt-2 text-lg leading-relaxed">{site.home.mission}</p></div><div className="border-t-4 border-gold pt-5"><h2 className="text-2xl">Our Vision</h2><p className="mt-2 text-lg leading-relaxed">{site.home.vision}</p></div></div>;
    case 'about/motto-and-values': return <><h2 className="mb-3 text-2xl">Our values</h2><ul className="font-serif text-xl leading-loose">{site.home.values.map((v) => <li key={v}>{v}</li>)}</ul></>;
    case 'our-choir/leadership': { const l = (await get<LeaderItem[]>('/site/leaders'))!; return l.length ? <Leaders items={l} /> : <Empty>The leadership team will be presented here soon.</Empty>; }
    case 'our-choir/families': return <Families items={(await get<Family[]>('/site/families'))!} />;
    case 'our-choir/membership': return <Link href="/register" className="btn-gold">Join Our Choir</Link>;
    case 'activities/rehearsals': return <Events kind="rehearsal" tz={tz} empty="No open rehearsals are planned. Members see all rehearsals in their dashboard." />;
    case 'activities/events': return <Events tz={tz} empty="New dates will appear here as soon as they are confirmed." />;
    case 'activities/performances': return <Events kind="concert,mass" tz={tz} empty="The next concert will be announced here." />;
    case 'alumni/events': return <Events kind="reunion" tz={tz} empty="The next reunion will be announced here." />;
    case 'activities/calendar': return <Calendar month={q.month} tz={tz} />;
    case 'music/repertoire': { const s = (await get<Song[]>('/site/songs'))!; return s.length ? <div className="overflow-x-auto rounded-xl border border-line bg-card"><table className="w-full min-w-[640px] text-left"><thead className="bg-navy text-white"><tr>{['Song', 'Composer', 'Language', 'Category', 'Voices'].map((x) => <th key={x} className="px-4 py-3 text-sm">{x}</th>)}</tr></thead><tbody>{s.map((x) => <tr key={x.id} className="border-t border-line"><td className="px-4 py-3 font-semibold">{x.title}</td><td className="px-4 py-3">{x.composer}{x.arranger && ` (arr. ${x.arranger})`}</td><td className="px-4 py-3">{x.language}</td><td className="px-4 py-3">{x.category}</td><td className="px-4 py-3">{x.voice_parts}</td></tr>)}</tbody></table></div> : <Empty>The song list is being prepared by the Maestro.</Empty>; }
    case 'media/gallery': { const g = (await get<Media[]>('/site/gallery'))!; return g.length ? <Gallery items={g} /> : <Empty>Photos will appear here soon.</Empty>; }
    case 'media/videos': { const v = (await get<VideoItem[]>('/site/videos'))!; return v.length ? <Videos items={v} /> : <Empty>Videos will appear here soon.</Empty>; }
    case 'news': case 'news/announcements': case 'news/achievements': case 'alumni/stories': {
      const kind = { news: '', 'news/announcements': 'announcement', 'news/achievements': 'achievement', 'alumni/stories': 'story' }[slug];
      const n = (await get<NewsItem[]>(`/site/news?kind=${kind}`))!; return n.length ? n.map((x) => <NewsRow key={x.id} n={x} />) : <Empty>Nothing has been published here yet.</Empty>; }
    case 'alumni': return <div className="grid gap-px overflow-hidden rounded-xl border border-line bg-line sm:grid-cols-2 lg:grid-cols-3">{NAV.find((n) => n.key === 'alumni')!.children!.slice(1).map((c) => <Link key={c.href} href={c.href} className="bg-card p-5 font-serif text-lg font-semibold text-heading hover:bg-tint">{translate('en')(c.key)}</Link>)}</div>;
    case 'alumni/directory': { const a = (await get<Alum[]>(`/site/alumni?q=${encodeURIComponent(q.q ?? '')}`))!; return <><form className="mb-6 flex max-w-md gap-2"><input name="q" defaultValue={q.q} aria-label="Search the directory" placeholder="Name, work or city" className="input" /><button className="btn-gold">Search</button></form>
      {a.length ? <ul className="grid gap-px overflow-hidden rounded-xl border border-line bg-line md:grid-cols-2">{a.map((x, i) => <li key={i} className="bg-card p-5"><h3 className="font-serif text-xl font-semibold">{x.full_name}</h3><p className="text-muted">{[x.voice_family, x.years_active, x.occupation, x.location].filter(Boolean).join(', ')}</p>{x.offers_mentorship && <p className="mt-2"><Badge kind="good">Offers mentorship</Badge></p>}</li>)}</ul> : <Empty>{q.q ? 'No one matches this search.' : 'No one is listed yet. Be the first to register.'}</Empty>}</>; }
    case 'alumni/register': case 'alumni/mentorship': return <Reveal label="Open the alumni form" title="Alumni registration"><AlumniForm /></Reveal>;
    case 'alumni/give-back': case 'alumni/contact': return <Reveal label="Write to the alumni coordinator" title="Message to the alumni coordinator"><ContactForm kind="alumni" /></Reveal>;
    case 'contact': { const c = site.contact; return <div className="grid gap-10 lg:grid-cols-[1fr_1.6fr]"><dl className="space-y-4 text-lg">{([['Email', c.email && <a className="link break-all" href={`mailto:${c.email}`}>{c.email}</a>], ['Phone', c.phone && <a className="link" href={`tel:${c.phone.replace(/[^+\d]/g, '')}`}>{c.phone}</a>], ['Location', c.map_url ? <a className="link" href={c.map_url} target="_blank" rel="noopener noreferrer">{c.location}</a> : c.location]] as [string, ReactNode][]).filter(([, v]) => v).map(([k, v]) => <div key={k}><dt className="text-sm font-semibold text-muted">{k}</dt><dd>{v}</dd></div>)}</dl><div className="card p-6"><ContactForm /></div></div>; }
    case 'faq': return <div className="max-w-3xl divide-y divide-line border-y border-line">{(await get<{ question: string; answer: string }[]>('/site/faqs'))!.map((f) => <details key={f.question} className="group py-1"><summary className="min-h-11 py-3 font-semibold">{f.question}</summary><p className="pb-4 leading-relaxed">{f.answer}</p></details>)}</div>;
    case 'help': return <Reveal label="Send us a message" title="Message us"><ContactForm /></Reveal>;
  }
  return null;
}

function Banner({ title, subtitle, image, children }: { title: string; subtitle?: string; image?: Media | null; children?: ReactNode }) {
  return <div className="relative isolate overflow-hidden bg-navy text-white">{image && <><Pic media={image} alt="" eager className="absolute inset-0 -z-20 size-full object-cover" /><div className="absolute inset-0 -z-10 bg-navy/75" /></>}
    <div className="wrap pb-20 pt-12"><h1 className="max-w-4xl text-[clamp(2.1rem,4vw,3.4rem)] leading-tight text-white">{title}</h1>{subtitle && <p className="mt-2 font-serif text-xl italic text-gold">{subtitle}</p>}{children}</div><Ribbon /></div>;
}

export default async function CmsPage({ params, searchParams }: Props) {
  const { slug } = await params;
  const { page, event: e, article: n } = await load(slug);
  const { timezone: tz } = await getSite();
  if (e) return <><Banner title={e.title} subtitle={e.summary} image={e.image} /><div className="wrap grid gap-10 py-12 lg:grid-cols-[1.6fr_1fr]"><div>
    {e.status === 'cancelled' && <p className="mb-5"><Badge kind="bad">This event is cancelled</Badge></p>}
    <p className="flex items-center gap-2.5 text-lg font-semibold"><CalendarDays className="text-warn" aria-hidden />{when(e.starts_at, tz, { dateStyle: 'full', timeStyle: 'short' })}{e.ends_at && ` to ${when(e.ends_at, tz, { hour: '2-digit', minute: '2-digit' })}`}</p>
    {e.venue && <p className="mt-2 flex items-center gap-2.5 text-lg"><MapPin className="text-warn" aria-hidden />{e.venue}</p>}{e.description && <div className="mt-6"><Text>{e.description}</Text></div>}</div>
    {e.registration_open && e.status === 'published' && new Date(e.starts_at) > new Date() && <div className="card p-6"><h2 className="mb-4 text-2xl">Reserve your place</h2><EventForm id={e.id} /></div>}</div></>;
  if (n) return <><Banner title={n.title} subtitle={day(n.published_on ?? n.created_at)} /><article className="wrap py-12">{n.image && <Pic media={n.image} className="mb-8 max-h-[520px] w-full max-w-4xl rounded-xl object-cover" />}<Text>{n.body || n.summary}</Text></article></>;
  if (!page) notFound();
  const t = translate(asLang((await cookies()).get('cims_lang')?.value));
  const section = NAV.find((x) => x.children?.some((c) => c.href === '/' + page.slug));
  const more = await extra(page.slug, await searchParams);
  return <><Banner title={page.title} subtitle={page.subtitle} image={page.image}>
    {section && <nav aria-label={t(section.key)} className="mt-6 flex flex-wrap gap-x-6 gap-y-1">{section.children!.filter((c) => c.href !== '/join').map((c) => <Link key={c.href} href={c.href} aria-current={c.href === '/' + page.slug ? 'page' : undefined} className="border-b-2 border-transparent py-2 text-[15px] font-semibold text-white/90 hover:text-gold aria-[current]:border-gold aria-[current]:text-gold">{t(c.key as Word)}</Link>)}</nav>}</Banner>
    <div className="wrap space-y-10 py-12">{page.body && <Text>{page.body}</Text>}{more && <div>{more}</div>}</div></>;
}
