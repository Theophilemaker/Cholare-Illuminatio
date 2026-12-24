'use client';
import { useEffect, useState } from 'react';
import { Pause, Play } from 'lucide-react';
import type { Media } from '@/lib/types';
import { Pic, useTx } from './ui';

/** The built-in picture stays the first one until the Admin chooses another. */
export const all = (first: Media | null, more: Media[]): (Media | null)[] => (first ? more : [null, ...more]);
/** A picture from the library, or the address of a built-in one. */
export type Shot = Media | string | null;
export const still = () => matchMedia('(prefers-reduced-motion: reduce)').matches || document.documentElement.dataset.motion === 'reduced';

/** Several pictures on the same place. One fades softly into the next. Only the picture on show and the next one are loaded. */
export function Layers({ images, fallback, at, x, y, sizes, eager, className = '' }: { images: Shot[]; fallback: string; at: number; x: number; y: number; sizes?: string; eager?: boolean; className?: string }) {
  const n = images.length; const [seen, setSeen] = useState(0); useEffect(() => setSeen((s) => Math.max(s, at + 1)), [at]);
  if (n < 2) return <Pic media={typeof images[0] === 'string' ? null : images[0]} fallback={typeof images[0] === 'string' ? images[0] : fallback} alt="" eager={eager} x={x} y={y} sizes={sizes} className={`size-full object-cover ${className}`} />;
  return <>{images.map((m, k) => (k <= seen || k === at) && <div key={typeof m === 'string' ? m : `${m?.id ?? 'first'}-${k}`} aria-hidden={k !== at} className="absolute inset-0 transition-opacity duration-[1400ms] ease-in-out" style={{ opacity: k === at ? 1 : 0 }}><Pic media={typeof m === 'string' ? null : m} fallback={typeof m === 'string' ? m : fallback} alt="" eager={eager && k === 0} x={x} y={y} sizes={sizes} className={`size-full object-cover ${k === at ? className : ''}`} /></div>)}</>;
}

/** The changing pictures behind the sign-in and registration forms. Everybody can stop them. */
export function useTurns(n: number, seconds: number) {
  const [at, setAt] = useState(0); const [play, setPlay] = useState(false);
  useEffect(() => { if (n > 1 && !still()) setPlay(true); }, [n]);
  useEffect(() => { if (!play || n < 2) return; const t = setTimeout(() => setAt((at + 1) % n), seconds * 1000); return () => clearTimeout(t); }, [play, at, n, seconds]);
  return { at: n ? at % n : 0, setAt, play, setPlay };
}
export function Turns({ n, at, setAt, play, setPlay }: { n: number } & ReturnType<typeof useTurns>) {
  const tx = useTx(); if (n < 2) return null;
  return <div className="flex items-center gap-0.5"><button type="button" onClick={() => setPlay(!play)} aria-label={play ? tx('Stop the moving pictures') : tx('Play the moving pictures')} className="grid size-10 place-items-center rounded-full bg-navy/60 hover:bg-navy">{play ? <Pause size={16} /> : <Play size={16} />}</button>
    {Array.from({ length: n }, (_, k) => <button key={k} type="button" onClick={() => setAt(k)} aria-current={k === at} aria-label={tx('Picture {0}', k + 1)} className="grid h-10 w-6 place-items-center"><span className={`block h-2 rounded-full transition-all ${k === at ? 'w-5 bg-gold' : 'w-2 bg-white/80'}`} /></button>)}</div>;
}
