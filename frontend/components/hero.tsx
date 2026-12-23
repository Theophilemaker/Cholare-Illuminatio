'use client';
import { useEffect, useState } from 'react';
import Link from 'next/link';
import { ArrowRight, ChevronLeft, ChevronRight, Pause, Play } from 'lucide-react';
import type { Slide } from '@/lib/types';
import { Pic, useSite, useTx } from './ui';

export function Hero({ slides }: { slides: Slide[] }) { const tx = useTx();
  const { slide_seconds, transition } = useSite().site.home;
  const [i, setI] = useState(0);
  const [play, setPlay] = useState(true);
  const [hold, setHold] = useState(false);
  const n = slides.length;
  useEffect(() => { if (matchMedia('(prefers-reduced-motion: reduce)').matches) setPlay(false); }, []);
  useEffect(() => {
    if (!play || hold || n < 2) return;
    const t = setTimeout(() => setI((i + 1) % n), slide_seconds * 1000);
    return () => clearTimeout(t);
  }, [i, play, hold, n, slide_seconds]);
  if (!n) return null;
  const go = (d: number) => setI((i + d + n) % n);
  return (
    <section aria-roledescription="carousel" aria-label={tx('Welcome')} className={`hero-${transition} relative isolate overflow-hidden bg-navy text-white`} onPointerEnter={(e) => e.pointerType === 'mouse' && setHold(true)} onPointerLeave={() => setHold(false)} onFocus={() => setHold(true)} onBlur={() => setHold(false)}>
      <div className="relative h-[660px] md:h-[clamp(480px,42vw,680px)]">
        {slides.map((s, k) => (
          <div key={s.id} className="slide" data-on={k === i} aria-hidden={k !== i} inert={k !== i} role="group" aria-roledescription="slide" aria-label={tx('{0} of {1}', k + 1, n)}>
            <div className="absolute inset-x-0 top-0 h-[300px] overflow-hidden md:inset-y-0 md:left-[38%] md:h-auto">
              <Pic media={s.image} fallback={s.fallback_image || '/brand/login.webp'} x={s.focal_x} y={s.focal_y} eager={k === 0} sizes="(min-width:768px) 66vw, 100vw" className="hero-photo size-full object-cover" />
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
          </div>))}
        {n > 1 && <div className="absolute inset-x-0 bottom-10 z-10 md:bottom-12"><div className="wrap flex items-center justify-center gap-1 md:justify-end">
          <button type="button" onClick={() => go(-1)} aria-label={tx('Previous picture')} className="grid size-11 place-items-center rounded-full hover:bg-white/20"><ChevronLeft /></button>
          {slides.map((s, k) => <button key={s.id} type="button" onClick={() => setI(k)} aria-label={tx('Picture {0}: {1}', k + 1, s.title)} aria-current={k === i} className="grid h-11 w-8 place-items-center"><span className={`block h-2.5 rounded-full transition-all ${k === i ? 'w-7 bg-gold' : 'w-2.5 bg-white/75'}`} /></button>)}
          <button type="button" onClick={() => go(1)} aria-label={tx('Next picture')} className="grid size-11 place-items-center rounded-full hover:bg-white/20"><ChevronRight /></button>
          <button type="button" onClick={() => setPlay(!play)} aria-label={play ? tx('Stop the moving pictures') : tx('Play the moving pictures')} className="grid size-11 place-items-center rounded-full hover:bg-white/20">{play ? <Pause size={19} /> : <Play size={19} />}</button>
        </div></div>}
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
