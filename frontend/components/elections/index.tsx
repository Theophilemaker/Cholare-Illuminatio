'use client';
import { useEffect, useState, type ReactNode } from 'react';
import { CalendarDays, ChevronRight, Hourglass, Plus, Printer, Vote } from 'lucide-react';
import { day, when } from '@/lib/format';
import { Resource } from '../admin/resource';
import { OFFICES } from '../admin/config';
import { Bar } from '../motion';
import { Title, useData, Wait } from '../session';
import { Badge, Empty, Notice, useSite, useTx } from '../ui';
import { Letter } from './leaders';
import { One } from './one';
import { ElectionForm } from './form';

export type E = Record<string, any>;
export const ST: Record<string, [string, 'good' | 'bad' | 'warn' | 'info']> = { draft: ['Draft', 'info'], pending: ['Waits for approval', 'warn'], scheduled: ['Planned', 'info'], open: ['Vote is open', 'good'], closed: ['Vote is closed', 'warn'], verifying: ['Being checked', 'warn'], published: ['Result published', 'good'], cancelled: ['Cancelled', 'bad'] };

/** Counts down and turns the page over when the time has come. */
export function Until({ at, onDone }: { at: string; onDone?: () => void }) {
  const tx = useTx(); const [t, setT] = useState(() => Date.now()); const left = new Date(at).getTime() - t;
  useEffect(() => { const i = setInterval(() => setT(Date.now()), left < 120000 ? 1000 : 20000); return () => clearInterval(i); }, [left < 120000]); // eslint-disable-line
  useEffect(() => { if (left <= 0 && onDone) { const i = setTimeout(onDone, 1500); return () => clearTimeout(i); } }, [left <= 0]); // eslint-disable-line
  const m = Math.max(0, Math.floor(left / 60000)); const [d, h, n] = [Math.floor(m / 1440), Math.floor((m % 1440) / 60), m % 60];
  return <span role="timer" className="tabular-nums">{left <= 0 ? tx('now') : d ? tx('{0} days {1} h', d, h) : h ? tx('{0} h {1} min', h, n) : m ? tx('{0} min', n) : tx('{0} seconds', Math.ceil(left / 1000))}</span>;
}

export function Elections() {
  const tx = useTx(); const { data: d, error, load } = useData<any>('/elections'); const [id, setId] = useState<string | null>(null); const [tab, setTab] = useState('all'); const [add, setAdd] = useState(false); const [letter, setLetter] = useState<string | null>(null);
  const open = (x: string | null) => { setId(x); window.scrollTo({ top: 0 }); if (!x) load(); };
  if (!d) return <Wait error={error} />;
  if (letter) return <Letter id={letter} back={() => setLetter(null)} />;
  if (id) return <One key={id} id={id} back={() => open(null)} go={open} />;
  const tabs = [['all', 'Elections'], ['calendar', 'Calendar'], ['leaders', 'Leaders and history'], ...(d.can_manage ? [['offices', 'Offices']] : [])];
  return <><Title sub={tx('Choose the leaders of the choir. Your vote is secret: CIMS keeps who has voted, never for whom.')} action={d.can_manage && <button className="btn-gold" onClick={() => setAdd(true)}><Plus size={18} aria-hidden />{tx('New election')}</button>}>{tx('Elections and leadership')}</Title>
    {!d.enabled && <div className="mb-5"><Notice kind="warn">{tx('The elections are switched off. Members do not see this page. Switch them on under System settings.')}</Notice></div>}
    <div role="tablist" className="mb-6 flex gap-6 overflow-x-auto border-b border-line">{tabs.map(([k, l]) => <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)} className={`min-h-11 whitespace-nowrap border-b-[3px] font-semibold ${tab === k ? 'border-gold' : 'border-transparent text-muted'}`}>{tx(l)}</button>)}</div>
    {tab === 'all' ? <Overview d={d} open={open} /> : tab === 'calendar' ? <Dates items={d.items} open={open} /> : tab === 'leaders' ? <Leadership letter={setLetter} manage={d.can_manage} /> : <Resource r={OFFICES} embedded />}
    {add && <ElectionForm onClose={() => setAdd(false)} onSaved={(e) => open(e.id)} />}</>;
}

