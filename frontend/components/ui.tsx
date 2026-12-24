'use client';
import { createContext, useContext, useMemo, useEffect, useId, useRef, useState, type ReactNode } from 'react';
import { CircleAlert, CircleCheck, Eye, EyeOff, X, type LucideIcon } from 'lucide-react';
import type { Media, Site } from '@/lib/types';
import { setDateLang } from '@/lib/format';
import { makeTx, translate, type Lang, type Tx, type Words } from '@/lib/i18n';

/* ---------- site-wide data for client components ---------- */
type Ctx = { site: Site; lang: Lang; tx: Tx };
const SiteCtx = createContext<Ctx | null>(null);
export function SiteProvider({ site, lang, words, children }: { site: Site; lang: Lang; words: Words; children: ReactNode }) {
  setDateLang(lang);
  const value = useMemo(() => ({ site, lang, tx: makeTx(lang, words) }), [site, lang, words]);
  return <SiteCtx.Provider value={value}>{children}</SiteCtx.Provider>;
}
export const useSite = () => useContext(SiteCtx)!;
export const useTx = () => useSite().tx;
export const useT = () => translate(useSite().lang);

/* ---------- pictures ---------- */
export function Pic({ media, fallback, alt, sizes = '100vw', className = '', x = 50, y = 50, eager }: { media?: Media | null; fallback?: string; alt?: string; sizes?: string; className?: string; x?: number; y?: number; eager?: boolean }) {
  const [failed, setFailed] = useState(false);
  useEffect(() => setFailed(false), [media?.id]);
  const style = { objectPosition: `${x}% ${y}%` };
  const text = alt ?? media?.alt ?? '';
  if (media && !failed)
    return <img src={`/api/media/${media.id}/${Math.min(1024, media.width)}`} srcSet={media.widths.map((w) => `/api/media/${media.id}/${w} ${w}w`).join(', ')} sizes={sizes} width={media.width} height={media.height} alt={text} className={className} style={style} loading={eager ? 'eager' : 'lazy'} onError={() => setFailed(true)} />;
  return fallback ? <img src={fallback} alt={text} className={className} style={style} loading={eager ? 'eager' : 'lazy'} /> : null;
}

export function Logo({ onDark = false, big = false }: { onDark?: boolean; big?: boolean }) {
  const { identity: i } = useSite().site;
  const [first, ...rest] = i.name.split(' '); const round = !!i.logo && i.logo.width / i.logo.height > .75 && i.logo.width / i.logo.height < 1.34; // a square picture loses its white corners
  return (
    <span className="flex items-center gap-3" style={onDark ? { '--gold': i.gold } as React.CSSProperties : undefined /* the official gold, in every theme */}>
      {i.logo ? <Pic media={i.logo} alt="" sizes="160px" eager className={round ? `${big ? 'size-24' : 'size-16'} shrink-0 rounded-full bg-white object-cover` : `${big ? 'h-24' : 'h-16'} w-auto max-w-36 object-contain`} /> : <img src="/brand/logo-mark.svg" alt="" width={46} height={64} className={big ? 'h-28 w-auto' : 'h-16 w-auto'} />}
      <span className="block">
        <span className={`block font-serif leading-[1.05] tracking-wide uppercase ${big ? 'text-[clamp(1.5rem,8vw,1.875rem)] sm:text-4xl' : 'text-xl'} ${onDark ? 'text-white' : 'text-heading'}`}>{first}{rest.length > 0 && <><br />{rest.join(' ')}</>}</span>
        <span className={`mt-1 block whitespace-nowrap border-t border-gold pt-1 font-serif italic ${big ? 'text-[clamp(.95rem,4.8vw,1.125rem)]' : 'text-xs'} ${onDark ? 'text-gold' : 'text-warn'}`}>{i.motto}</span>
      </span>
    </span>
  );
}

/* ---------- form pieces ---------- */
export function Field({ label, error, hint, required, children }: { label: string; error?: string; hint?: string; required?: boolean; children: (p: { id: string; 'aria-invalid': boolean; 'aria-describedby'?: string; required?: boolean }) => ReactNode }) {
  const id = useId();
  const tx = useTx();
  const d = [hint && `${id}h`, error && `${id}e`].filter(Boolean).join(' ') || undefined;
  return (
    <div>
      <label htmlFor={id} className="label">{tx(label)}{required && <span className="text-bad" aria-hidden> *</span>}</label>
      {children({ id, 'aria-invalid': !!error, 'aria-describedby': d, required })}
      {hint && <p id={`${id}h`} className="mt-1 text-sm text-muted">{tx(hint)}</p>}
      {error && <p id={`${id}e`} className="mt-1 flex items-start gap-1.5 text-sm font-medium text-bad"><CircleAlert size={16} className="mt-0.5 shrink-0" aria-hidden />{tx(error)}</p>}
    </div>
  );
}

