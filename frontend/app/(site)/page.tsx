import Link from 'next/link';
import { ArrowRight, CalendarDays, Eye, Music, Radio, Target, Users } from 'lucide-react';
import { cookies } from 'next/headers';
import { Hero } from '@/components/hero';
import { Film } from '@/components/film';
import { Gallery } from '@/components/gallery';
import { EventRow, Families, Leaders, NewsRow, Videos } from '@/components/lists';
import { LiveNow } from '@/components/live';
import { ICONS, Pillars } from '@/components/pillars';
import { OfficialList } from '@/components/official';
import { Pic } from '@/components/ui';
import { NumbersStrip, SponsorStrip, type Sponsor, type Stat } from '@/components/journey';
import { Guests, Updates, type Update } from '@/components/updates';
import { when } from '@/lib/format';
import { NewsletterForm } from '@/components/forms';
import { asLang, translate } from '@/lib/i18n';
import { get, getSite, getTx } from '@/lib/server';
import type { EventItem, Family, LeaderItem, Media, NewsItem, Slide, Stream, VideoItem } from '@/lib/types';

type Service = { id: string; title: string; place: string; helped: number; outcome: string; image: Media | null };
type Home = { updates: Update[]; guests: { name: string; place: string; message: string }[]; service: Service[]; numbers: Stat[]; sponsors: Sponsor[]; slides: Slide[]; events: EventItem[]; news: NewsItem[]; sections: Family[]; families: Family[]; leaders: LeaderItem[]; gallery: Media[]; videos: VideoItem[]; streams: Stream[] };

