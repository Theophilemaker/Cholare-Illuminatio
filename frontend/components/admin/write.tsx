'use client';
import { useRef } from 'react';
import { Bold, Heading2, Italic, List } from 'lucide-react';
import { useTx } from '../ui';

/** A text box with buttons, so nobody has to know the signs for bold or a heading. */
export function Write({ value, set, ...p }: { value: string; set: (v: string) => void; [k: string]: any }) {
  const tx = useTx(); const ref = useRef<HTMLTextAreaElement>(null);
  const put = (kind: 'b' | 'i' | 'h' | 'l') => { const el = ref.current!; let a = el.selectionStart, z = el.selectionEnd; let out: string;
    if (kind === 'b' || kind === 'i') { const s = kind === 'b' ? '**' : '*'; const raw = value.slice(a, z); const w = raw.trim() || tx('words'); a += raw.length - raw.trimStart().length; z = a + raw.trim().length; out = s + w + s; }
    else { a = value.lastIndexOf('\n', a - 1) + 1; const e = value.indexOf('\n', z); z = e < 0 ? value.length : e; const s = kind === 'h' ? '## ' : '- '; const lines = value.slice(a, z).split('\n'); const has = lines.every((l) => l.startsWith(s)); out = lines.map((l) => has ? l.slice(s.length) : s + l.replace(/^(## |- )/, '')).join('\n'); }
    set(value.slice(0, a) + out + value.slice(z)); requestAnimationFrame(() => { el.focus(); el.setSelectionRange(a, a + out.length); }); };
  return <div className="overflow-hidden rounded-lg border border-line bg-card focus-within:outline-2 focus-within:outline-offset-2"><div role="toolbar" aria-label={tx('Form of the text')} className="flex gap-1 border-b border-line bg-tint p-1">{([['h', Heading2, 'Heading'], ['b', Bold, 'Bold'], ['i', Italic, 'Italic'], ['l', List, 'List']] as const).map(([k, I, l]) => <button key={k} type="button" title={tx(l)} aria-label={tx(l)} onClick={() => put(k)} className="grid size-10 place-items-center rounded-md hover:bg-card"><I size={18} aria-hidden /></button>)}</div>
    <textarea {...p} ref={ref} rows={11} value={value} onChange={(e) => set(e.target.value)} className="block w-full resize-y bg-transparent p-3 leading-relaxed outline-none" /></div>;
}
