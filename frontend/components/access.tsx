'use client';
import { useEffect, useRef, useState, type ReactNode } from 'react';
import { Accessibility, Contrast, Droplet, Link2, Minus, Moon, MousePointer2, Pause, Plus, RotateCcw, Rows3, Sun, SunMoon, Type, UnfoldHorizontal, Volume2, VolumeX, X } from 'lucide-react';
import { MODES, SIZES, type Look, type Mode } from '@/lib/themes';
import { useLook } from './theme';
import { useSite, useTx } from './ui';

type Key = 'contrast' | 'motion' | 'font' | 'gap' | 'links' | 'cursor' | 'guide' | 'colour';
const ROWS: [Key, string, string, string, typeof Sun][] = [
  ['motion', 'reduced', 'Stop all movement', 'Pictures, menus and numbers stand still.', Pause],
  ['contrast', 'high', 'High contrast', 'White and yellow on black.', Contrast],
  ['font', 'readable', 'Simple letters', 'Wide letters that are easy to tell apart.', Type],
  ['gap', 'wide', 'More space in the text', 'Between lines, words and letters.', UnfoldHorizontal],
  ['links', 'marked', 'Mark links and buttons', 'A line around everything that you can press.', Link2],
  ['cursor', 'large', 'Large pointer', 'For the mouse on a computer.', MousePointer2],
  ['guide', 'on', 'Reading line', 'A band follows the mouse, the finger or the keyboard.', Rows3],
  ['colour', 'grey', 'Without colours', 'Everything in shades of grey.', Droplet]];
const OFF: Record<Key, string> = { contrast: 'normal', motion: 'full', font: 'normal', gap: 'normal', links: 'normal', cursor: 'normal', guide: 'off', colour: 'normal' };

/** One icon for everything that makes CIMS easier to see, read and use. It changes the page at once and is kept for the next visit. */
export function Access({ dark = true }: { dark?: boolean }) {
  const tx = useTx(); const { look, set } = useLook(); const ref = useRef<HTMLDialogElement>(null); const [open, setOpen] = useState(false); const [said, setSaid] = useState('');
  useEffect(() => { const d = ref.current; if (open && d && !d.open) d.showModal(); }, [open]);
  const on = ROWS.filter(([k, v]) => look[k] === v).length + (look.text !== 100 ? 1 : 0); const at = Math.max(0, SIZES.indexOf(look.text as (typeof SIZES)[number]));
  const size = (i: number) => { set({ text: SIZES[i] }); setSaid(tx('Text size {0}%', SIZES[i])); };
  const Head = ({ children }: { children: ReactNode }) => <h3 className="mb-2 font-sans font-semibold">{children}</h3>; const ICON: Record<Mode, typeof Sun> = { light: Sun, dark: Moon, system: SunMoon };
  return <><button type="button" data-access onClick={() => setOpen(true)} aria-haspopup="dialog" aria-label={on ? tx('Accessibility, {0} changed', on) : tx('Accessibility')} title={tx('Accessibility')} className={`relative grid size-11 place-items-center rounded-full transition-colors ${dark ? 'text-white hover:bg-white/15' : 'text-heading hover:bg-tint'}`}><Accessibility size={25} aria-hidden />{on > 0 && <span aria-hidden className="absolute right-0 top-0 grid size-4.5 place-items-center rounded-full bg-gold text-[.6875rem] font-bold text-navy">{on}</span>}</button>
    {open && <dialog ref={ref} aria-labelledby="access-title" onClose={() => setOpen(false)} onClick={(e) => e.target === ref.current && ref.current?.close()} className="from-right lighter m-0 ml-auto h-dvh max-h-none w-[min(24rem,94vw)] max-w-none overflow-y-auto whitespace-normal border-l border-line bg-page p-0 text-left text-base font-normal text-ink">
      <div className="sticky top-0 z-10 flex items-center justify-between gap-3 bg-navy py-3 pl-5 pr-3 text-white"><h2 id="access-title" className="flex min-w-0 items-center gap-3 text-xl text-white"><Accessibility size={26} className="shrink-0 text-gold" aria-hidden />{tx('Accessibility')}</h2><button type="button" onClick={() => ref.current?.close()} aria-label={tx('Close')} className="grid size-11 shrink-0 place-items-center rounded-full hover:bg-white/15"><X size={21} /></button></div>
      <div className="space-y-6 p-5"><section><Head>{tx('Size of the content')}</Head><div className="card flex items-center gap-2 p-2"><button type="button" className="grid size-12 shrink-0 place-items-center rounded-xl bg-tint hover:bg-line" disabled={at === 0} onClick={() => size(at - 1)} aria-label={tx('Smaller text')}><Minus size={22} /></button><div className="min-w-0 flex-1 text-center"><p className="text-2xl font-bold tabular-nums">{look.text}%</p><div aria-hidden className="mt-1 flex justify-center gap-1.5">{SIZES.map((s, i) => <span key={s} className={`h-1.5 w-5 rounded-full ${i <= at ? 'bg-link' : 'bg-line'}`} />)}</div></div><button type="button" className="grid size-12 shrink-0 place-items-center rounded-xl bg-tint hover:bg-line" disabled={at === SIZES.length - 1} onClick={() => size(at + 1)} aria-label={tx('Larger text')}><Plus size={22} /></button></div><span aria-live="polite" className="sr-only">{said}</span></section>
        <section><Head>{tx('Brightness')}</Head><div role="group" aria-label={tx('Brightness')} className="grid grid-cols-3 gap-2 big:grid-cols-1">{MODES.map(([k, l]) => { const I = ICON[k]; return <button key={k} type="button" aria-pressed={look.mode === k} onClick={() => set({ mode: k })} className={`flex min-h-18 flex-col items-center justify-center gap-1 rounded-xl border p-2 text-center text-sm font-semibold big:min-h-12 big:flex-row big:gap-3 ${look.mode === k ? 'border-link bg-navy text-white' : 'border-line bg-card hover:bg-tint'}`}><I size={20} aria-hidden />{tx(l)}</button>; })}</div></section>
        <section><Head>{tx('Help for eyes and hands')}</Head><ul className="card divide-y divide-line">{ROWS.map(([k, v, name, about, I]) => { const yes = look[k] === v; return <li key={k}><button type="button" role="switch" aria-checked={yes} aria-labelledby={`acc-${k}`} aria-describedby={`acc-${k}-d`} onClick={() => set({ [k]: yes ? OFF[k] : v } as Partial<Look>)} className="flex w-full items-center gap-3 px-3 py-3 text-left hover:bg-tint"><span className={`grid size-10 shrink-0 place-items-center rounded-lg big:max-sm:hidden ${yes ? 'bg-navy text-gold' : 'bg-tint text-muted'}`}><I size={20} aria-hidden /></span><span className="min-w-0 flex-1"><span id={`acc-${k}`} className="block font-semibold">{tx(name)}</span><span id={`acc-${k}-d`} className="block text-sm text-muted">{tx(about)}</span></span><span aria-hidden className={`relative h-6.5 w-11 shrink-0 rounded-full border-2 ${yes ? 'border-good bg-good' : 'border-muted bg-card'}`}><span className={`absolute top-1/2 size-4 -translate-y-1/2 rounded-full ${yes ? 'right-0.5 bg-card' : 'left-0.5 bg-muted'}`} /></span></button></li>; })}</ul></section>
        <ReadAloud close={() => ref.current?.close()} />
        <button type="button" className="btn-soft w-full" disabled={!on && look.mode === 'light'} onClick={() => { set({ ...OFF, text: 100, mode: 'light' } as Partial<Look>); setSaid(tx('Everything is back to normal.')); }}><RotateCcw size={18} aria-hidden />{tx('Back to normal')}</button></div></dialog>}</>;
}

