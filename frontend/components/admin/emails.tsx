'use client';
import { useState } from 'react';
import { RotateCcw, Send } from 'lucide-react';
import { api, ApiError } from '@/lib/api';
import { when } from '@/lib/format';
import { LANGS } from '@/lib/i18n';
import { Segmented } from '../shadcn/segmented';
import { useData, Title, Wait } from '../session';
import { Badge, Empty, Field, Notice, useSite, useTx } from '../ui';

type Row = { key: string; words: string[]; langs: Record<string, { text: string; own: boolean }> };
const PART = (k: string) => (k.endsWith('.title') ? 'Subject' : k.endsWith('.button') || k === 'open' ? 'Words on the button' : k === 'hello' ? 'Greeting' : k.endsWith('.ignore') || k.endsWith('.end') ? 'Last line' : 'Text');
const ST: Record<string, [string, 'good' | 'bad' | 'warn']> = { accepted: ['Sent', 'good'], failed: ['Failed', 'bad'], not_configured: ['Email is not set up', 'warn'] };

export function Emails() {
  const tx = useTx(); const { lang, site } = useSite(); const { data: d, error, load } = useData<any>('/admin/emails'); const [g, setG] = useState(0); const [n, setN] = useState<string>(lang); const [msg, setMsg] = useState<{ kind: 'good' | 'bad' | 'warn'; t: string } | null>(null); const [busy, setBusy] = useState(false);
  if (!d) return <Wait error={error} />; const group = d.groups[g];
  const test = async () => { setBusy(true); setMsg(null); try { const r = await api('/admin/emails/test', 'POST', { group: g, lang: n }); setMsg(r.status === 'accepted' ? { kind: 'good', t: tx('Sent to your own address.') } : { kind: r.status === 'failed' ? 'bad' : 'warn', t: tx(r.status === 'failed' ? 'The mail server refused it. Check the SMTP settings.' : 'Email is not set up yet. You can already prepare the texts.') }); await load(); } catch (e) { setMsg({ kind: 'bad', t: (e as ApiError).message }); } setBusy(false); };
  return <><Title sub={tx('The words that CIMS writes in emails, in each language. The logo colours and the name come from Design.')}>{tx('Email texts')}</Title>
    {!d.ready && <div className="mb-5"><Notice kind="warn">{tx('Email is not set up yet. You can already prepare the texts.')}</Notice></div>}
    <div className="grid gap-6 lg:grid-cols-[15rem_minmax(0,1fr)]"><nav aria-label={tx('Emails')}><ul className="flex gap-1 overflow-x-auto lg:flex-col">{d.groups.map((x: any, i: number) => <li key={x.name} className="shrink-0"><button aria-current={i === g ? 'true' : undefined} onClick={() => { setG(i); setMsg(null); }} className={`min-h-11 w-full rounded-xl px-3 text-left ${i === g ? 'bg-navy font-semibold text-white' : 'hover:bg-tint'}`}>{tx(x.name)}{x.texts.some((t: Row) => Object.values(t.langs).some((l) => l.own)) && <span className="sr-only"> ({tx('changed')})</span>}</button></li>)}</ul></nav>
      <div className="min-w-0"><div className="mb-4 flex flex-wrap items-center justify-between gap-3"><Segmented label={tx('Language')} value={n} onChange={setN} options={Object.entries(LANGS)} /><button className="btn-soft" disabled={busy} onClick={test}><Send size={17} aria-hidden />{busy ? tx('Sending…') : tx('Send me a test')}</button></div>
        <div aria-live="polite">{msg && <div className="mb-4"><Notice kind={msg.kind}>{msg.t}</Notice></div>}</div>
        <div className="card space-y-6 p-5">{group.texts.map((t: Row) => <Text key={t.key + n} t={t} n={n} onSaved={load} />)}</div>
        <h2 className="mb-3 mt-8 text-xl">{tx('Example')}</h2><div className="overflow-hidden rounded-xl border border-line bg-white text-[#0B1B3F]"><p className="px-6 py-4 font-serif text-xl" style={{ background: site.identity.navy, color: site.identity.gold }}>{site.identity.name}</p><div className="space-y-3 p-6" lang={n}>{group.texts.filter((t: Row) => !/\.(title|button)$/.test(t.key) && t.key !== 'open').map((t: Row) => <p key={t.key}>{t.langs[n].text.replace('{name}', 'Claire')}</p>)}</div></div></div></div>
    <h2 className="mb-3 mt-10 text-xl">{tx('Last emails')}</h2>{d.log.length ? <ul className="card divide-y divide-line">{d.log.map((x: any, i: number) => <li key={i} className="flex flex-wrap items-center gap-x-4 gap-y-1 px-4 py-3"><span className="min-w-[min(14rem,100%)] flex-1"><strong className="block font-semibold">{x.subject}</strong><span className="text-sm text-muted">{x.to}</span></span><span className="text-sm text-muted">{when(x.at, site.timezone)}</span><Badge kind={ST[x.status]?.[1]}>{ST[x.status]?.[0] ?? x.status}</Badge></li>)}</ul> : <Empty>{tx('No email has been sent yet.')}</Empty>}</>;
}
function Text({ t, n, onSaved }: { t: Row; n: string; onSaved: () => Promise<void> }) {
  const tx = useTx(); const now = t.langs[n]; const [v, setV] = useState(now.text); const [err, setErr] = useState(''); const [ok, setOk] = useState(false);
  const save = async (text: string) => { setErr(''); try { const r = await api('/admin/emails', 'PUT', { key: t.key, lang: n, text }); setV(r.text); setOk(true); await onSaved(); } catch (e) { setErr((e as ApiError).message); } };
  return <div><Field label={PART(t.key)} error={err} hint={t.words.length ? tx('Keep {0}. CIMS puts the real word there.', t.words.map((w) => `{${w}}`).join(', ')) : undefined}>{(p) => <textarea {...p} lang={n} rows={v.length > 90 ? 4 : 2} maxLength={2000} className="input" value={v} onChange={(e) => { setV(e.target.value); setOk(false); }} />}</Field>
    <div className="mt-2 flex flex-wrap items-center gap-3">{v !== now.text && <button className="btn-gold btn-sm" onClick={() => save(v)}>{tx('Save')}</button>}{now.own && <button className="btn-soft btn-sm" onClick={() => save('')}><RotateCcw size={15} aria-hidden />{tx('Back to the standard text')}</button>}{ok && <span role="status" className="text-sm font-semibold text-good">{tx('Saved.')}</span>}</div></div>;
}
