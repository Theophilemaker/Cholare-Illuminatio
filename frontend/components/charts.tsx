'use client';
import { Area, AreaChart, Bar, BarChart, CartesianGrid, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { month as monthName } from '@/lib/format';
import { useCalm } from './motion';
import { Empty, useTx } from './ui';

type M = { month: string; came: number; all: number; joined: number };
const tick = { fill: 'var(--muted)', fontSize: 13 };
const Tip = ({ active, payload, text }: any) => active && payload?.length ? <div className="rounded-lg border border-line bg-card px-3 py-2 text-sm text-ink shadow-[0_8px_24px_rgb(3_10_26/.18)]">{text(payload[0].payload)}</div> : null;
/** The same numbers as a table, for screen readers and for everybody who prefers it. */
const Table = ({ head, rows }: { head: string[]; rows: (string | number)[][] }) => { const tx = useTx(); return <details className="mt-3 text-sm"><summary className="min-h-8 font-semibold text-link">{tx('Show as a table')}</summary><table className="mt-2 w-full text-left"><thead><tr>{head.map((h) => <th key={h} className="py-1.5 pr-4 text-muted">{h}</th>)}</tr></thead><tbody>{rows.map((r) => <tr key={r[0]} className="border-t border-line">{r.map((c, i) => <td key={i} className="py-1.5 pr-4 tabular-nums">{c}</td>)}</tr>)}</tbody></table></details>; };

export default function LeaderCharts({ months }: { months: M[] }) {
  const tx = useTx(); const calm = useCalm(); const full = (m: string) => `${monthName(Number(m.slice(5)) - 1)} ${m.slice(0, 4)}`;
  const d = months.map((m) => ({ ...m, name: monthName(Number(m.month.slice(5)) - 1).slice(0, tx.lang === 'en' || tx.lang === 'sw' ? 3 : 4), share: m.all ? Math.round((m.came / m.all) * 100) : null })); const last = d.findLastIndex((x) => x.share !== null);
  return <div className="grid gap-6 lg:grid-cols-2">
    <section className="card p-5"><h2 className="text-xl">{tx('Attendance, last six months')}</h2><p className="text-sm text-muted">{tx('How many of the recorded members came, in percent')}</p>
      {last < 0 ? <div className="mt-4"><Empty>{tx('No attendance has been recorded in this period.')}</Empty></div> : <><div aria-hidden className="mt-4 h-56"><ResponsiveContainer width="100%" height="100%"><AreaChart accessibilityLayer={false} data={d} margin={{ top: 18, right: 48, left: -14, bottom: 0 }}><CartesianGrid vertical={false} stroke="var(--line)" /><XAxis dataKey="name" tick={tick} tickLine={false} axisLine={{ stroke: 'var(--line)' }} /><YAxis domain={[0, 100]} ticks={[0, 50, 100]} tick={tick} tickLine={false} axisLine={false} />
        <Tooltip cursor={{ stroke: 'var(--muted)' }} content={<Tip text={(x: any) => <><strong>{full(x.month)}</strong><br />{x.share === null ? tx('Nothing recorded yet.') : `${x.share}% (${x.came} / ${x.all})`}</>} />} /><Area type="monotone" dataKey="share" stroke="var(--v1)" strokeWidth={2} fill="var(--v1)" fillOpacity={0.1} connectNulls dot={{ r: 4, fill: 'var(--v1)', stroke: 'var(--card)', strokeWidth: 2, fillOpacity: 1 }} activeDot={{ r: 6, stroke: 'var(--card)', strokeWidth: 2 }} isAnimationActive={!calm} animationDuration={700}><LabelList dataKey="share" content={(p: any) => p.index === last ? <text x={p.x + 9} y={p.y + 5} fill="var(--ink)" fontSize={14} fontWeight={700}>{p.value}%</text> : null} /></Area></AreaChart></ResponsiveContainer></div>
        <Table head={[tx('Month'), tx('Came'), tx('Recorded')]} rows={d.map((x) => [full(x.month), x.came, x.all])} /></>}</section>
    <section className="card p-5"><h2 className="text-xl">{tx('New members, last six months')}</h2><p className="text-sm text-muted">{tx('Members by the month they joined')}</p><div aria-hidden className="mt-4 h-56"><ResponsiveContainer width="100%" height="100%"><BarChart accessibilityLayer={false} data={d} margin={{ top: 18, right: 8, left: -26, bottom: 0 }}><CartesianGrid vertical={false} stroke="var(--line)" /><XAxis dataKey="name" tick={tick} tickLine={false} axisLine={{ stroke: 'var(--line)' }} /><YAxis allowDecimals={false} tick={tick} tickLine={false} axisLine={false} />
      <Tooltip cursor={{ fill: 'var(--tint)' }} content={<Tip text={(x: any) => <><strong>{full(x.month)}</strong><br />{x.joined}</>} />} /><Bar dataKey="joined" fill="var(--v1)" maxBarSize={24} radius={[4, 4, 0, 0]} isAnimationActive={!calm} animationDuration={700}><LabelList dataKey="joined" position="top" fill="var(--ink)" fontSize={13} formatter={(v: any) => v || ''} /></Bar></BarChart></ResponsiveContainer></div><Table head={[tx('Month'), tx('Joined')]} rows={d.map((x) => [full(x.month), x.joined])} /></section></div>;
}
