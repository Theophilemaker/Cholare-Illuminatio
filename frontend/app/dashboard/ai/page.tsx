'use client';
import { useState } from 'react';
import { Copy } from 'lucide-react';
import { Title, useData, Wait } from '@/components/session';
import { Field, Notice, useTx } from '@/components/ui';
import { api, ApiError } from '@/lib/api';
export default function AI() { const tx = useTx();
  const { data: d, error, load } = useData<any>('/ai/assistants'); const [code, setCode] = useState(''); const [text, setText] = useState(''); const [out, setOut] = useState(''); const [err, setErr] = useState(''); const [busy, setBusy] = useState(false); const [copied, setCopied] = useState(false);
  if (!d) return <Wait error={error} />;
  const a = d.items.find((x: any) => x.code === code) ?? d.items[0];
  const go = async () => { setBusy(true); setErr(''); setOut(''); setCopied(false); try { const r = await api('/ai/assist', 'POST', { assistant: a.code, text }); setOut(r.text); } catch (e) { setErr((e as ApiError).message); } await load(); setBusy(false); };
  return <><Title sub={tx('{0} of {1} requests used in the last 24 hours.', d.used, d.limit)}>{tx('AI assistants')}</Title>{!d.ready && <div className="mb-5"><Notice kind="warn">{tx('No AI service is switched on yet. An Admin or the President can add one in AI settings.')}</Notice></div>}
    <div className="grid gap-6 lg:grid-cols-[15rem_1fr]"><ul className="space-y-1">{d.items.map((x: any) => <li key={x.code}><button aria-pressed={x.code === a.code} onClick={() => { setCode(x.code); setOut(''); setErr(''); }} className={`w-full rounded-lg px-3.5 py-2.5 text-left font-medium ${x.code === a.code ? 'bg-navy text-white' : 'hover:bg-tint'}`}>{tx(x.name)}</button></li>)}</ul>
      <div className="card p-6"><Field label={a.name} hint={tx('{0} Do not write private information about members here: the text goes to an outside AI service.', tx(a.hint))}>{(p) => <textarea {...p} rows={7} maxLength={12000} value={text} onChange={(e) => setText(e.target.value)} className="input" />}</Field><button disabled={busy || text.trim().length < 3 || !d.ready} onClick={go} className="btn-gold mt-4">{busy ? tx('Writing…') : tx('Write a draft')}</button>
        {err && <div className="mt-4"><Notice kind="bad">{err}</Notice></div>}{out && <div className="mt-6 border-t border-line pt-5"><div className="mb-3 flex items-center justify-between gap-3"><p className="text-sm font-semibold text-warn">{tx('AI draft. A person must check it before it is used.')}</p><button className="btn-soft btn-sm" onClick={() => navigator.clipboard.writeText(out).then(() => setCopied(true))}><Copy size={15} aria-hidden />{copied ? tx('Copied') : tx('Copy')}</button></div><div className="whitespace-pre-wrap leading-relaxed">{out}</div></div>}</div></div></>;
}
