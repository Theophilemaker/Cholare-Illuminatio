import Link from 'next/link';
import { BookOpen, CalendarDays, Church, Globe, HeartHandshake, Mic, Music, Sparkles, Star, Trophy, Users, type LucideIcon } from 'lucide-react';
import type { Highlight } from '@/lib/types';

export const ICONS: Record<string, LucideIcon> = { music: Music, users: Users, heart: HeartHandshake, trophy: Trophy, book: BookOpen, calendar: CalendarDays, star: Star, mic: Mic, church: Church, sparkles: Sparkles, globe: Globe };
/** What the choir stands on, side by side like the pillars of a church. */
export function Pillars({ items }: { items: Highlight[] }) {
  return <ul className="grid gap-px overflow-hidden rounded-xl bg-gold/40 sm:grid-cols-2 lg:grid-flow-col lg:auto-cols-fr lg:grid-cols-none">{items.map((x) => { const I = ICONS[x.icon] ?? Star; const body = <><I size={34} strokeWidth={1.6} aria-hidden className="text-gold" /><h3 className="mt-4 font-serif text-xl font-semibold leading-snug text-white">{x.title}</h3><p className="mt-1.5 text-[.9375rem] leading-relaxed text-white/85">{x.text}</p></>;
    return <li key={x.title} className="bg-navy sm:last:odd:col-span-2 lg:last:odd:col-span-1">{x.url ? <Link href={x.url} className="block h-full p-6 hover:bg-white/5">{body}</Link> : <div className="h-full p-6">{body}</div>}</li>; })}</ul>;
}
