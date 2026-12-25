import { HelpCentre } from '@/components/help';
import type { Metadata } from 'next';
import Link from 'next/link';
import { notFound } from 'next/navigation';
import { cookies, headers } from 'next/headers';
import type { ReactNode } from 'react';
import { CalendarDays, MapPin } from 'lucide-react';
import Markdown from 'react-markdown';
import { easyLinks } from '@/lib/links';
import { OfficialList } from '@/components/official';
import { Pillars } from '@/components/pillars';
import { AlumniForm, ContactForm, EventForm, Reveal } from '@/components/forms';
import { Ribbon } from '@/components/hero';
import { Gallery } from '@/components/gallery';
import { EventRow, Families, Leaders, NewsRow, Videos } from '@/components/lists';
import { VideoCard } from '@/components/video';
import { Badge, Empty, Pic } from '@/components/ui';
import { asLang, translate, type Word } from '@/lib/i18n';
import { day, month as month_, weekday, when } from '@/lib/format';
import { NAV } from '@/lib/nav';
import { limits, Members, More } from '@/components/members-only';
import { ContactPage } from '@/components/contact';
import { get, getLang, getMine, getSite, getTx } from '@/lib/server';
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
    const r = await fetch(`${process.env.BACKEND_URL || 'http://localhost:8000'}/api/site/news/${slug[1]}?lang=${await getLang()}`, { cache: 'no-store', headers: { cookie } });
    return r.ok ? { article: await r.json() } : {};
  }
  return {};
}
export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const d = await load((await params).slug);
  const x = d.page ?? d.event ?? d.article;
  return x ? { title: x.title, description: ('subtitle' in x ? x.subtitle : x.summary) || undefined } : { title: 'Page not found' };
}

const Text = async ({ children }: { children: string }) => { const tx = await getTx(); return <div className="prose"><Markdown components={{ h1: 'h2', a: ({ href, title, children: c }) => <a href={href} className={title === 'button' ? 'btn-gold !no-underline' : undefined} {...(href?.startsWith('/') ? {} : { target: '_blank', rel: 'noopener noreferrer' })}>{c}</a> }}>{easyLinks(children, tx)}</Markdown></div>; };

async function Events({ kind, tz, empty }: { kind?: string; tz: string; empty: string }) { const tx = await getTx();
  const q = kind ? `&kind=${kind}` : '';
  const [next, past] = await Promise.all([get<EventItem[]>(`/site/events?when=upcoming${q}`), get<EventItem[]>(`/site/events?when=past${q}`)]);
  return <>{next!.length ? next!.map((e) => <EventRow key={e.id} e={e} tz={tz} />) : <Empty>{empty}</Empty>}
    {past!.length > 0 && <><h2 className="mt-12 text-2xl">{tx('Past activities')}</h2>{past!.map((e) => <EventRow key={e.id} e={e} tz={tz} />)}</>}</>;
}

async function Calendar({ month, tz }: { month?: string; tz: string }) { const tx = await getTx();
  const today = when(new Date().toISOString(), tz, 'iso');
  const m = month && /^20\d\d-(0[1-9]|1[0-2])$/.test(month) ? month : today.slice(0, 7);
  const [y, mo] = m.split('-').map(Number);
  const all = [...(await get<EventItem[]>('/site/events?when=upcoming'))!, ...(await get<EventItem[]>('/site/events?when=past'))!];
  const by: Record<string, EventItem[]> = {};
  for (const e of all) (by[when(e.starts_at, tz, 'iso')] ??= []).push(e);
  const lead = (new Date(Date.UTC(y, mo - 1, 1)).getUTCDay() + 6) % 7, days = new Date(Date.UTC(y, mo, 0)).getUTCDate();
  const shift = (d: number) => new Date(Date.UTC(y, mo - 1 + d, 1)).toISOString().slice(0, 7);
  const list = all.filter((e) => when(e.starts_at, tz, 'iso').slice(0, 7) === m).sort((a, b) => a.starts_at.localeCompare(b.starts_at));
  return <>
    <div className="mb-4 flex flex-wrap items-center justify-between"><Link href={`?month=${shift(-1)}`} className="btn-soft btn-sm">{tx('Previous')}</Link><h2 className="text-2xl">{month_(mo - 1, tx.lang)} {y}</h2><Link href={`?month=${shift(1)}`} className="btn-soft btn-sm">{tx('Next')}</Link></div>
    <table className="hidden w-full table-fixed border-collapse bg-card md:table"><thead><tr>{[0, 1, 2, 3, 4, 5, 6].map((d) => <th key={d} className="border border-line py-2 text-sm">{weekday(d, tx.lang)}</th>)}</tr></thead>
      <tbody>{Array.from({ length: Math.ceil((lead + days) / 7) }, (_, w) => <tr key={w}>{Array.from({ length: 7 }, (_, i) => { const n = w * 7 + i - lead + 1; const key = `${m}-${String(n).padStart(2, '0')}`;
        return <td key={i} className="h-24 border border-line p-1.5 align-top">{n > 0 && n <= days && <><span className={`text-sm ${key === today ? 'rounded-full bg-gold px-2 py-0.5 font-bold text-navy' : 'text-muted'}`}>{n}</span>{by[key]?.map((e) => <Link key={e.id} href={`/activities/events/${e.id}`} className="mt-1 block truncate rounded bg-navy px-1.5 py-1 text-xs text-white">{e.title}</Link>)}</>}</td>; })}</tr>)}</tbody></table>
    <div className="mt-6">{list.length ? list.map((e) => <EventRow key={e.id} e={e} tz={tz} />) : <Empty>{tx('No public activities in this month.')}</Empty>}</div></>;
}

