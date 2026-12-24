'use client';
import { useState, type ReactNode } from 'react';
import { Pencil, Printer } from 'lucide-react';
import { api } from '@/lib/api';
import { day, month, when } from '@/lib/format';
import { useData, Title, Wait } from './session';
import { Empty, useSite, useTx } from './ui';
import { FormModal, Select, TASK } from './work';

type Opt = [string, string][];
const EVENT: Record<string, string> = { rehearsal: 'Rehearsals', concert: 'Concerts', mass: 'Masses', prayer: 'Prayers', workshop: 'Workshops', meeting: 'Meetings', outreach: 'Outreach', reunion: 'Reunions', retreat: 'Retreats', competition: 'Competitions', celebration: 'Celebrations', event: 'Other activities' };
const MARK: Opt = [['present', 'Present'], ['late', 'Late'], ['excused', 'Excused'], ['absent', 'Absent'], ['pending', 'Not confirmed'], ['na', 'Not for this person']];
const MEET: Record<string, string> = { planned: 'Planned', held: 'Held', cancelled: 'Cancelled' };
const DEC: Record<string, string> = { open: 'Open', in_progress: 'In progress', done: 'Done', withdrawn: 'Withdrawn' };
const WORDS: Opt = [['foreword', 'Foreword'], ['highlights', 'Highlights of the year'], ['challenges', 'Difficulties'], ['plans', 'Plans for the next year']];
const Part = ({ title, children }: { title: string; children: ReactNode }) => <section className="border-t border-line pt-5 print:break-inside-avoid"><h2 className="mb-3 text-2xl">{title}</h2>{children}</section>;
const Rows = ({ rows }: { rows: [string, ReactNode][] }) => <dl className="grid gap-x-10 sm:grid-cols-2 print:grid-cols-2">{rows.map(([k, v]) => <div key={k} className="flex justify-between gap-4 border-b border-line py-2"><dt>{k}</dt><dd className="font-semibold tabular-nums">{v}</dd></div>)}</dl>;
const Table = ({ head, rows }: { head: string[]; rows: ReactNode[][] }) => <div className="overflow-x-auto" tabIndex={0} role="group"><table className="w-full min-w-[30rem] text-left print:min-w-0"><thead><tr className="border-b-2 border-line">{head.map((h, i) => <th key={i} className={`py-2 pr-3 ${i ? 'text-right' : ''}`}>{h}</th>)}</tr></thead><tbody>{rows.map((r, i) => <tr key={i} className="border-b border-line">{r.map((c, j) => <td key={j} className={`py-2 pr-3 ${j ? 'text-right tabular-nums' : ''}`}>{c}</td>)}</tr>)}</tbody></table></div>;
const Lines = ({ children }: { children: string }) => <p className="max-w-[72ch] whitespace-pre-wrap leading-relaxed">{children}</p>;
const money = (v: string) => Number(v).toLocaleString('en-US');

export function PrintReports() {
  const tx = useTx(); const tz = useSite().site.timezone; const { data: o, error } = useData<any>('/reports/options'); const [f, setF] = useState<any>({ kind: 'annual', year: null, event: null, committee: null });
  if (!o) return <Wait error={error} />; const year = f.year ?? String(o.years[0]), ev = f.event ?? o.events[0]?.id, com = f.committee ?? o.committees[0]?.id; const set = (p: object) => setF({ ...f, ...p });
  return <><div className="no-print"><Title sub={tx('Choose a report, then print it or save it as PDF. The numbers come from the records in CIMS.')} action={<button className="btn-gold" onClick={() => window.print()}><Printer size={18} aria-hidden />{tx('Print or save as PDF')}</button>}>{tx('Printable reports')}</Title>
    <div className="card mb-8 grid gap-4 p-5 sm:grid-cols-3"><Select label={tx('Report')} value={f.kind} onChange={(x) => set({ kind: x })} options={[['annual', 'Annual report'], ['event', 'One activity'], ['committee', 'One committee']]} />{f.kind !== 'event' && <Select label={tx('Year')} value={year} onChange={(x) => set({ year: x })} options={o.years.map((y: number): [string, string] => [String(y), String(y)])} />}{f.kind === 'event' && o.events.length > 0 && <Select label={tx('Activity')} value={ev} onChange={(x) => set({ event: x })} options={o.events.map((e: any): [string, string] => [e.id, `${e.title}, ${when(e.starts_at, tz)}`])} />}{f.kind === 'committee' && o.committees.length > 0 && <Select label={tx('Committee')} value={com} onChange={(x) => set({ committee: x })} options={o.committees.map((c: any): [string, string] => [c.id, c.name])} />}</div></div>
    {f.kind === 'annual' ? <Annual key={year} year={year} /> : f.kind === 'event' ? ev ? <EventReport key={ev} id={ev} /> : <Empty>{tx('There are no activities yet.')}</Empty> : com ? <CommitteeReport key={com + year} id={com} year={year} /> : <Empty>{tx('There are no committees yet.')}</Empty>}</>;
}
const Head = ({ title, sub }: { title: string; sub: string }) => { const { identity: i } = useSite().site; return <div className="border-b-4 border-gold pb-5"><p className="font-serif text-lg uppercase tracking-wide">{i.name}</p><h1 className="mt-1 text-4xl">{title}</h1><p className="mt-1 text-lg text-muted">{sub}</p></div>; };
const marks = (tx: any, a: any): [string, ReactNode][] => [...MARK.slice(0, 4).map(([k, l]): [string, ReactNode] => [tx(l), a[k]]), [tx('Came (present or late)'), a.rate === null ? '–' : `${a.rate}%`]];

