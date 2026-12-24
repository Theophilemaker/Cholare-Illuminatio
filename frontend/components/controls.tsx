'use client';
import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { Globe, Palette } from 'lucide-react';
import { LANGS } from '@/lib/i18n';
import { SIZES, THEMES } from '@/lib/themes';
import { useSite, useTx } from './ui';

const save = (k: string, v: string) => { document.cookie = `${k}=${v}; path=/; max-age=31536000; samesite=lax`; };

export function LangSelect() { const tx = useTx();
  const router = useRouter();
  const { lang } = useSite();
  return (
    <label className="flex items-center gap-1.5 text-white"><Globe size={18} aria-hidden /><span className="sr-only">{tx('Language')}</span>
      <select value={lang} onChange={(e) => { save('cims_lang', e.target.value); router.refresh(); }} className="min-h-9 rounded bg-transparent text-sm font-medium [&>option]:text-black">
        {Object.entries(LANGS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
      </select></label>
  );
}

export function ThemeSelect() {
  const { site } = useSite();
  const tx = useTx();
  const [theme, setTheme] = useState<string>(site.identity.default_theme);
  useEffect(() => setTheme(document.documentElement.dataset.theme ?? 'light'), []);
  const pick = (t: string) => { document.documentElement.dataset.theme = t; save('cims_theme', t); setTheme(t); };
  return (
    <label className="flex items-center gap-1.5 text-white"><Palette size={18} aria-hidden /><span className="sr-only">{tx('Colours')}</span>
      <select value={theme} onChange={(e) => pick(e.target.value)} className="min-h-9 max-w-32 rounded bg-transparent text-sm font-medium [&>option]:text-black">
        {THEMES.map(([k, l]) => <option key={k} value={k}>{tx(l)}</option>)}
      </select></label>
  );
}

/** Smaller and larger text for the whole of CIMS. The choice stays in this browser. */
export function TextSize({ dark = true }: { dark?: boolean }) {
  const tx = useTx(); const [size, setSize] = useState(100); const [said, setSaid] = useState('');
  useEffect(() => setSize(Number(document.documentElement.dataset.text) || 100), []);
  const go = (step: number) => { const i = Math.min(SIZES.length - 1, Math.max(0, SIZES.indexOf(size as (typeof SIZES)[number]) + step)); const s = step ? SIZES[i] : 100; const h = document.documentElement;
    h.style.fontSize = `${s}%`; h.dataset.text = String(s); h.dataset.size = s > 100 ? 'big' : 'normal'; save('cims_text', String(s)); setSize(s); setSaid(tx('Text size {0}%', s)); };
  const b = `grid h-9 min-w-9 place-items-center rounded px-1.5 font-semibold disabled:opacity-50 ${dark ? 'text-white hover:bg-white/15' : 'text-ink hover:bg-tint'}`;
  return <span role="group" aria-label={tx('Text size')} className="flex items-center"><button type="button" className={`${b} text-xs`} disabled={size === SIZES[0]} onClick={() => go(-1)} aria-label={tx('Smaller text')} title={tx('Smaller text')}>A−</button><button type="button" className={`${b} text-sm`} onClick={() => go(0)} aria-label={tx('Normal text size')} title={tx('Normal text size')}>A</button><button type="button" className={`${b} text-lg`} disabled={size === SIZES[SIZES.length - 1]} onClick={() => go(1)} aria-label={tx('Larger text')} title={tx('Larger text')}>A+</button><span aria-live="polite" className="sr-only">{said}</span></span>;
}