type Moment = { id: string; happened_on: string; precision: string; kind: string; title: string; body: string; source: string; image: Media | null; youtube_id: string; event: string; document: string };
async function Timeline({ kind }: { kind?: string }) { const tx = await getTx();
  const h = (await get<{ items: Moment[]; leaders: { name: string; role_title: string; start_date: string; end_date: string | null }[] }>('/site/history'))!; const KIND: Record<string, string> = { milestone: 'Milestone', performance: 'Performance', leadership: 'Leadership', achievement: 'Achievement' };
  const date = (x: Moment) => x.precision === 'day' ? day(x.happened_on, tx.lang) : x.precision === 'month' ? `${month_(+x.happened_on.slice(5, 7) - 1, tx.lang)} ${x.happened_on.slice(0, 4)}` : x.happened_on.slice(0, 4);
  const kinds = [...new Set(h.items.map((x) => x.kind))].filter((k) => KIND[k]); const items = kind ? h.items.filter((x) => x.kind === kind) : h.items;
  return <>{kinds.length > 1 && <nav aria-label={tx('Type')} className="mb-8 flex flex-wrap gap-2">{['', ...kinds].map((k) => <Link key={k} href={k ? `/about/history?kind=${k}` : '/about/history'} aria-current={(kind ?? '') === k ? 'page' : undefined} className={`btn btn-sm border ${(kind ?? '') === k ? 'border-link bg-navy text-white' : 'border-line bg-card hover:bg-tint'}`}>{k ? tx(KIND[k]) : tx('All')}</Link>)}</nav>}{items.length > 0 ? <ol className="max-w-4xl">{items.map((x, i) => <li key={x.id} className="grid gap-x-8 sm:grid-cols-[7rem_1fr]"><p className="font-serif text-3xl font-semibold text-heading sm:text-right">{items[i - 1]?.happened_on.slice(0, 4) !== x.happened_on.slice(0, 4) && x.happened_on.slice(0, 4)}</p>
    <article className="border-l-2 border-gold pb-10 pl-6"><p className="text-sm font-semibold text-muted">{date(x)}{KIND[x.kind] && `, ${tx(KIND[x.kind])}`}</p><h2 className="mt-1 text-2xl">{x.title}</h2>{x.body && <p className="mt-2 max-w-[65ch] whitespace-pre-wrap leading-relaxed">{x.body}</p>}{x.image && <Pic media={x.image} sizes="(min-width: 640px) 36rem, 90vw" className="mt-4 max-h-96 w-full max-w-xl rounded-lg object-cover" />}{x.youtube_id && <div className="mt-4 max-w-xl"><VideoCard v={{ id: x.id, title: x.title, description: '', category: 'other', youtube_id: x.youtube_id, recorded_on: null }} /></div>}{(x.event || x.document) && <p className="mt-3">{x.event}{x.event && x.document && '. '}{x.document && <Link className="link" href="/documents">{x.document}</Link>}</p>}<p className="mt-3 text-sm text-muted">{tx('Source: {0}', x.source)}</p></article></li>)}</ol> : null}
    {h.leaders.length > 0 && <section className="mt-10 max-w-3xl"><h2 className="mb-3 text-2xl">{tx('Leaders through the years')}</h2><ul className="divide-y divide-line border-y border-line">{h.leaders.map((l, i) => <li key={i} className="flex flex-wrap justify-between gap-x-6 py-3"><span><strong>{l.name}</strong>, {l.role_title}</span><span className="text-muted">{l.start_date.slice(0, 4)}–{l.end_date ? l.end_date.slice(0, 4) : tx('today')}</span></li>)}</ul></section>}</>;
}