function Overview({ d, open }: { d: any; open: (x: string) => void }) {
  const tx = useTx(); const tz = useSite().site.timezone; const s = d.stats; const mine = d.items.filter((e: E) => e.may_vote);
  const groups: [string, string[]][] = [['Now', ['open', 'closed', 'verifying']], ['Coming', ['scheduled']], ['In preparation', ['draft', 'pending']], ['Finished', ['published', 'cancelled']]];
  const line = (e: E) => e.status === 'open' ? <>{tx('Ends in')} <Until at={e.ends_at} /></> : e.status === 'scheduled' && e.nominate_from ? (new Date(e.nominate_from) > new Date() ? <>{tx('Candidates from {0}', when(e.nominate_from, tz))}</> : new Date(e.nominate_until) > new Date() ? <>{tx('Name candidates until {0}', when(e.nominate_until, tz))}</> : <>{tx('Vote opens {0}', when(e.opens_at, tz))}</>) : e.status === 'published' && e.published_at ? day(e.published_at) : e.opens_at ? when(e.opens_at, tz) : '';
  return <div className="space-y-8">{mine.map((e: E) => <section key={e.id} className="overflow-hidden rounded-2xl bg-navy text-white"><div className="flex flex-wrap items-center gap-x-6 gap-y-4 border-l-8 border-gold p-6"><Vote size={40} className="shrink-0 text-gold" aria-hidden /><div className="min-w-[min(15rem,100%)] flex-1"><h2 className="text-2xl text-white">{e.title}</h2><p className="mt-1 flex items-center gap-2 text-white/90"><Hourglass size={17} aria-hidden /><span>{tx('Ends in')} <Until at={e.ends_at} /></span></p></div><button className="btn-gold" onClick={() => open(e.id)}>{tx('Go to the vote')}<ChevronRight size={18} aria-hidden /></button></div></section>)}
    <dl className="grid grid-cols-2 gap-px overflow-hidden rounded-xl border border-line bg-line sm:grid-cols-3 lg:grid-cols-6">{([['Elections', s.total], ['Coming', s.upcoming], ['Open now', s.active], ['Finished', s.completed], ['Members of the choir', s.members], ['Took part on average', s.participation === null ? '–' : `${s.participation}%`]] as [string, any][]).map(([k, v]) => <div key={k} className="flex flex-col-reverse justify-end bg-card p-4"><dt className="text-sm text-muted">{tx(k)}</dt><dd className="font-serif text-2xl font-semibold tabular-nums text-heading">{v}</dd></div>)}</dl>
    {!d.items.length ? <Empty>{tx('No election is planned.')}</Empty> : groups.map(([name, st]) => { const list = d.items.filter((e: E) => st.includes(e.status)); return list.length > 0 && <section key={name}><h2 className="mb-3 text-xl">{tx(name)}</h2><ul className="card divide-y divide-line">{list.map((e: E) => <li key={e.id} className="flex flex-wrap items-center gap-x-4 gap-y-3 p-4"><div className="min-w-[min(14rem,100%)] flex-1"><p className="font-semibold">{e.title}</p><p className="text-sm text-muted">{line(e)}{e.offices.length > 0 && <>. {e.offices.join(', ')}</>}</p>{e.status === 'open' && <div className="mt-2 flex max-w-sm items-center gap-3 text-sm"><span className="flex-1"><Bar value={Math.round((e.votes / Math.max(1, e.voters)) * 100)} label={tx('People who voted')} /></span><span className="tabular-nums">{e.votes} / {e.voters}</span></div>}</div>
      {e.on_committee && <Badge>Committee</Badge>}{e.voted && <Badge kind="good">You voted</Badge>}<Badge kind={ST[e.status][1]}>{ST[e.status][0]}</Badge><button className="btn-soft btn-sm" onClick={() => open(e.id)}>{tx('Open')}<span className="sr-only"> {e.title}</span></button></li>)}</ul></section>; })}</div>;
}

