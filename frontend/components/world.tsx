'use client';
import { useState } from 'react';
import { COUNTRIES, LAND } from '@/lib/world';
import { useTx } from './ui';

export type Spot = { id: string; title: string; country: string; city?: string };
/** Partner choirs on the map. Rings show one country; the list under the map says the same in words. */
export function WorldMap({ spots, onPick }: { spots: Spot[]; onPick?: (country: string) => void }) {
  const tx = useTx(); const [at, setAt] = useState('');
  const by = Object.entries(spots.reduce<Record<string, Spot[]>>((a, s) => { if (COUNTRIES[s.country]) (a[s.country] ??= []).push(s); return a; }, {}));
  const home = COUNTRIES.Rwanda; const shown = by.find(([c]) => c === at);
  return <figure className="overflow-hidden rounded-2xl bg-[#050f2a] text-white"><svg viewBox="0 0 1000 400" className="block w-full" role="img" aria-label={tx('World map: {0} countries', by.length)}>
      <defs><radialGradient id="sea" cx="55%" cy="55%" r="75%"><stop offset="0" stopColor="#0d2358" /><stop offset="1" stopColor="#050f2a" /></radialGradient></defs><rect width="1000" height="400" fill="url(#sea)" />
      {[...Array(9)].map((_, i) => <line key={i} x1={(i + 1) * 100} x2={(i + 1) * 100} y1="0" y2="400" stroke="#fff" strokeOpacity=".05" />)}{[...Array(3)].map((_, i) => <line key={i} y1={(i + 1) * 100} y2={(i + 1) * 100} x1="0" x2="1000" stroke="#fff" strokeOpacity=".05" />)}
      <path d={LAND} fill="#1b3a7d" stroke="#6f95e8" strokeWidth=".6" strokeLinejoin="round" />
      {by.filter(([c]) => c !== 'Rwanda').map(([c]) => { const [x, y] = COUNTRIES[c]; return <path key={c} d={`M${home[0]} ${home[1]}Q${(home[0] + x) / 2} ${Math.min(home[1], y) - 40 - Math.abs(home[0] - x) / 8} ${x} ${y}`} fill="none" stroke="var(--gold)" strokeOpacity={at === c ? 1 : 0.5} strokeWidth={at === c ? 1.6 : 0.9} />; })}
      <g><circle cx={home[0]} cy={home[1]} r="4.5" fill="var(--gold)" /><circle cx={home[0]} cy={home[1]} r="9" fill="none" stroke="var(--gold)" /><text x={home[0] + 13} y={home[1] + 4} fill="#fff" fontSize="12" fontWeight="700">Illuminatio</text></g>
      {by.map(([c, s]) => { const [x, y] = COUNTRIES[c]; const on = at === c; return <g key={c} className="cursor-pointer" onMouseEnter={() => setAt(c)} onClick={() => { setAt(c); onPick?.(c); }}>{[8, 14, 20].map((r, i) => <circle key={r} cx={x} cy={y} r={r} fill="none" stroke="#7fd4ff" strokeOpacity={0.7 - i * 0.22} className="map-ring" style={{ animationDelay: `${i * 0.35}s` }} />)}<circle cx={x} cy={y} r={on ? 6 : 4.5} fill="#fff" stroke="#7fd4ff" strokeWidth="2" /><title>{`${c}: ${s.length}`}</title></g>; })}</svg>
    <figcaption className="border-t border-white/15 px-5 py-4">{by.length ? <ul className="flex flex-wrap gap-2">{by.map(([c, s]) => <li key={c}><button type="button" aria-pressed={at === c} onMouseEnter={() => setAt(c)} onFocus={() => setAt(c)} onClick={() => { setAt(c); onPick?.(c); }} className={`min-h-9 rounded-full border px-3.5 text-sm transition-colors ${at === c ? 'border-gold bg-gold font-semibold text-navy' : 'border-white/40 hover:border-gold'}`}>{c} ({s.length})</button></li>)}</ul> : <p className="text-white/85">{tx('Accepted partner choirs appear on this map.')}</p>}{shown && <p className="mt-3 text-[.9375rem]">{shown[1].map((s) => [s.title, s.city].filter(Boolean).join(', ')).join('; ')}</p>}</figcaption></figure>;
}