/** Uses the voices of the phone or computer. Nothing is sent anywhere. */
function ReadAloud({ close }: { close: () => void }) {
  const tx = useTx(); const { lang } = useSite(); const [msg, setMsg] = useState(''); const [talks, setTalks] = useState(false);
  useEffect(() => { setTalks(typeof speechSynthesis !== 'undefined' && speechSynthesis.speaking); if (typeof speechSynthesis !== 'undefined') speechSynthesis.getVoices(); }, []);
  const go = () => {
    if (typeof speechSynthesis === 'undefined') { setMsg('This browser cannot read aloud.'); return; }
    if (talks) { speechSynthesis.cancel(); setTalks(false); return; }
    const voice = speechSynthesis.getVoices().find((v) => v.lang.toLowerCase().startsWith(lang)); if (!voice) { setMsg('This device has no voice for this language. Choose another language, or add a voice in the settings of the device.'); return; }
    const text = (document.querySelector('main') as HTMLElement | null)?.innerText.trim() ?? ''; if (!text) return;
    // Long texts stop in some browsers, so they are read in small parts.
    for (const part of text.match(/[^.!?\n]+[.!?\n]*/g) ?? []) { if (!part.trim()) continue; const u = new SpeechSynthesisUtterance(part.trim()); u.voice = voice; u.lang = voice.lang; u.rate = .95; speechSynthesis.speak(u); } close();
  };
  return <section><button type="button" onClick={go} className="btn-gold w-full">{talks ? <VolumeX size={20} aria-hidden /> : <Volume2 size={20} aria-hidden />}{talks ? tx('Stop reading') : tx('Read this page aloud')}</button>{msg && <p role="status" className="mt-2 text-[.9375rem] font-medium">{tx(msg)}</p>}</section>;
}

export function ReadingLine() {
  const { look } = useLook(); const ref = useRef<HTMLDivElement>(null); const on = look.guide === 'on';
  useEffect(() => { if (!on) return; const go = (y: number) => { if (ref.current) ref.current.style.transform = `translateY(${Math.round(y)}px)`; };
    const move = (e: PointerEvent) => go(e.clientY); const focus = (e: FocusEvent) => { const r = (e.target as HTMLElement).getBoundingClientRect?.(); if (r) go(r.top + r.height / 2); }; go(innerHeight / 3);
    addEventListener('pointermove', move); addEventListener('focusin', focus); return () => { removeEventListener('pointermove', move); removeEventListener('focusin', focus); }; }, [on]);
  return on ? <div ref={ref} aria-hidden className="no-print pointer-events-none fixed inset-x-0 top-0 z-[90] -mt-6 h-12 border-y-[3px] border-[#d9480f] bg-[#ffd23f]/20" /> : null;
}