/** A picture inside the field, as on the approved sign-in design. */
export const WithIcon = ({ icon: I, children }: { icon: LucideIcon; children: ReactNode }) => <div className="relative [&_.input]:pl-11"><I size={19} aria-hidden className="pointer-events-none absolute left-3.5 top-1/2 z-10 -translate-y-1/2 text-heading" />{children}</div>;

export function PasswordInput(p: React.InputHTMLAttributes<HTMLInputElement>) { const tx = useTx();
  const [show, setShow] = useState(false);
  return (
    <div className="relative">
      <input {...p} type={show ? 'text' : 'password'} className="input pr-12" />
      <button type="button" onClick={() => setShow(!show)} aria-label={show ? tx('Hide password') : tx('Show password')} className="absolute inset-y-0 right-0 grid w-12 place-items-center rounded-lg text-muted hover:text-ink">{show ? <Eye size={20} /> : <EyeOff size={20} />}</button>
    </div>
  );
}

export function Check({ label, checked, onChange, error, required, disabled }: { disabled?: boolean; label: ReactNode; checked: boolean; onChange: (v: boolean) => void; error?: string; required?: boolean }) {
  const tx = useTx();
  return (
    <div>
      <label className={`flex min-h-9 items-start gap-3 py-1.5 ${disabled ? 'opacity-60' : ''}`}><input type="checkbox" className="mt-0.5 size-5 shrink-0 accent-[var(--link)]" checked={checked} onChange={(e) => onChange(e.target.checked)} aria-invalid={!!error} required={required} disabled={disabled} /><span className="text-[.9375rem]">{typeof label === 'string' ? tx(label) : label}</span></label>
      {error && <p className="text-sm font-medium text-bad">{tx(error)}</p>}
    </div>
  );
}

export function Notice({ kind = 'info', children }: { kind?: 'info' | 'good' | 'bad' | 'warn'; children: ReactNode }) {
  const tx = useTx();
  const c = { info: 'border-line text-ink', good: 'border-good text-good', bad: 'border-bad text-bad', warn: 'border-warn text-warn' }[kind];
  const I = kind === 'good' ? CircleCheck : CircleAlert;
  return <div role={kind === 'bad' ? 'alert' : 'status'} className={`flex items-start gap-2.5 rounded-lg border bg-card px-4 py-3 text-[.9375rem] font-medium ${c}`}><I size={19} className="mt-0.5 shrink-0" aria-hidden /><div>{typeof children === 'string' ? tx(children) : children}</div></div>;
}

export function Badge({ kind = 'info', children }: { kind?: 'info' | 'good' | 'bad' | 'warn'; children: ReactNode }) {
  const tx = useTx();
  const c = { info: 'text-muted border-line', good: 'text-good border-good', bad: 'text-bad border-bad', warn: 'text-warn border-warn' }[kind];
  return <span className={`inline-block max-w-full rounded-full border px-2.5 py-0.5 text-xs font-semibold ${c}`}>{typeof children === 'string' ? tx(children) : children}</span>;
}

export function Modal({ open, onClose, title, children, wide }: { open: boolean; onClose: () => void; title: string; children: ReactNode; wide?: boolean }) {
  const ref = useRef<HTMLDialogElement>(null);
  const id = useId();
  const tx = useTx();
  useEffect(() => { const d = ref.current; if (open && d && !d.open) d.showModal(); if (!open && d?.open) d.close(); }, [open]);
  if (!open) return null;
  return (
    <dialog ref={ref} aria-labelledby={id} onClose={onClose} onCancel={onClose} className={`max-h-[92dvh] w-[calc(100vw-1.5rem)] overflow-y-auto rounded-2xl border border-line bg-card p-0 text-ink ${wide ? 'max-w-3xl' : 'max-w-lg'}`}>
      <div className="sticky top-0 z-10 flex items-center justify-between gap-4 border-b border-line bg-card px-5 py-3.5"><h2 id={id} className="min-w-0 text-xl [overflow-wrap:anywhere]">{tx(title)}</h2><button type="button" onClick={onClose} aria-label={tx('Close')} className="grid size-11 shrink-0 place-items-center rounded-full hover:bg-tint"><X size={20} /></button></div>
      <div className="p-5">{children}</div>
    </dialog>
  );
}

export function Empty({ children }: { children: ReactNode }) {
  const tx = useTx();
  return <p className="rounded-xl border border-dashed border-line px-5 py-8 text-center text-muted">{typeof children === 'string' ? tx(children) : children}</p>;
}