type Song = { id: string; title: string; composer: string; arranger: string; language: string; category: string; difficulty: string; voice_parts: string };
type Alum = { full_name: string; years_active: string; voice_family: string; occupation: string; location: string; story: string; offers_mentorship: boolean };

const GROUP: Record<string, string> = { performance: 'Concerts and performances', worship: 'Worship and praise', rehearsal: 'Choir rehearsals', family_practice: 'Choir family practices', tutorial: 'Tutorials and vocal training', special_event: 'Special events', other: 'Other recordings' };
async function extra(slug: string, q: Record<string, string | undefined>): Promise<ReactNode> { const tx = await getTx();
  const site = await getSite(), tz = site.timezone;
  switch (slug) {
    case 'about/mission-and-vision': return <div className="grid max-w-4xl gap-10 md:grid-cols-2"><div className="border-t-4 border-gold pt-5"><h2 className="text-2xl">{tx('Our Mission')}</h2><p className="mt-2 text-lg leading-relaxed">{site.home.mission}</p></div><div className="border-t-4 border-gold pt-5"><h2 className="text-2xl">{tx('Our Vision')}</h2><p className="mt-2 text-lg leading-relaxed">{site.home.vision}</p></div></div>;
    case 'about/history': return <Timeline kind={q.kind} />;
    case 'about/motto-and-values': return <><h2 className="mb-3 text-2xl">{tx('Our values')}</h2><ul className="font-serif text-xl leading-loose">{site.home.values.map((v) => <li key={v}>{v}</li>)}</ul>{site.home.pillars.length > 0 && <section className="mt-12"><h2 className="mb-5 text-2xl">{site.home.pillars_title}</h2><Pillars items={site.home.pillars} /></section>}</>;
    case 'our-choir/leadership': { const l = (await get<LeaderItem[]>('/site/leaders'))!; return l.length ? <Leaders items={l} /> : <Empty>{tx('The leadership team will be presented here soon.')}</Empty>; }
    case 'our-choir/voices': return <><Families items={(await get<Family[]>('/site/sections'))!} /><p className="mt-8"><Link href="/our-choir/families" className="link">{tx('Meet our mixed families')}</Link></p></>;
    case 'our-choir/families': { const f = (await get<Family[]>('/site/families'))!; return <>{f.length ? <Families items={f} /> : <Empty>{tx('Our families will be presented here soon.')}</Empty>}<p className="mt-8">{tx('A family has members of every voice.')} <Link href="/our-choir/voices" className="link">{tx('Meet the four voices')}</Link></p></>; }
    case 'our-choir/membership': return <Link href="/register" className="btn-gold">{tx('Join Our Choir')}</Link>;
    case 'activities/rehearsals': return <Events kind="rehearsal" tz={tz} empty="No open rehearsals are planned. Members see all rehearsals in their dashboard." />;
    case 'activities/events': return <Events tz={tz} empty="New dates will appear here as soon as they are confirmed." />;
    case 'activities/performances': return <Events kind="concert,mass" tz={tz} empty="The next concert will be announced here." />;
    case 'alumni/events': return <Events kind="reunion" tz={tz} empty="The next reunion will be announced here." />;
    case 'activities/calendar': return <Calendar month={q.month} tz={tz} />;
    case 'music/repertoire': { const s = (await getMine<Song[]>('/site/songs'))!; return s.length ? <><div className="overflow-x-auto rounded-xl border border-line bg-card"><table className="w-full min-w-[640px] text-left"><thead className="bg-navy text-white"><tr>{['Song', 'Composer', 'Language', 'Category', 'Voices'].map((x) => <th key={x} className="px-4 py-3 text-sm">{tx(x)}</th>)}</tr></thead><tbody>{s.map((x) => <tr key={x.id} className="border-t border-line"><td className="px-4 py-3 font-semibold">{x.title}</td><td className="px-4 py-3">{x.composer}{x.arranger && tx(' (arr. {0})', x.arranger)}</td><td className="px-4 py-3">{x.language}</td><td className="px-4 py-3">{x.category}</td><td className="px-4 py-3">{x.voice_parts}</td></tr>)}</tbody></table></div><More kind="songs" /></> : <Empty>{tx('The song list is being prepared by the Maestro.')}</Empty>; }
    case 'media/gallery': { const g = (await getMine<Media[]>('/site/gallery'))!; const l = await limits(); return g.length ? <><Gallery items={g} download={l.can_download ? 'yes' : 'locked'} /><More kind="gallery" /></> : <Empty>{tx('Photos will appear here soon.')}</Empty>; }
    case 'media/videos': { const all = (await getMine<VideoItem[]>('/site/videos'))!; const v = q.group ? all.filter((x) => x.category === q.group) : all; const groups = [...new Set(all.map((x) => x.category))];
      const bar = (groups.length > 1 || q.group) && <nav aria-label={tx('Video groups')} className="mb-6 flex flex-wrap gap-2">{['', ...groups.filter((g) => GROUP[g])].map((g) => <Link key={g} href={g ? `/media/videos?group=${g}` : '/media/videos'} aria-current={(q.group ?? '') === g ? 'page' : undefined} className={`btn btn-sm border ${(q.group ?? '') === g ? 'border-link bg-navy text-white' : 'border-line bg-card hover:bg-tint'}`}>{g ? tx(GROUP[g]) : tx('All videos')}</Link>)}</nav>;
      return v.length ? <>{bar}<Videos items={v} /><More kind="videos" /></> : q.group ? <>{bar}<Empty>{tx('There are no videos in this group yet.')}</Empty></> : <Empty>{tx('Videos will appear here soon.')}</Empty>; }
    case 'news': case 'news/announcements': case 'news/achievements': case 'alumni/stories': {
      const kind = { news: '', 'news/announcements': 'announcement', 'news/achievements': 'achievement', 'alumni/stories': 'story' }[slug];
      const n = (await get<NewsItem[]>(`/site/news?kind=${kind}`))!; return n.length ? n.map((x) => <NewsRow key={x.id} n={x} />) : <Empty>{tx('Nothing has been published here yet.')}</Empty>; }
    case 'alumni': return <div className="tiles grid gap-px overflow-hidden rounded-xl border border-line bg-line sm:grid-cols-2 lg:grid-cols-3">{NAV.find((n) => n.key === 'alumni')!.children!.slice(1).map((c) => <Link key={c.href} href={c.href} className="bg-card p-5 font-serif text-lg font-semibold text-heading hover:bg-tint">{translate(tx.lang)(c.key)}</Link>)}</div>;
    case 'alumni/directory': { const a = (await getMine<Alum[]>(`/site/alumni?q=${encodeURIComponent(q.q ?? '')}`))!; if (!(await limits()).directory) return <Members text={tx('The directory is open for members and alumni of the choir.')} />; return <><form className="mb-6 flex max-w-md gap-2"><input name="q" defaultValue={q.q} aria-label={tx('Search the directory')} placeholder={tx('Name, work or city')} className="input" /><button className="btn-gold">{tx('Search')}</button></form>
      {a.length ? <ul className="grid gap-px overflow-hidden rounded-xl border border-line bg-line md:grid-cols-2">{a.map((x, i) => <li key={i} className="bg-card p-5"><h3 className="font-serif text-xl font-semibold">{x.full_name}</h3><p className="text-muted">{[x.voice_family, x.years_active, x.occupation, x.location].filter(Boolean).join(', ')}</p>{x.offers_mentorship && <p className="mt-2"><Badge kind="good">{tx('Offers mentorship')}</Badge></p>}</li>)}</ul> : <Empty>{q.q ? tx('No one matches this search.') : tx('No one is listed yet. Be the first to register.')}</Empty>}</>; }
    case 'alumni/register': case 'alumni/mentorship': return <Reveal label={tx('Open the alumni form')} title={tx('Alumni registration')}><AlumniForm /></Reveal>;
    case 'alumni/give-back': case 'alumni/contact': return <Reveal label={tx('Write to the alumni coordinator')} title={tx('Message to the alumni coordinator')}><ContactForm kind="alumni" /></Reveal>;
    case 'contact': return <ContactPage />;
    case 'faq': return <div className="max-w-3xl divide-y divide-line border-y border-line">{(await get<{ question: string; answer: string }[]>('/site/faqs'))!.map((f) => <details key={f.question} className="group py-1"><summary className="min-h-11 py-3 font-semibold">{f.question}</summary><p className="pb-4 leading-relaxed">{f.answer}</p></details>)}</div>;
    case 'help': return <><HelpCentre /><Reveal label={tx('Send us a message')} title={tx('Message us')}><ContactForm /></Reveal></>;
  }
  return null;
}

