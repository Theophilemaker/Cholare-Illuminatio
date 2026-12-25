'use client';
import { useState } from 'react';
import Link from 'next/link';
import { ArrowRight } from 'lucide-react';
import type { Slide } from '@/lib/types';
import { Layers, Turns, useTurns, type Shot } from './pictures';
import { useSite, useTx } from './ui';

/** The words stay. Only the pictures behind them change. */
export function Hero({ slide: s }: { slide: Slide }) { const tx = useTx();
  const { slide_seconds, transition } = useSite().site.home; const [hold, setHold] = useState(false); const fallback = s.fallback_image || '/brand/login.webp';
  const pics: Shot[] = s.images.length ? s.images : [fallback, '/brand/hero-cross.webp', '/brand/register.webp']; const turns = useTurns(pics.length, slide_seconds, hold);
  return (
    <section aria-label={tx('Welcome')} className="relative isolate overflow-hidden bg-navy text-white">
      <div className="relative h-[660px] md:h-[clamp(480px,42vw,680px)]">
        <div className="absolute inset-x-0 top-0 h-[300px] overflow-hidden md:inset-y-0 md:left-[38%] md:h-auto">
          <div className="hero-mask absolute inset-0 overflow-hidden"><Layers images={pics} fallback={fallback} at={turns.at} asked={turns.asked} play={turns.play && !hold} seconds={slide_seconds} effect={transition} x={s.focal_x} y={s.focal_y} eager sizes="(min-width:768px) 66vw, 100vw" /></div>
          <div className="absolute inset-0 hidden md:block" style={{ background: `linear-gradient(to right, color-mix(in srgb, var(--navy) ${s.overlay}%, transparent), transparent 55%)` }} />
        </div>
        <div className="wrap relative flex h-full items-end pb-28 md:items-center md:pb-10">
          <div className="w-full text-center md:w-[46%] md:text-left">
            {s.eyebrow && <p className="font-serif text-2xl md:text-[clamp(1.6rem,2.6vw,2.6rem)] md:leading-tight">{s.eyebrow}</p>}
            <h1 className="font-serif text-[clamp(2.4rem,4.7vw,4.6rem)] leading-[1.04] text-gold">{s.title}</h1>
            {s.subtitle && <p className="mt-2 font-serif text-xl italic md:text-[clamp(1.2rem,1.9vw,1.9rem)]">{s.subtitle}</p>}
            {s.caption && <p className="mx-auto mt-4 max-w-[46ch] text-base leading-relaxed text-white/95 md:mx-0 md:text-lg">{s.caption}</p>}
            <div className="mt-6 flex flex-wrap justify-center gap-3 md:justify-start">
              {s.primary_label && <Link href={s.primary_url || '/'} className="btn-gold">{s.primary_label}<ArrowRight size={18} aria-hidden /></Link>}
              {s.secondary_label && <Link href={s.secondary_url || '/'} className="btn-line">{s.secondary_label}</Link>}
            </div>
          </div>
        </div>
        <div className="absolute inset-x-0 bottom-10 z-10 md:bottom-12" onFocus={(e) => setHold(e.target.matches(':focus-visible'))} onBlur={() => setHold(false)}><div className="wrap flex justify-center md:justify-end"><Turns n={pics.length} {...turns} /></div></div>
      </div>
      <Ribbon />
    </section>
  );
}

/** The gold wave from the approved design. */
export function Ribbon({ fill = 'var(--page)' }: { fill?: string }) {
  return (
    <svg viewBox="0 0 1440 70" preserveAspectRatio="none" aria-hidden className="pointer-events-none absolute inset-x-0 -bottom-px h-9 w-full md:h-14">
      <path d="M0 22C250 66 470 62 760 46S1230 18 1440 8V70H0Z" fill="var(--gold)" /><path d="M0 34C260 74 480 66 770 52S1240 30 1440 22V70H0Z" fill={fill} />
    </svg>
  );
}