export default async function HomePage() { const tx = await getTx();
  const [site, d, jar] = [await getSite(), (await get<Home>('/site/home'))!, await cookies()];
  const t = translate(asLang(jar.get('cims_lang')?.value));
  const h = site.home;
  const More = ({ href }: { href: string }) => <Link href={href} className="flex min-h-11 shrink-0 items-center gap-1.5 font-semibold text-link hover:underline">{t('viewAll')}<ArrowRight size={17} aria-hidden /></Link>;
  const Head = ({ title, href }: { title: string; href?: string }) => <div className="mb-6 flex flex-wrap items-center justify-between gap-4"><h2 className="text-3xl">{title}</h2>{href && <More href={href} />}</div>;
  return <>
    {d.slides.length ? <Hero slide={d.slides[0]} /> : <h1 className="wrap py-16 text-5xl">{site.identity.name}</h1>}
    {d.streams[0] && <section className="border-b border-line bg-card"><div className="wrap flex flex-wrap items-center gap-x-5 gap-y-3 py-4">{d.streams[0].state === 'live' ? <LiveNow /> : <Radio className="text-warn" aria-hidden />}<p className="min-w-[min(14rem,100%)] flex-1"><strong className="font-semibold">{d.streams[0].title}</strong>{d.streams[0].state !== 'live' && <span className="block text-[.9375rem] text-muted">{tx('Livestream')}, {when(d.streams[0].starts_at, site.timezone, 'full', tx.lang)}</span>}</p><Link href="/live" className="btn-gold btn-sm">{d.streams[0].state === 'live' ? tx('Watch now') : tx('See the livestreams')}</Link></div></section>}
    {h.highlights.length > 0 && <ul className="wrap grid grid-cols-2 gap-y-6 py-8 md:grid-cols-3 xl:grid-flow-col xl:auto-cols-fr xl:grid-cols-none">
      {h.highlights.map((x) => { const I = ICONS[x.icon] ?? Music; const body = <><span className="mx-auto grid size-12 place-items-center rounded-full bg-navy text-gold"><I size={24} aria-hidden /></span><span className="mt-2.5 block font-bold text-heading">{x.title}</span><span className="block text-sm text-muted">{x.text}</span></>;
        return <li key={x.title} className="border-line px-3 text-center xl:border-r xl:last:border-0">{x.url ? <Link href={x.url} className="block rounded-lg py-1 hover:underline">{body}</Link> : body}</li>; })}</ul>}
    {d.updates.length > 0 && <Updates title={h.updates_title} list={d.updates} tz={site.timezone} />}
    {site.film.show && <Film />}
    {(h.show_events || h.show_news) && <div className="wrap grid gap-6 pb-14 lg:grid-cols-[1fr_1.05fr_1fr]">
      {h.show_events && <section className="card flex flex-col overflow-hidden"><div className="flex flex-wrap items-center justify-between bg-navy px-5 py-2 text-white"><h2 className="flex items-center gap-2.5 font-sans text-lg font-bold text-white"><CalendarDays size={22} className="text-gold" aria-hidden />{t('upcoming')}</h2><Link href="/activities/events" className="flex min-h-11 items-center text-sm font-semibold hover:underline">{t('viewAll')}</Link></div>
        <div className="px-5">{d.events.length ? d.events.slice(0, 2).map((e) => <EventRow key={e.id} e={e} tz={site.timezone} />) : <p className="py-10 text-center text-muted">{tx('New dates will appear here as soon as they are confirmed.')}</p>}</div></section>}
      <section className="relative overflow-hidden rounded-xl bg-navy p-7 text-white"><div className="grid h-full gap-6 sm:grid-cols-2 sm:gap-0 sm:divide-x sm:divide-gold/70">
        <div className="sm:pr-6"><h2 className="flex items-center gap-2 text-xl text-gold"><Target size={24} aria-hidden />{t('ourMission')}</h2><p className="mt-3 leading-relaxed">{h.mission}</p></div>
        <div className="sm:pl-6"><h2 className="flex items-center gap-2 text-xl text-gold"><Eye size={24} aria-hidden />{t('ourVision')}</h2><p className="mt-3 leading-relaxed">{h.vision}</p></div></div></section>
      {h.show_news && <section className="card overflow-hidden"><div className="flex items-center justify-between border-b border-line px-5 py-2"><h2 className="font-sans text-lg font-bold">{t('latest')}</h2><Link href="/news" className="flex min-h-11 items-center text-sm font-semibold text-link hover:underline">{t('viewAll')}</Link></div>
        <div className="px-5">{d.news.length ? d.news.slice(0, 2).map((n) => <NewsRow key={n.id} n={n} />) : <p className="py-10 text-center text-muted">{tx('The choir has not published news yet.')}</p>}</div></section>}
    </div>}
    {h.show_intro && <section className="border-y border-line bg-card"><div className="wrap grid items-center gap-8 py-16 lg:grid-cols-[1.3fr_1fr] lg:gap-16">
      <div><h2 className="text-[clamp(2rem,3.4vw,3rem)] leading-tight">{h.intro_title}</h2><p className="mt-4 max-w-[60ch] text-lg leading-relaxed">{h.intro_text}</p><Link href="/about/our-story" className="btn-gold mt-6">{t('story')}<ArrowRight size={18} aria-hidden /></Link></div>
      {h.values.length > 0 && <ul className="border-l-4 border-gold pl-7 font-serif text-2xl leading-relaxed text-heading">{h.values.map((v) => <li key={v}>{v}</li>)}</ul>}</div></section>}
    {h.show_pillars && h.pillars.length > 0 && <section className="wrap pt-16"><h2 className="text-3xl">{h.pillars_title}</h2>{h.pillars_text && <p className="mb-6 mt-2 max-w-[70ch] text-lg leading-relaxed text-muted">{h.pillars_text}</p>}<Pillars items={h.pillars} /></section>}
    {d.numbers.length > 0 && <div className="pt-16"><NumbersStrip list={d.numbers} /></div>}
    {h.show_families && d.sections.length > 0 && <section className="wrap py-16"><Head title={t('voices')} href="/our-choir/voices" /><Families items={d.sections} /></section>}
    {h.show_families && d.families.length > 0 && <section className="wrap pb-16"><Head title={t('families')} href="/our-choir/families" /><Families items={d.families} /></section>}
    {h.show_leadership && d.leaders.length > 0 && <section className="wrap pb-16"><Head title={t('leadership')} href="/our-choir/leadership" /><Leaders items={d.leaders.slice(0, 5)} /></section>}
    {d.service.length > 0 && <section className="wrap pb-16"><Head title={tx('We serve with our hands')} href="/service" /><ul className="grid gap-6 md:grid-cols-3">{d.service.map((p) => <li key={p.id} className="card overflow-hidden">{p.image && <Pic media={p.image} sizes="(min-width:768px) 33vw, 100vw" className="h-44 w-full object-cover" />}<div className="p-5"><h3 className="text-xl">{p.title}</h3>{p.helped > 0 && <p className="mt-1 font-semibold text-link">{tx('{0} people helped', p.helped)}</p>}<p className="mt-2 line-clamp-4">{p.outcome}</p></div></li>)}</ul></section>}
    {h.show_papers && <div className="wrap pb-16 empty:hidden"><OfficialList /></div>}
    {h.show_gallery && d.gallery.length > 0 && <section className="wrap pb-16"><Head title={t('gallery')} href="/media/gallery" /><Gallery items={d.gallery} /></section>}
    {h.show_videos && d.videos.length > 0 && <section className="wrap pb-16"><Head title={t('videos')} href="/media/videos" /><Videos items={d.videos} /></section>}
    {d.guests.length > 0 && <Guests list={d.guests} />}
    {d.sponsors.length > 0 && <SponsorStrip list={d.sponsors} />}
    <section className="bg-tint"><div className={`wrap grid gap-10 py-14 ${h.show_alumni ? 'lg:grid-cols-2 lg:gap-16' : ''}`}>
      <div><h2 className="text-3xl">{h.join_title}</h2><p className="mt-3 max-w-[56ch] leading-relaxed">{h.join_text}</p><Link href="/register" className="btn-gold mt-5"><Users size={19} aria-hidden />{t('join')}</Link></div>
      {h.show_alumni && <div><h2 className="text-3xl">{h.alumni_title}</h2><p className="mt-3 max-w-[56ch] leading-relaxed">{h.alumni_text}</p><Link href="/alumni" className="btn-soft mt-5">{t('alumni')}<ArrowRight size={18} aria-hidden /></Link></div>}</div></section>
  </>;
}
