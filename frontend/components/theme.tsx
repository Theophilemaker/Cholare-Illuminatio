'use client';
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { MotionConfig } from 'motion/react';
import { api } from '@/lib/api';
import { COOKIE, htmlData, readLook, standardLook, themeCss, vars, palette, pickTheme, writeLook, type Look, type Theme } from '@/lib/themes';
import { useSite } from './ui';

type Ctx = { look: Look; standard: Look; themes: Theme[]; previewing: boolean; set: (p: Partial<Look>) => void; preview: (p: Partial<Look> | null) => void; reset: () => void; adopt: (l: Look | null, signedIn: boolean) => void };
const ThemeCtx = createContext<Ctx | null>(null);
export const useLook = () => useContext(ThemeCtx)!;

const FLAG = 'cims_in'; // tells the public pages that this browser has a session, so that a choice made there is saved too
const flag = (v?: boolean) => { try { if (v === undefined) return localStorage.getItem(FLAG) === '1'; if (v) localStorage.setItem(FLAG, '1'); else localStorage.removeItem(FLAG); } catch { /* private window */ } return !!v; };

export function ThemeProvider({ start, children }: { start: Look; children: ReactNode }) {
  const { site } = useSite(); const themes = site.themes; const brand = site.identity;
  const [look, setLook] = useState(start); const [previewing, setPreviewing] = useState(false);
  const now = useRef(start); const timer = useRef<ReturnType<typeof setTimeout>>(undefined); const fade = useRef<ReturnType<typeof setTimeout>>(undefined);
  const standard = useMemo(() => standardLook(brand), [brand]);

  /** Changes the page at once, without loading it again. */
  const paint = useCallback((l: Look) => {
    const h = document.documentElement; const style = document.getElementById('cims-theme'); const css = themeCss(themes, l, brand);
    if (style && style.textContent !== css) {
      h.classList.add('theme-fade'); style.textContent = css;
      clearTimeout(fade.current); fade.current = setTimeout(() => h.classList.remove('theme-fade'), 320);
      const t = pickTheme(themes, l.theme, brand.default_theme); if (t) document.querySelector('meta[name="theme-color"]')?.setAttribute('content', palette(t, l.mode === 'dark', brand).primary);
    }
    for (const [k, v] of Object.entries(htmlData(l))) h.setAttribute(k, v);
    h.style.fontSize = `${l.text}%`;
  }, [themes, brand]);
  const keep = useCallback((l: Look) => { now.current = l; setLook(l); setPreviewing(false); paint(l); document.cookie = `${COOKIE}=${writeLook(l)}; path=/; max-age=31536000; samesite=lax`; }, [paint]);

  const set = useCallback((p: Partial<Look>) => { keep({ ...now.current, ...p });
    clearTimeout(timer.current); if (flag()) timer.current = setTimeout(() => { api('/me/look', 'PUT', now.current).catch(() => { /* the copy in this browser stays */ }); }, 400); }, [keep]);
  const preview = useCallback((p: Partial<Look> | null) => { setPreviewing(!!p); paint({ ...now.current, ...p }); }, [paint]);
  const reset = useCallback(() => { keep({ ...standard, sidebar: now.current.sidebar }); clearTimeout(timer.current); if (flag()) api('/me/look', 'DELETE').catch(() => {}); }, [keep, standard]);
  /** After sign-in: the choice in the account goes before the choice of this browser. */
  const adopt = useCallback((l: Look | null, signedIn: boolean) => { flag(signedIn); if (l) { const x = readLook(writeLook(l), standard); if (writeLook(x) !== writeLook(now.current)) keep(x); } }, [keep, standard]);
  useEffect(() => () => paint(now.current), [paint]);

  const value = useMemo(() => ({ look, standard, themes, previewing, set, preview, reset, adopt }), [look, standard, themes, previewing, set, preview, reset, adopt]);
  return <ThemeCtx.Provider value={value}><MotionConfig reducedMotion={look.motion === 'reduced' ? 'always' : 'user'}>{children}</MotionConfig></ThemeCtx.Provider>;
}

/** Colours of one theme for a small picture of it, wherever it stands. */
export const swatch = (t: Theme, dark: boolean, brand: { navy: string; gold: string }) => vars(palette(t, dark, brand), dark) as React.CSSProperties;
