'use client';
import Link from 'next/link';
import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { Globe, Moon, Palette, Settings2, Sun, SunMoon } from 'lucide-react';
import { LANGS } from '@/lib/i18n';
import { MODES, SIZES, type Mode } from '@/lib/themes';
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuRadioGroup, DropdownMenuRadioItem, DropdownMenuSeparator, DropdownMenuTrigger } from './shadcn/dropdown-menu';
import { swatch, useLook } from './theme';
import { useSite, useTx } from './ui';

export function LangSelect() { const tx = useTx();
  const router = useRouter();
  const { lang } = useSite();
  return (
    <label className="flex items-center gap-1.5 text-white"><Globe size={18} aria-hidden /><span className="sr-only">{tx('Language')}</span>
      <select value={lang} onChange={(e) => { document.cookie = `cims_lang=${e.target.value}; path=/; max-age=31536000; samesite=lax`; router.refresh(); }} className="min-h-9 rounded bg-transparent text-sm font-medium [&>option]:text-black">
        {Object.entries(LANGS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
      </select></label>
  );
}

/** Two dots that show the colours of a theme. */
export const Dots = ({ style }: { style: React.CSSProperties }) => <span aria-hidden className="flex shrink-0 -space-x-1.5" style={style}><span className="size-5 rounded-full border border-line bg-navy" /><span className="size-5 rounded-full border border-line bg-gold" /></span>;

/** Quick choice of colours in the top line. Everything else is on the page Appearance. */
export function ThemeSelect({ more }: { more?: boolean }) {
  const { site } = useSite(); const tx = useTx(); const { look, themes, set } = useLook();
  const ICON: Record<Mode, typeof Sun> = { light: Sun, dark: Moon, system: SunMoon };
  return <DropdownMenu><DropdownMenuTrigger aria-label={tx('Colours')} title={tx('Colours')} className="grid size-9 place-items-center rounded-lg text-white transition-colors hover:bg-white/15 data-[state=open]:bg-white/15"><Palette size={19} /></DropdownMenuTrigger>
    <DropdownMenuContent align="end" className="w-[min(19rem,92vw)]">
      <DropdownMenuLabel>{tx('Brightness')}</DropdownMenuLabel><DropdownMenuRadioGroup value={look.mode} onValueChange={(m) => set({ mode: m as Mode })}>{MODES.map(([k, l]) => { const I = ICON[k]; return <DropdownMenuRadioItem key={k} value={k} onSelect={(e) => e.preventDefault()}><I size={17} aria-hidden />{tx(l)}</DropdownMenuRadioItem>; })}</DropdownMenuRadioGroup>
      <DropdownMenuSeparator /><DropdownMenuLabel>{tx('Theme')}</DropdownMenuLabel><DropdownMenuRadioGroup value={look.theme} onValueChange={(t) => set({ theme: t })}>{themes.map((t) => <DropdownMenuRadioItem key={t.code} value={t.code} onSelect={(e) => e.preventDefault()}><Dots style={swatch(t, false, site.identity)} />{tx(t.name)}</DropdownMenuRadioItem>)}</DropdownMenuRadioGroup>
      {more && <><DropdownMenuSeparator /><DropdownMenuItem asChild><Link href="/dashboard/appearance"><Settings2 size={17} aria-hidden />{tx('Appearance and themes')}</Link></DropdownMenuItem></>}</DropdownMenuContent></DropdownMenu>;
}

/** Smaller and larger text for the whole of CIMS. */
export function TextSize({ dark = true }: { dark?: boolean }) {
  const tx = useTx(); const { look, set } = useLook(); const [said, setSaid] = useState(''); const size = look.text;
  const go = (step: number) => { const i = Math.min(SIZES.length - 1, Math.max(0, SIZES.indexOf(size as (typeof SIZES)[number]) + step)); const s = step ? SIZES[i] : 100; set({ text: s }); setSaid(tx('Text size {0}%', s)); };
  const b = `grid h-9 min-w-9 place-items-center rounded px-1.5 font-semibold disabled:opacity-50 ${dark ? 'text-white hover:bg-white/15' : 'text-ink hover:bg-tint'}`;
  return <span role="group" aria-label={tx('Text size')} className="flex items-center"><button type="button" className={`${b} text-xs`} disabled={size === SIZES[0]} onClick={() => go(-1)} aria-label={tx('Smaller text')} title={tx('Smaller text')}>A−</button><button type="button" className={`${b} text-sm`} onClick={() => go(0)} aria-label={tx('Normal text size')} title={tx('Normal text size')}>A</button><button type="button" className={`${b} text-lg`} disabled={size === SIZES[SIZES.length - 1]} onClick={() => go(1)} aria-label={tx('Larger text')} title={tx('Larger text')}>A+</button><span aria-live="polite" className="sr-only">{said}</span></span>;
}
