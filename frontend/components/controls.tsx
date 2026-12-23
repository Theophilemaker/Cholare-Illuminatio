'use client';
import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { Globe, Palette } from 'lucide-react';
import { LANGS } from '@/lib/i18n';
import { THEMES } from '@/lib/themes';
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
