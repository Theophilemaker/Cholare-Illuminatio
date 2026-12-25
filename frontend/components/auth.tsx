'use client';
import Link from 'next/link';
import { useEffect, useState, type ReactNode } from 'react';
import { Music } from 'lucide-react';
import { api } from '@/lib/api';
import type { Effect, Media } from '@/lib/types';
import { Access } from './access';
import { LangSelect, ThemeSelect } from './controls';
import { all, Layers, Turns, useTurns, type Shot } from './pictures';
import { Logo, useSite, useT, useTx } from './ui';

/** The photo fills the page, and the form stays compact, as on the approved pictures. */
export function AuthShell({ look, fallback, left, children, wide }: { look: { image: Media | null; images: Media[]; seconds: number; effect: Effect; focal_x: number; focal_y: number; overlay: number }; fallback: string; left?: ReactNode; children: ReactNode; wide?: boolean }) { const tx = useTx();
  const { site } = useSite(); const own = look.image || look.images.length > 0;
  // Own pictures when the Admin chose some. Otherwise the banner pictures and the built-in ones take turns, and each page starts with another one.
  const pics: Shot[] = own ? all(look.image, look.images) : wide ? [fallback, ...(site.banner_pictures ?? []), '/brand/hero-cross.webp', '/brand/login.webp'] : [...(site.banner_pictures ?? []), fallback, '/brand/hero-cross.webp', '/brand/register.webp']; const n = pics.length; const turns = useTurns(n, look.seconds);
  return (
    <div className="relative isolate flex min-h-dvh flex-col overflow-hidden bg-navy text-white">
      <div className={`absolute inset-x-0 top-0 -z-10 h-[22rem] ${wide ? 'lg:right-[28%] lg:top-[9%] lg:h-[60%]' : 'lg:right-[22%] lg:top-[11%] lg:h-[89%]'}`}>
        <Layers images={pics} fallback={fallback} at={turns.at} asked={turns.asked} play={turns.play} seconds={look.seconds} effect={look.effect} eager x={look.focal_x} y={look.focal_y} sizes="(min-width:1024px) 86vw, 100vw" />
        <div className="absolute inset-0 lg:hidden" style={{ background: `linear-gradient(to bottom, color-mix(in srgb, var(--navy) 88%, transparent), color-mix(in srgb, var(--navy) 45%, transparent) 55%, var(--navy))` }} />
        <div className="absolute inset-0 hidden lg:block" style={{ background: `linear-gradient(to bottom, var(--navy), transparent 20%), linear-gradient(to top, var(--navy) ${wide ? '3%' : '5%'}, color-mix(in srgb, var(--navy) 55%, transparent) ${wide ? '22%' : '24%'}, transparent ${wide ? '44%' : '46%'}), linear-gradient(to left, var(--navy), transparent 30%), linear-gradient(105deg, color-mix(in srgb, var(--navy) 94%, transparent) 12%, color-mix(in srgb, var(--navy) 62%, transparent) 34%, transparent 56%), color-mix(in srgb, var(--navy) ${Math.round(look.overlay / 5)}%, transparent)` }} />
      </div>
      <div className="wrap flex flex-wrap items-center justify-end gap-x-4 gap-y-1 pt-3"><div className="mr-auto"><Turns n={n} {...turns} /></div><LangSelect /><ThemeSelect /><Access /></div>
      <div className={`wrap grid flex-1 items-center gap-6 pb-24 pt-1 ${wide ? 'lg:grid-cols-[1fr_minmax(0,41rem)]' : 'lg:grid-cols-[1fr_minmax(0,34rem)]'}`}>
        <div className="flex flex-col justify-between gap-6 lg:self-stretch lg:pb-3"><Link href="/" aria-label={tx('{0}, homepage', site.identity.name)} className="self-center lg:self-start"><Logo onDark big /></Link><div className="hidden lg:block">{left}</div></div>
        <main className="mx-auto w-full max-w-[41rem] rounded-2xl border-t-4 border-gold bg-card p-5 text-ink shadow-[0_24px_60px_rgb(3_10_26/.45)] sm:px-8 sm:py-6">{children}</main>
      </div>
      <div className="absolute inset-x-0 bottom-0"><svg viewBox="0 0 1440 90" preserveAspectRatio="none" aria-hidden className="block h-9 w-full"><path d="M0 40C260-10 470 60 760 62S1240 40 1440 4V90H0Z" fill="var(--gold)" /><path d="M0 56C260 8 480 72 770 74S1240 54 1440 20V90H0Z" fill="var(--navy)" /></svg>
        <div className="bg-navy"><div className="wrap flex flex-wrap justify-between gap-x-6 pb-3 text-sm"><span>{tx('CIMS –')}{' '}{site.identity.name} {tx('Management System')}</span><span className="font-serif italic">{site.identity.phrase}</span></div></div></div>
    </div>
  );
}
export const AuthTitle = ({ title, sub }: { title: string; sub?: string }) => <div className="mb-4 text-center"><h1 className="font-sans text-[1.7rem] font-bold leading-tight tracking-tight">{title}</h1>{sub && <p className="mt-0.5">{sub}</p>}<div aria-hidden className="mt-2.5 flex items-center gap-4 text-gold"><span className="h-px flex-1 bg-gold" /><Music size={20} /><span className="h-px flex-1 bg-gold" /></div></div>;

export function SocialButtons() { const tx = useTx();
  const t = useT();
  const [p, setP] = useState<{ google: boolean; microsoft: boolean } | null>(null);
  useEffect(() => { api('/auth/providers').then(setP).catch(() => {}); }, []);
  const list = (['google', 'microsoft'] as const); const b = 'btn-soft min-w-0 rounded-lg px-2 text-[.9375rem]';
  return <div className="mt-4"><div className="mb-3 flex items-center gap-4 text-sm text-muted"><span className="h-px flex-1 bg-line" />{t('orWith')}<span className="h-px flex-1 bg-line" /></div>
    <div className="grid gap-3 sm:grid-cols-2">{list.map((k) => { const name = k === 'google' ? 'Google' : 'Microsoft'; const inner = <><img src={`/brand/${k}.png`} alt="" width={22} height={22} className="rounded-sm bg-white" /><span>{tx('Continue with')}{' '}{name}</span></>;
      return p?.[k] ? <a key={k} href={`/api/auth/oauth/${k}/start`} className={b}>{inner}</a> : <button key={k} type="button" disabled className={b} title={tx('{0} sign-in is not set up yet', name)}>{inner}</button>; })}</div>
    {p && !(p.google && p.microsoft) && <p className="mt-1.5 text-center text-sm text-muted">{!p.google && !p.microsoft ? tx('Google and Microsoft sign-in are not active yet.') : tx('{0} sign-in is not active yet.', p.google ? 'Microsoft' : 'Google')}</p>}</div>;
}
