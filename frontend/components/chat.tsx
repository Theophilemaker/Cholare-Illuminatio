'use client';
import { useEffect, useRef, useState, type FormEvent } from 'react';
import { MessageCircle, Send, X } from 'lucide-react';
import { api, ApiError } from '@/lib/api';
import { useSite, useTx } from './ui';

type Line = { me: boolean; text: string; ai?: boolean };
export function Chat() { const tx = useTx();
  const { site } = useSite();
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [lines, setLines] = useState<Line[]>([{ me: false, text: 'Hello! Ask me about joining, events or the choir.' }]);
  const end = useRef<HTMLDivElement>(null);
  const input = useRef<HTMLInputElement>(null);
  useEffect(() => { end.current?.scrollIntoView({ block: 'nearest' }); }, [lines]);
  useEffect(() => { if (open) input.current?.focus(); }, [open]);
  if (!site.ai_public_assistant) return null;
  const ask = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const form = e.currentTarget, message = String(new FormData(form).get('m')).trim();
    if (message.length < 2 || busy) return;
    form.reset(); setLines((l) => [...l, { me: true, text: message }]); setBusy(true);
    try { const r = await api('/ai/chat', 'POST', { message }); setLines((l) => [...l, { me: false, ...r }]); }
    catch (x) { setLines((l) => [...l, { me: false, text: (x as ApiError).message }]); }
    setBusy(false);
  };
  return (
    <div className="no-print fixed bottom-4 right-4 z-30" onKeyDown={(e) => e.key === 'Escape' && setOpen(false)}>
      {open ? (
        <section aria-label={tx('Illuminatio Assistant')} className="flex h-[min(30rem,80dvh)] w-[min(22rem,calc(100vw-2rem))] flex-col overflow-hidden rounded-2xl border border-line bg-card shadow-[0_16px_48px_rgb(3_10_26/.35)]">
          <div className="flex flex-wrap items-center justify-between bg-navy py-1.5 pl-4 pr-1.5 text-white"><h2 className="font-serif text-lg text-gold">{tx('Illuminatio Assistant')}</h2><button type="button" onClick={() => setOpen(false)} aria-label={tx('Close assistant')} className="grid size-11 place-items-center rounded-full hover:bg-white/15"><X size={20} /></button></div>
          <div className="flex-1 space-y-3 overflow-y-auto p-4" aria-live="polite">
            {lines.map((l, i) => <div key={i} className={`max-w-[88%] whitespace-pre-wrap rounded-xl px-3.5 py-2.5 text-[.9375rem] ${l.me ? 'ml-auto bg-navy text-white' : 'bg-tint'}`}>{l.text}{l.ai && <span className="mt-1 block text-xs text-muted">{tx('Written by AI. Please check important details.')}</span>}</div>)}
            {busy && <p className="text-sm text-muted">{tx('Thinking…')}</p>}<div ref={end} />
          </div>
          <form onSubmit={ask} className="flex gap-2 border-t border-line p-3"><input ref={input} name="m" maxLength={600} aria-label={tx('Your question')} placeholder={tx('Type your question')} autoComplete="off" className="input" /><button disabled={busy} aria-label={tx('Send')} className="grid size-11 shrink-0 place-items-center rounded-full bg-gold text-navy"><Send size={19} /></button></form>
        </section>
      ) : <button type="button" onClick={() => setOpen(true)} aria-label={tx('Ask the Illuminatio Assistant')} className="grid size-14 place-items-center rounded-full border-2 border-white bg-navy text-gold shadow-[0_6px_20px_rgb(3_10_26/.4)]"><MessageCircle size={26} /></button>}
    </div>
  );
}
