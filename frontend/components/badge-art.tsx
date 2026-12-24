'use client';
import { BookOpen, CalendarCheck, Crown, Flame, Heart, HeartHandshake, Medal, Mic, Music, Sprout, Star, Trophy } from 'lucide-react';

export const ICONS = { star: Star, heart: Heart, music: Music, crown: Crown, calendar: CalendarCheck, hands: HeartHandshake, trophy: Trophy, sprout: Sprout, flame: Flame, book: BookOpen, mic: Mic, medal: Medal };
export const TONES: Record<string, [string, string, string]> = { gold: ['Gold', '#f5b51b', '#071c46'], blue: ['Blue', '#1d4ed8', '#ffffff'], green: ['Green', '#15803d', '#ffffff'], wine: ['Wine red', '#9f1239', '#ffffff'], purple: ['Purple', '#6d28d9', '#ffffff'], teal: ['Teal', '#0f766e', '#ffffff'] };
/** The badge of a reason: a medal with twelve soft points, in the colour of the reason. */
export function BadgeArt({ k, size = 56 }: { k?: { icon: string; colour: string }; size?: number }) {
  const I = ICONS[(k?.icon ?? 'star') as keyof typeof ICONS] ?? Star; const [, bg, ink] = TONES[k?.colour ?? 'gold'] ?? TONES.gold; const d = Array.from({ length: 48 }, (_, i) => { const a = (i / 48) * Math.PI * 2, r = 46 + 3.4 * Math.cos(12 * a); return `${i ? 'L' : 'M'}${(50 + r * Math.sin(a)).toFixed(1)} ${(50 - r * Math.cos(a)).toFixed(1)}`; }).join('') + 'Z';
  return <span aria-hidden className="relative inline-grid shrink-0 place-items-center" style={{ width: size, height: size, color: ink }}><svg viewBox="0 0 100 100" className="absolute inset-0"><path d={d} fill={bg} /><circle cx="50" cy="50" r="37" fill="none" stroke={ink} strokeOpacity=".55" strokeWidth="2" /></svg><I size={size * .42} className="relative" strokeWidth={2.2} /></span>;
}