function Banner({ title, subtitle, image, children }: { title: string; subtitle?: string; image?: Media | null; children?: ReactNode }) {
  return <div className="relative isolate overflow-hidden bg-navy text-white">{image && <><Pic media={image} alt="" eager className="absolute inset-0 -z-20 size-full object-cover" /><div className="absolute inset-0 -z-10 bg-navy/75" /></>}
    <div className="wrap pb-20 pt-12"><h1 className="max-w-4xl text-[clamp(2.1rem,4vw,3.4rem)] leading-tight text-white">{title}</h1>{subtitle && <p className="mt-2 font-serif text-xl italic text-gold">{subtitle}</p>}{children}</div><Ribbon /></div>;
}

export default async function CmsPage({ params, searchParams }: Props) { const tx = await getTx();
  const { slug } = await params;
  const { page, event: e, article: n } = await load(slug);
  const { timezone: tz } = await getSite();
  if (e) return <><Banner title={e.title} subtitle={e.summary} image={e.image} /><div className="wrap grid gap-10 py-12 lg:grid-cols-[1.6fr_1fr]"><div>
    {e.status === 'cancelled' && <p className="mb-5"><Badge kind="bad">{tx('This event is cancelled')}</Badge></p>}
    <p className="flex items-center gap-2.5 text-lg font-semibold"><CalendarDays className="text-warn" aria-hidden />{when(e.starts_at, tz, 'full', tx.lang)}{e.ends_at && tx(' to {0}', when(e.ends_at, tz, 'time'))}</p>
    {e.venue && <p className="mt-2 flex items-center gap-2.5 text-lg"><MapPin className="text-warn" aria-hidden />{e.venue}</p>}{e.description && <div className="mt-6"><Text>{e.description}</Text></div>}</div>
    {e.registration_open && e.status === 'published' && new Date(e.starts_at) > new Date() && <div className="card p-6"><h2 className="mb-4 text-2xl">{tx('Reserve your place')}</h2><EventForm id={e.id} /></div>}</div></>;
  if (n) return <><Banner title={n.title} subtitle={day(n.published_on ?? n.created_at, tx.lang)} /><article className="wrap py-12">{n.image && <Pic media={n.image} className="mb-8 max-h-[520px] w-full max-w-4xl rounded-xl object-cover" />}<Text>{n.body || n.summary}</Text>{n.link_url && <p className="mt-8"><a href={n.link_url} className="btn-gold" {...(n.link_url.startsWith('/') ? {} : { target: '_blank', rel: 'noopener noreferrer' })}>{n.link_label ? tx(n.link_label) : tx('Open the form')}</a></p>}</article></>;
  if (!page) notFound();
  const t = translate(asLang((await cookies()).get('cims_lang')?.value));
  const section = NAV.find((x) => x.children?.some((c) => c.href === '/' + page.slug));
  const more = await extra(page.slug, await searchParams);
  return <><Banner title={page.title} subtitle={page.subtitle} image={page.image}>
    {section && <nav aria-label={t(section.key)} className="mt-6 flex flex-wrap gap-x-6 gap-y-1">{section.children!.filter((c) => c.href !== '/join').map((c) => <Link key={c.href} href={c.href} aria-current={c.href === '/' + page.slug ? 'page' : undefined} className="border-b-2 border-transparent py-2 text-[.9375rem] font-semibold text-white/90 hover:text-gold aria-[current]:border-gold aria-[current]:text-gold">{t(c.key as Word)}</Link>)}</nav>}</Banner>
    <div className="wrap space-y-10 py-12">{page.slug === 'help' && more}{page.body && <Text>{page.body}</Text>}{page.slug !== 'help' && more && <div>{more}</div>}{page.slug.startsWith('about/') && <OfficialList />}</div></>;
}
