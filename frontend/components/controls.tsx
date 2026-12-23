'use client';
import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { Globe, Moon, Sun } from 'lucide-react';
import { LANGS } from '@/lib/i18n';
import { useSite } from './ui';

const save = (k: string, v: string) => { document.cookie = `${k}=${v}; path=/; max-age=31536000; samesite=lax`; };

export function LangSelect() {
  const router = useRouter();
  const { lang } = useSite();
  return (
    <label className="flex items-center gap-1.5 text-white"><Globe size={18} aria-hidden /><span className="sr-only">Language</span>
      <select value={lang} onChange={(e) => { save('cims_lang', e.target.value); router.refresh(); }} className="min-h-9 rounded bg-transparent text-sm font-medium [&>option]:text-black">
        {Object.entries(LANGS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
      </select></label>
  );
}

export function ThemeToggle() {
  const [dark, setDark] = useState(false);
  useEffect(() => setDark(document.documentElement.dataset.theme === 'dark'), []);
  const set = () => { const t = dark ? 'light' : 'dark'; document.documentElement.dataset.theme = t; save('cims_theme', t); setDark(!dark); };
  return (
    <button type="button" role="switch" aria-checked={dark} aria-label="Dark theme" onClick={set} className="flex h-8 w-16 items-center justify-between rounded-full border border-white/50 px-1 text-white">
      <span className={`grid size-6 place-items-center rounded-full ${dark ? '' : 'bg-gold text-navy'}`}><Sun size={15} aria-hidden /></span><span className={`grid size-6 place-items-center rounded-full ${dark ? 'bg-gold text-navy' : ''}`}><Moon size={15} aria-hidden /></span>
    </button>
  );
}
