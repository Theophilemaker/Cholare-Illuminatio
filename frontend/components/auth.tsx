'use client';
import Link from 'next/link';
import { useEffect, useState, type ReactNode } from 'react';
import { Music } from 'lucide-react';
import { api } from '@/lib/api';
import type { Media } from '@/lib/types';
import { LangSelect, ThemeSelect } from './controls';
import { Logo, Pic, useSite, useT, useTx } from './ui';

export function AuthShell({ look, fallback, left, children, wide, photo = 'lg:top-[14%] lg:h-[86%]' }: { photo?: string; look: { image: Media | null; focal_x: number; focal_y: number; overlay: number }; fallback: string; left?: ReactNode; children: ReactNode; wide?: boolean }) { const tx = useTx();
  const { site } = useSite();
  return (
    <div className="relative isolate flex min-h-dvh flex-col bg-navy text-white">
      <div className={`absolute inset-x-0 top-0 -z-10 h-[420px] overflow-hidden lg:right-auto lg:w-[66%] ${photo}`}>
        <Pic media={look.image} fallback={fallback} alt="" eager x={look.focal_x} y={look.focal_y} sizes="(min-width:1024px) 66vw, 100vw" className="size-full object-cover" />
        <div className="absolute inset-0" style={{ background: `linear-gradient(to bottom, var(--navy), transparent 26%, transparent 62%, var(--navy)), linear-gradient(to left, var(--navy), transparent 30%), color-mix(in srgb, var(--navy) ${Math.round(look.overlay / 2)}%, transparent)` }} />
      </div>
      <div className="wrap flex items-center justify-end gap-4 pt-4"><LangSelect /><ThemeSelect /></div>
      <div className="wrap grid flex-1 items-center gap-8 pb-28 pt-2 lg:grid-cols-[1fr_minmax(0,40rem)]">
        <div className="flex flex-col justify-between gap-8 lg:self-stretch lg:py-4"><Link href="/" aria-label={tx('{0}, homepage', site.identity.name)} className="self-center lg:self-start"><Logo onDark big /></Link><div className="hidden lg:block">{left}</div></div>
        <main className={`mx-auto w-full rounded-2xl bg-card p-6 text-ink sm:p-10 ${wide ? 'max-w-2xl' : 'max-w-xl'}`}>{children}</main>
      </div>
      <div className="absolute inset-x-0 bottom-0"><svg viewBox="0 0 1440 90" preserveAspectRatio="none" aria-hidden className="block h-12 w-full"><path d="M0 40C260-10 470 60 760 62S1240 40 1440 4V90H0Z" fill="var(--gold)" /><path d="M0 56C260 8 480 72 770 74S1240 54 1440 20V90H0Z" fill="var(--navy)" /></svg>
        <div className="bg-navy"><div className="wrap flex flex-wrap justify-between gap-x-6 pb-4 text-sm"><span>{tx('CIMS –')}{' '}{site.identity.name} {tx('Management System')}</span><span className="font-serif italic">{site.identity.phrase}</span></div></div></div>
    </div>
  );
}
export const AuthTitle = ({ title, sub }: { title: string; sub?: string }) => <div className="mb-6 text-center"><h1 className="font-sans text-3xl font-bold tracking-tight">{title}</h1>{sub && <p className="mt-1.5 text-lg">{sub}</p>}<div aria-hidden className="mt-4 flex items-center gap-4 text-gold"><span className="h-px flex-1 bg-gold" /><Music size={24} /><span className="h-px flex-1 bg-gold" /></div></div>;

export function SocialButtons() { const tx = useTx();
  const t = useT();
  const [p, setP] = useState<{ google: boolean; microsoft: boolean } | null>(null);
  useEffect(() => { api('/auth/providers').then(setP).catch(() => {}); }, []);
  if (!p) return null;
  const list = (['google', 'microsoft'] as const);
  return <div className="mt-6"><div className="mb-4 flex items-center gap-4 text-sm text-muted"><span className="h-px flex-1 bg-line" />{t('orWith')}<span className="h-px flex-1 bg-line" /></div>
    <div className="grid gap-3 sm:grid-cols-2">{list.map((k) => { const name = k === 'google' ? 'Google' : 'Microsoft'; const inner = <><img src={`/brand/${k}.png`} alt="" width={24} height={24} className="rounded-sm bg-white" />{tx('Continue with')}{' '}{name}</>;
      return p[k] ? <a key={k} href={`/api/auth/oauth/${k}/start`} className="btn-soft whitespace-nowrap rounded-lg px-2 text-[15px]">{inner}</a> : <button key={k} type="button" disabled className="btn-soft whitespace-nowrap rounded-lg px-2 text-[15px]" title={tx('{0} sign-in is not set up yet', name)}>{inner}</button>; })}</div>
    {!(p.google && p.microsoft) && <p className="mt-2 text-center text-sm text-muted">{!p.google && !p.microsoft ? tx('Google and Microsoft sign-in are not active yet.') : tx('{0} sign-in is not active yet.', p.google ? 'Microsoft' : 'Google')}</p>}</div>;
}
