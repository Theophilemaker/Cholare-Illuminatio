'use client';
import { useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import { ArrowRight, Pause, Play } from 'lucide-react';
import { useSite, useTx } from './ui';
import { useCalm } from './motion';

/** The short film plays again and again without sound, but only while it is on the screen. Everybody can stop it. */
export function Film() {
  const tx = useTx(); const f = useSite().site.film; const calm = useCalm(); const box = useRef<HTMLElement>(null); const v = useRef<HTMLVideoElement>(null);
  const [near, setNear] = useState(false); const [seen, setSeen] = useState(false); const [wish, setWish] = useState<boolean | null>(null); const [src, setSrc] = useState(''); const [bad, setBad] = useState(false); const play = wish ?? !calm;
  useEffect(() => { const o = new IntersectionObserver(([e]) => setNear((n) => n || e.isIntersecting), { rootMargin: '500px' }); const s = new IntersectionObserver(([e]) => setSeen(e.isIntersecting), { threshold: .15 }); o.observe(box.current!); s.observe(box.current!); return () => { o.disconnect(); s.disconnect(); }; }, []);
  // The whole small file is loaded once, because some phones do not play a film that comes without parts.
  useEffect(() => { if (!near || !f.film_id) return; let url = ''; let off = false; fetch(`/api/film/${f.film_id}`).then((r) => { if (!r.ok) throw new Error(); return r.blob(); }).then((b) => { if (off) return; url = URL.createObjectURL(b); setSrc(url); }).catch(() => setBad(true)); return () => { off = true; if (url) URL.revokeObjectURL(url); }; }, [near, f.film_id]);
  useEffect(() => { const x = v.current; if (!x || !src) return; if (play && seen) x.play().catch(() => {}); else x.pause(); }, [play, seen, src]);
  if (bad) return null; const y = f.youtube_id;
  return <section ref={box} aria-label={f.title || tx('Short film')} className="relative isolate mb-14 overflow-hidden bg-navy text-white md:min-h-[clamp(26rem,46vw,42rem)]">
    <div className="film-box relative aspect-video overflow-hidden md:absolute md:inset-0 md:aspect-auto">
      {f.film_id ? src && <video ref={v} src={src} muted loop playsInline preload="auto" aria-hidden tabIndex={-1} className="size-full object-cover" /> : near && (play ? <iframe title={f.title || tx('Short film')} tabIndex={-1} aria-hidden src={`https://www.youtube-nocookie.com/embed/${y}?autoplay=1&mute=1&loop=1&playlist=${y}&controls=0&playsinline=1&rel=0&disablekb=1&iv_load_policy=3`} allow="autoplay; encrypted-media" referrerPolicy="strict-origin-when-cross-origin" className="film-tube" /> : <img src={`https://i.ytimg.com/vi/${y}/hqdefault.jpg`} alt="" className="size-full object-cover" />)}
    </div>
    {(f.title || f.text) && <div className="relative flex flex-col justify-center border-b-[6px] border-gold p-6 md:min-h-[clamp(26rem,46vw,42rem)] md:w-[min(32rem,42%)] md:bg-navy/85 md:p-10">
      {f.title && <h2 className="font-sans text-[clamp(1.8rem,3.1vw,3rem)] font-extrabold uppercase leading-[1.12] text-white [overflow-wrap:anywhere]">{f.title}</h2>}
      {f.subtitle && <p className="mt-3 text-[clamp(1.15rem,1.7vw,1.6rem)] leading-snug text-gold">{f.subtitle}</p>}
      {f.text && <p className="mt-5 text-lg leading-relaxed">{f.text}</p>}
      {f.primary_label && f.primary_url && <Link href={f.primary_url} className="btn-gold mt-6 self-start">{f.primary_label}<ArrowRight size={18} aria-hidden /></Link>}</div>}
    <button type="button" onClick={() => setWish(!play)} aria-label={play ? tx('Stop the film') : tx('Play the film')} className="absolute right-4 top-4 z-10 grid size-11 place-items-center rounded-full bg-navy/70 hover:bg-navy md:bottom-5 md:right-6 md:top-auto">{play ? <Pause size={18} /> : <Play size={18} />}</button>
  </section>;
}