function Annual({ year }: { year: string }) {
  const tx = useTx(); const { data: d, error, load } = useData<any>(`/reports/annual/${year}`); const [edit, setEdit] = useState(false); if (!d) return <Wait error={error} />;
  const text = (k: string) => d.words[k] && <Part title={tx(WORDS.find(([x]) => x === k)![1])}><Lines>{d.words[k]}</Lines></Part>; const F = d.finance; const cat = (type: string) => F.categories.filter((c: any) => c.kind === type);
  const moment = (h: any) => h.precision === 'year' ? String(year) : h.precision === 'month' ? `${month(+h.date.slice(5, 7) - 1)} ${year}` : day(h.date);
  return <article className="card space-y-8 p-6 sm:p-10 print:border-0 print:p-0"><Head title={tx('Annual report {0}', d.year)} sub={d.motto} />{d.can_write && <button className="btn-soft no-print" onClick={() => setEdit(true)}><Pencil size={16} aria-hidden />{tx('Write the texts of this report')}</button>}
    {text('foreword')}{text('highlights')}
    <Part title={tx('Members')}><Rows rows={[...(d.now ? [[tx('Active members today'), d.members.now] as [string, ReactNode]] : []), [tx('Joined this year'), d.members.joined], [tx('Moved to alumni'), d.members.to_alumni]]} /></Part>
    <Part title={tx('Activities')}>{Object.keys(d.activities).length ? <Rows rows={Object.entries(d.activities).map(([k, n]) => [tx(EVENT[k] ?? k), n as number])} /> : <p className="text-muted">{tx('Nothing recorded yet.')}</p>}</Part>
    {d.attendance.total > 0 && <Part title={tx('Attendance')}><Rows rows={marks(tx, d.attendance)} />{d.sections.length > 1 && <div className="mt-5"><Table head={[tx('Voice'), tx('Present'), tx('Late'), tx('Excused'), tx('Absent'), '%']} rows={d.sections.map((x: any) => [tx(x.name), x.present, x.late, x.excused, x.absent, x.rate ?? '–'])} /></div>}{d.families.length > 1 && <div className="mt-5"><Table head={[tx('Choir family'), tx('Present'), tx('Late'), tx('Excused'), tx('Absent'), '%']} rows={d.families.map((x: any) => [tx(x.name), x.present, x.late, x.excused, x.absent, x.rate ?? '–'])} /></div>}</Part>}
    <Part title={tx('Leadership and work')}><Rows rows={[[tx('Meetings held'), d.work.meetings], [tx('Decisions taken'), d.work.decisions], [tx('Tasks completed'), d.work.tasks_completed]]} />{d.leaders.length > 0 && <ul className="mt-4 grid gap-x-10 sm:grid-cols-2 print:grid-cols-2">{d.leaders.map((x: any, i: number) => <li key={i} className="py-1"><strong>{x.name}</strong>, {x.office}</li>)}</ul>}</Part>
    <Part title={tx('Music learning')}><Rows rows={[[tx('Lessons completed'), d.music.lessons], [tx('Quizzes answered'), d.music.quizzes], ...(d.now ? [[tx('Songs ready to sing'), d.music.songs_ready] as [string, ReactNode]] : [])]} /></Part>
    {(d.awards.length > 0 || d.certificates > 0) && <Part title={tx('Recognition')}><Rows rows={[[tx('Certificates issued'), d.certificates]]} />{d.awards.length > 0 && <ul className="mt-3 list-disc space-y-1 pl-6">{d.awards.map((a: any, i: number) => <li key={i}><strong>{a.name}</strong>: {a.title}</li>)}</ul>}</Part>}
    <Part title={tx('Alumni')}><Rows rows={[...(d.now ? [[tx('Approved records'), d.alumni.registered] as [string, ReactNode]] : []), [tx('Mentorships started'), d.alumni.mentorships], [tx('Support from alumni'), d.alumni.support]]} /></Part>
    {F && <Part title={tx('Finance in {0}', F.currency)}><Rows rows={[[tx('Money at the start'), money(F.opening)], [tx('Income'), money(F.income)], [tx('Expenses'), money(F.expense)], [tx('Money at the end'), money(F.balance)]]} />{F.categories.length > 0 && <div className="mt-5"><Table head={[tx('Category'), tx('Budget'), tx('Actual')]} rows={[...cat('income'), ...cat('expense')].map((c: any) => [`${tx(c.name)} (${tx(c.kind === 'income' ? 'Income' : 'Expenses')})`, money(c.budget), money(c.actual)])} /></div>}</Part>}
    {d.history.length > 0 && <Part title={tx('Moments to remember')}><ul className="list-disc space-y-1 pl-6">{d.history.map((h: any, i: number) => <li key={i}>{moment(h)}: {h.title}</li>)}</ul></Part>}{text('challenges')}{text('plans')}
    {edit && <FormModal title={tx('Annual report {0}', d.year)} fields={[]} start={d.words} onClose={() => setEdit(false)} save={async (v) => { await api(`/reports/annual/${year}`, 'PUT', v); await load(); }}>{({ T }) => <>{WORDS.map(([k, l]) => <div key={k}>{T(k, tx(l), { rows: 4, maxLength: 8000 })}</div>)}</>}</FormModal>}</article>;
}

