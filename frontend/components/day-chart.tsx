'use client';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { day } from '@/lib/format';
import { useCalm } from './motion';
import { useTx } from './ui';

const tick = { fill: 'var(--muted)', fontSize: 13 };
/** One bar for each day: what worked, and on top what failed. */
export default function DayChart({ days, good, bad }: { days: { day: string; good: number; bad: number }[]; good: string; bad: string }) {
  const tx = useTx(); const calm = useCalm(); const short = (d: string) => `${+d.slice(8)}.${+d.slice(5, 7)}.`;
  return <><ul className="mt-2 flex gap-5 text-sm"><li className="flex items-center gap-2"><span aria-hidden className="size-3 rounded-sm" style={{ background: 'var(--v1)' }} />{tx(good)}</li><li className="flex items-center gap-2"><span aria-hidden className="size-3 rounded-sm bg-bad" />{tx(bad)}</li></ul><div aria-hidden className="mt-3 h-52"><ResponsiveContainer width="100%" height="100%"><BarChart accessibilityLayer={false} data={days} margin={{ top: 6, right: 4, left: -26, bottom: 0 }}><CartesianGrid vertical={false} stroke="var(--line)" /><XAxis dataKey="day" tickFormatter={short} tick={tick} tickLine={false} axisLine={{ stroke: 'var(--line)' }} interval="preserveStartEnd" minTickGap={14} /><YAxis allowDecimals={false} tick={tick} tickLine={false} axisLine={false} /><Tooltip cursor={{ fill: 'var(--tint)' }} content={({ active, payload }: any) => active && payload?.length ? <div className="rounded-lg border border-line bg-card px-3 py-2 text-sm text-ink"><strong>{day(payload[0].payload.day)}</strong><br />{tx(good)}: {payload[0].payload.good}<br />{tx(bad)}: {payload[0].payload.bad}</div> : null} /><Bar dataKey="good" stackId="a" fill="var(--v1)" stroke="var(--card)" maxBarSize={22} isAnimationActive={!calm} /><Bar dataKey="bad" stackId="a" fill="var(--bad)" stroke="var(--card)" maxBarSize={22} radius={[4, 4, 0, 0]} isAnimationActive={!calm} /></BarChart></ResponsiveContainer></div>
    <details className="mt-2 text-sm"><summary className="min-h-8 font-semibold text-link">{tx('Show as a table')}</summary><table className="mt-2 w-full text-left"><thead><tr>{[tx('Date'), tx(good), tx(bad)].map((h) => <th key={h} className="py-1.5 pr-4 text-muted">{h}</th>)}</tr></thead><tbody>{days.map((x) => <tr key={x.day} className="border-t border-line"><td className="py-1.5 pr-4">{day(x.day)}</td><td className="tabular-nums">{x.good}</td><td className="tabular-nums">{x.bad}</td></tr>)}</tbody></table></details></>;
}
