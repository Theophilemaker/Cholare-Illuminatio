'use client';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { Globe, Moon, Palette, Settings2, Sun, SunMoon } from 'lucide-react';
import { LANGS } from '@/lib/i18n';
import { MODES, type Mode } from '@/lib/themes';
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