function Dates({ items, open }: { items: E[]; open: (x: string) => void }) {
  const tx = useTx(); const tz = useSite().site.timezone;
  const rows = items.filter((e) => ['scheduled', 'open', 'closed', 'verifying', 'published'].includes(e.status)).flatMap((e) => ([['nominate_from', 'Candidates can be named'], ['nominate_until', 'Last day for candidates'], ['opens_at', 'The vote opens'], ['ends_at', 'The vote ends'], ['published_at', 'Result published']] as [string, string][]).filter(([k]) => e[k]).map(([k, l]) => ({ at: e[k] as string, what: l, e }))).sort((a, b) => a.at.localeCompare(b.at));
  const now = new Date().toISOString(); const next = rows.filter((r) => new Date(r.at) >= new Date(now)); const old = rows.filter((r) => new Date(r.at) < new Date(now)).reverse(); if (!rows.length) return <Empty>{tx('No election is planned.')}</Empty>;
  const List = ({ list }: { list: typeof rows }) => <ol className="card divide-y divide-line">{list.map((r, i) => <li key={i} className="flex flex-wrap items-center gap-x-5 gap-y-2 p-4"><span className="grid w-14 shrink-0 place-items-center rounded-lg bg-tint py-1.5"><strong className="font-serif text-2xl leading-none">{when(r.at, tz, 'daynumber')}</strong><span className="text-xs">{when(r.at, tz, 'monthshort')}</span></span><div className="min-w-[min(12rem,100%)] flex-1"><p className="font-semibold">{tx(r.what)}</p><p className="text-sm text-muted">{when(r.at, tz)}</p></div><button className="link py-2 text-left" onClick={() => open(r.e.id)}>{r.e.title}</button></li>)}</ol>;
  return <div className="space-y-8">{next.length > 0 && <section><h2 className="mb-3 flex items-center gap-2 text-xl"><CalendarDays size={21} aria-hidden />{tx('Coming')}</h2><List list={next} /></section>}{old.length > 0 && <section><h2 className="mb-3 text-xl">{tx('Over')}</h2><List list={old.slice(0, 30)} /></section>}</div>;
}

function Leadership({ letter, manage }: { letter: (id: string) => void; manage: boolean }) {
  const tx = useTx(); const { data: d, error } = useData<any>('/elections/leadership'); if (!d) return <Wait error={error} />;
  const Letters = ({ x }: { x: E }) => x.elected && manage ? <button className="btn-soft btn-sm" onClick={() => letter(x.id)}><Printer size={15} aria-hidden />{tx('Appointment letter')}<span className="sr-only"> {x.name}</span></button> : null;
  const years = [...new Set<string>(d.earlier.map((x: E) => x.end_date.slice(0, 4)))];
  return <div className="space-y-10"><section><h2 className="mb-4 text-2xl">{tx('Leaders now')}</h2>{d.now.length ? <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{d.now.map((x: E) => <li key={x.id} className="card flex flex-col gap-1 border-t-4 border-t-gold p-5"><p className="font-serif text-xl font-semibold text-heading">{x.name}</p><p className="font-semibold text-link">{x.role_title.split(', ').map((r: string) => tx(r)).join(', ')}</p>{x.start_date && <p className="text-sm text-muted">{day(x.start_date)}{x.end_date && ` – ${day(x.end_date)}`}</p>}<div className="mt-auto flex flex-wrap items-center gap-2 pt-3">{x.elected && <Badge kind="good">Elected</Badge>}<Letters x={x} /></div></li>)}</ul> : <Empty>{tx('The leaders will appear here.')}</Empty>}</section>
    <section><h2 className="mb-4 text-2xl">{tx('Earlier teams')}</h2>{years.length ? <div className="space-y-6">{years.map((y) => <div key={y}><h3 className="mb-2 font-semibold">{tx('Until {0}', y)}</h3><ul className="card divide-y divide-line">{d.earlier.filter((x: E) => x.end_date.startsWith(y)).map((x: E) => <li key={x.id} className="flex flex-wrap items-center gap-x-4 gap-y-1 p-4"><span className="min-w-[min(12rem,100%)] flex-1"><strong>{x.name}</strong>, {tx(x.role_title)}</span><span className="text-sm text-muted">{x.start_date && `${day(x.start_date)} – `}{day(x.end_date)}</span></li>)}</ul></div>)}</div> : <Empty>{tx('When a term ends, the leaders move here by themselves.')}</Empty>}</section></div>;
}
export const Section = ({ title, children, action }: { title: string; children: ReactNode; action?: ReactNode }) => <section><div className="mb-3 flex flex-wrap items-center justify-between gap-3"><h2 className="text-xl">{title}</h2>{action}</div>{children}</section>;
