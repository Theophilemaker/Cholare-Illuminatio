'use client';
import { useState, type FormEvent } from 'react';
import { FileText, Search } from 'lucide-react';
import { api, ApiError } from '@/lib/api';
import { Title } from './session';
import { Field, Notice, useTx } from './ui';

type Reply = { text: string; ai: boolean; passages: Passage[]; documents: number };
type Passage = { n: number; id: string; file: string; title: string; text: string };
/** A question about the documents of the choir. Every answer shows where it comes from. */
export function AskDocuments() {
  const tx = useTx(); const [q, setQ] = useState(''); const [r, setR] = useState<(Reply & { q: string }) | null>(null); const [err, setErr] = useState(''); const [busy, setBusy] = useState(false);
  const go = async (e: FormEvent) => { e.preventDefault(); setBusy(true); setErr(''); setR(null); try { setR({ q, ...(await api<Reply>('/ai/documents', 'POST', { question: q })) }); } catch (x) { setErr((x as ApiError).message); } setBusy(false); };
  return <><Title sub={tx('Ask about the rules, reports and other papers of the choir. The answer comes only from documents that you may open.')}>{tx('Ask the documents')}</Title>
    <form onSubmit={go} className="card p-5"><Field label={tx('Your question')} hint={tx('For example: How often may a member be absent? Do not write private things about people.')}>{(p) => <textarea {...p} rows={2} maxLength={500} className="input" value={q} onChange={(e) => setQ(e.target.value)} />}</Field><button disabled={busy || q.trim().length < 4} className="btn-gold mt-4"><Search size={18} aria-hidden />{busy ? tx('Searching…') : tx('Find the answer')}</button></form>
    <div aria-live="polite" className="mt-6 space-y-6">{err && <Notice kind="bad">{err}</Notice>}
      {r && !r.passages.length && <Notice>{r.documents ? tx('Your documents say nothing about this. Try other words, or ask a leader.') : tx('There are no documents with text for you yet.')}</Notice>}
      {r?.text && <section className="card border-l-4 border-l-gold p-5"><h2 className="text-xl">{r.q}</h2><p className="mt-3 max-w-[72ch] whitespace-pre-wrap leading-relaxed">{r.text}</p><p className="mt-3 text-sm font-semibold text-warn">{tx('Written by AI from the passages below. Read the document before you decide something important.')}</p></section>}
      {r && r.passages.length > 0 && <section><h2 className="mb-1 text-xl">{tx('Where it comes from')}</h2>{!r.text && <p className="mb-3 text-muted">{tx('No AI service answers now. These are the best passages.')}</p>}<ol className="card divide-y divide-line">{r.passages.map((p) => <li key={p.n} className="p-4"><p className="flex flex-wrap items-center gap-x-3 gap-y-1"><strong className="font-semibold">[{p.n}] {p.title}</strong><a className="link inline-flex items-center gap-1.5 py-1 text-sm" href={`/api/documents/files/${p.file}`} target="_blank" rel="noopener"><FileText size={15} aria-hidden />{tx('Open file')}<span className="sr-only">: {p.title}</span></a></p><p className="mt-1 line-clamp-5 max-w-[80ch] text-[.9375rem] text-muted">{p.text}</p></li>)}</ol></section>}</div></>;
}