function EventReport({ id }: { id: string }) {
  const tx = useTx(); const tz = useSite().site.timezone; const { data: d, error } = useData<any>(`/reports/event/${id}`); if (!d) return <Wait error={error} />;
  return <article className="card space-y-8 p-6 sm:p-10 print:border-0 print:p-0"><Head title={d.title} sub={[when(d.starts_at, tz), d.venue].filter(Boolean).join(', ')} />{d.summary && <Lines>{d.summary}</Lines>}
    <Part title={tx('Attendance')}>{d.people.length ? <><Rows rows={marks(tx, d.attendance)} /><div className="mt-5"><Table head={[tx('Name'), tx('Status')]} rows={d.people.map((p: any) => [p.name, tx(MARK.find(([k]) => k === p.status)?.[1] ?? p.status)])} /></div></> : <p className="text-muted">{tx('Nothing recorded yet.')}</p>}</Part>
    {d.registrations > 0 && <Part title={tx('Guests')}><Rows rows={[[tx('Website registrations'), d.registrations]]} /></Part>}
    {d.review && (d.review.went_well || d.review.to_improve || d.review.next_steps) && <Part title={tx('Review')}><div className="space-y-4">{([['went_well', 'What went well'], ['to_improve', 'What to improve'], ['next_steps', 'Next steps']] as Opt).filter(([k]) => d.review[k]).map(([k, l]) => <div key={k}><h3 className="font-semibold">{tx(l)}</h3><Lines>{d.review[k]}</Lines></div>)}</div></Part>}
    {d.rating.average !== null && <Part title={tx('What members thought')}><p className="mb-3 font-semibold">{tx('{0} of 5, from {1} answers', d.rating.average, d.rating.answers)}</p>{d.rating.comments.length > 0 && <ul className="list-disc space-y-1 pl-5">{d.rating.comments.map((c: string, i: number) => <li key={i} className="whitespace-pre-wrap">{c}</li>)}</ul>}</Part>}
    {d.guestbook.length > 0 && <Part title={tx('What guests said')}><ul className="space-y-3">{d.guestbook.map((g: any, i: number) => <li key={i}><Lines>{g.note}</Lines><p className="text-sm text-muted">{g.name}</p></li>)}</ul></Part>}</article>;
}

function CommitteeReport({ id, year }: { id: string; year: string }) {
  const tx = useTx(); const { data: d, error } = useData<any>(`/reports/committee/${id}/${year}`); if (!d) return <Wait error={error} />; const none = <p className="text-muted">{tx('Nothing recorded yet.')}</p>;
  return <article className="card space-y-8 p-6 sm:p-10 print:border-0 print:p-0"><Head title={d.name} sub={tx('Committee report {0}', d.year)} />{d.mandate && <Lines>{d.mandate}</Lines>}
    <Part title={tx('Members')}><p>{d.chair && <><strong>{d.chair}</strong> ({tx('Chair')}). </>}{d.members.filter((n: string) => n !== d.chair).join(', ')}</p></Part>
    <Part title={tx('Tasks')}>{d.tasks.length ? <Table head={[tx('Task'), tx('Status'), tx('Due')]} rows={d.tasks.map((t: any) => [<span key="t">{t.title}<span className="block text-sm text-muted">{t.people.join(', ')}</span></span>, tx(TASK[t.status][0]), t.due_on ? day(t.due_on) : ''])} /> : none}</Part>
    <Part title={tx('Meetings')}>{d.meetings.length ? <Table head={[tx('Meeting'), tx('Status'), tx('Present')]} rows={d.meetings.map((g: any) => [<span key="m">{g.title}<span className="block text-sm text-muted">{day(g.starts_at)}</span></span>, tx(MEET[g.status] ?? g.status), `${g.came} / ${g.invited}`])} /> : none}</Part>
    <Part title={tx('Decisions')}>{d.decisions.length ? <Table head={[tx('Decision'), tx('Status')]} rows={d.decisions.map((x: any) => [`${x.number} ${x.title}`, tx(DEC[x.status] ?? x.status)])} /> : none}</Part></article>;
}
