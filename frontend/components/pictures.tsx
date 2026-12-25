'use client';
import { useEffect, useRef, useState, type CSSProperties } from 'react';
import { ChevronLeft, ChevronRight, Pause, Play } from 'lucide-react';
import type { Effect, Media } from '@/lib/types';
import { Pic, useTx } from './ui';

/** The built-in picture stays the first one until the Admin chooses another. */
export const all = (first: Media | null, more: Media[]): (Media | null)[] => (first ? more : [null, ...more]);
/** A picture from the library, or the address of a built-in one. */
export type Shot = Media | string | null;

/** Several pictures on the same place. Each one moves slowly inside its frame, then the next one comes in with a fade or like a ring on water. Only the pictures around the current one are loaded. */
export function Layers({ images, fallback, at, x, y, sizes, eager, seconds, effect, play, asked }: { images: Shot[]; fallback: string; at: number; x: number; y: number; sizes?: string; eager?: boolean; seconds: number; effect: Effect; play: boolean; asked?: boolean }) {
  const n = images.length; const now = useRef({ at, last: -1 }); if (now.current.at !== at) now.current = { at, last: now.current.at }; const last = now.current.last;
  return <div className={`bg-stage absolute inset-0 isolate overflow-hidden ${asked ? 'bg-live' : ''}`}>{images.map((m, k) => { if (k !== at && k !== last && k !== (at + 1) % n) return null; const on = k === at; const how = effect === 'mix' ? (k % 2 ? 'ripple' : 'fade') : effect;
    return <div key={typeof m === 'string' ? m : `${m?.id ?? 'first'}-${k}`} aria-hidden={!on} className={`bg-layer ${on && last >= 0 ? `bg-${how}` : ''}`} style={{ zIndex: on ? 2 : k === last ? 1 : 0, opacity: on || k === last ? 1 : 0, '--rx': `${[62, 38, 74, 50][k % 4]}%`, '--ry': `${[40, 58, 34, 50][k % 4]}%` } as CSSProperties}>
      <div className={`size-full ${on || k === last ? `bg-move-${k % 4}` : ''}`} style={{ animationDuration: `${seconds + 2}s`, animationPlayState: play ? 'running' : 'paused' }}><Pic media={typeof m === 'string' ? null : m} fallback={typeof m === 'string' ? m : fallback} alt="" eager={eager && k === 0} x={x} y={y} sizes={sizes} className="size-full object-cover" /></div></div>; })}</div>;
}

/** The turns of the pictures. Everybody can stop them for this visit. On the next visit they move again. "asked" = the visitor pressed play, so the pictures also move on a computer that shows few animations. */
export function useTurns(n: number, seconds: number, hold = false) {
  const [at, setAt] = useState(0); const [play, set] = useState(true); const [asked, setAsked] = useState(false);
  useEffect(() => { try { localStorage.removeItem('cims_still'); const v = sessionStorage.getItem('cims_still'); if (v === '1') set(false); if (v === '0') setAsked(true); } catch { /* without memory */ } }, []);
  const setPlay = (v: boolean) => { set(v); setAsked(v); try { sessionStorage.setItem('cims_still', v ? '0' : '1'); } catch { /* without memory */ } };
  useEffect(() => { if (!play || hold || n < 2) return; const t = setTimeout(() => setAt((at + 1) % n), seconds * 1000); return () => clearTimeout(t); }, [play, hold, at, n, seconds]);
  return { at: n ? at % n : 0, setAt, play, setPlay, asked };
}
export function Turns({ n, at, setAt, play, setPlay }: { n: number } & Omit<ReturnType<typeof useTurns>, 'asked'>) {
  const tx = useTx(); const round = 'grid size-10 place-items-center rounded-full bg-navy/60 hover:bg-navy';
  return <div className="flex items-center gap-0.5"><button type="button" onClick={() => setPlay(!play)} aria-label={play ? tx('Stop the moving pictures') : tx('Play the moving pictures')} className={round}>{play ? <Pause size={16} /> : <Play size={16} />}</button>
    {n > 8 ? <><button type="button" onClick={() => setAt((at + n - 1) % n)} aria-label={tx('Previous picture')} className={`ml-1 ${round}`}><ChevronLeft size={18} /></button><span className="min-w-14 rounded-full bg-navy/60 px-2 py-1 text-center text-sm font-semibold tabular-nums">{at + 1} / {n}</span><button type="button" onClick={() => setAt((at + 1) % n)} aria-label={tx('Next picture')} className={round}><ChevronRight size={18} /></button></>
      : n > 1 && Array.from({ length: n }, (_, k) => <button key={k} type="button" onClick={() => setAt(k)} aria-current={k === at} aria-label={tx('Picture {0}', k + 1)} className="grid h-10 w-6 place-items-center"><span className={`block h-2 rounded-full transition-all ${k === at ? 'w-5 bg-gold' : 'w-2 bg-white/80'}`} /></button>)}</div>;
}
