'use client';
import { useState } from 'react';
import { ExternalLink } from 'lucide-react';
import { api, ApiError, download } from '@/lib/api';
import { when } from '@/lib/format';
import { useData, Title, Wait } from '../session';
import { Field, Notice, useSite, useTx } from '../ui';
import { OkIcon } from './automation';
import { SETTINGS } from './config';
import { Settings } from './fields';

const CODE = 'https://github.com/Theophilemaker/Cholare-Illuminatio';
const FIX: Record<string, string> = { 'Tables are up to date': 'Run in the backend folder: alembic upgrade head', 'Email (SMTP)': 'Add SMTP_HOST, SMTP_USERNAME, SMTP_PASSWORD and SMTP_FROM to the server project in Vercel.', 'Google sign-in': 'Add GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET to the server project.', 'Microsoft sign-in': 'Add MICROSOFT_CLIENT_ID and MICROSOFT_CLIENT_SECRET to the server project.',
  'Daily run': 'Check CRON_SECRET and the Cron Jobs page of the server project.', 'Website and server share PROXY_SECRET': 'Add the same PROXY_SECRET to both projects in Vercel, then redeploy both.', 'Key for secrets (APP_ENCRYPTION_KEY)': 'Add APP_ENCRYPTION_KEY to the server project. Never change it later, or saved AI keys stop working.', 'AI service': 'Add a key under AI settings.', 'Storage for private videos': 'Open the tab Video storage for the steps.', 'YouTube channel': 'Connect the channel under Private videos > Upload to YouTube.' };

/** For the Admin, who is also the developer. No value of a secret is ever shown. */
export function Developer() {
  const tx = useTx(); const [tab, setTab] = useState('health');
  return <><Title sub={tx('Technical health, own style rules and the list of API addresses.')}>{tx('Developer')}</Title>
    <div role="tablist" className="mb-6 flex gap-6 overflow-x-auto border-b border-line">{[['health', 'Health'], ['style', 'Website style'], ['storage', 'Video storage'], ['backup', 'Backup'], ['api', 'API list'], ['code', 'Changing the code']].map(([k, l]) => <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)} className={`min-h-11 whitespace-nowrap border-b-[3px] font-semibold ${tab === k ? 'border-gold' : 'border-transparent text-muted'}`}>{tx(l)}</button>)}</div>
    {tab === 'health' ? <Health /> : tab === 'style' ? <div className="card space-y-5 p-6"><p className="max-w-[70ch] text-muted">{tx('These rules change the look of the public website at once, without a new deployment. Sign-in and dashboard never use them, so a mistake cannot lock you out. You can undo each change in the activity log.')}</p><Settings group="custom" fields={SETTINGS.custom} /></div> : tab === 'storage' ? <Storage /> : tab === 'backup' ? <Backup /> : tab === 'api' ? <Api /> : <Code />}</>;
}
function Health() {
  const tx = useTx(); const tz = useSite().site.timezone; const { data: d, error, load } = useData<any>('/admin/developer'); if (!d) return <Wait error={error} />;
  return <div className="grid items-start gap-6 lg:grid-cols-[1.5fr_1fr]"><section className="card p-5"><div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-xl">{tx('Is everything working?')}</h2><button className="btn-soft btn-sm" onClick={load}>{tx('Check again')}</button></div><ul className="mt-3 divide-y divide-line">{d.checks.map((c: any) => <li key={c.name} className="flex gap-3 py-3"><OkIcon ok={c.ok} /><div className="min-w-0 [overflow-wrap:anywhere]"><p className="font-semibold">{tx(c.name)}{c.note && <span className="font-normal text-muted">, {c.note}</span>}</p>{!c.ok && FIX[c.name] && <p className="text-[.9375rem] text-muted">{tx(FIX[c.name])}</p>}</div></li>)}</ul></section>
    <div className="space-y-6"><section className="card p-5"><h2 className="text-xl">{tx('Numbers')}</h2><dl className="mt-2 divide-y divide-line">{Object.entries(d.numbers).map(([k, v]) => <div key={k} className="flex justify-between gap-4 py-2"><dt>{tx(k)}</dt><dd className="font-semibold tabular-nums">{String(v)}</dd></div>)}</dl></section>
      <section className="card p-5"><h2 className="text-xl">{tx('Versions')}</h2><dl className="mt-2 divide-y divide-line">{[['CIMS', d.version], [tx('Where it runs'), d.environment], ['Python', d.python], ['FastAPI', d.fastapi], ['SQLAlchemy', d.sqlalchemy], [tx('Last daily run'), d.cron_at ? when(d.cron_at, tz) : '–']].map(([k, v]) => <div key={k} className="flex justify-between gap-4 py-2"><dt className="min-w-0">{k}</dt><dd className="min-w-0 text-right font-semibold [overflow-wrap:anywhere]">{v}</dd></div>)}</dl></section></div></div>;
}
function Api() {
  const tx = useTx(); const { data: d, error } = useData<any[]>('/admin/developer/api'); const [q, setQ] = useState(''); if (!d) return <Wait error={error} />;
  const shown = d.map((g) => ({ ...g, items: g.items.filter((x: any) => (x.method + ' ' + x.path + ' ' + x.text).toLowerCase().includes(q.toLowerCase())) })).filter((g) => g.items.length);
  return <><p className="mb-4 max-w-[70ch] text-muted">{tx('This list is read from the running server, so it is always up to date. Each address checks the permissions of the person who calls it. The descriptions are in English, as in the code.')}</p><input type="search" className="input mb-5 max-w-sm" aria-label={tx('Search the API')} placeholder={tx('Address or word')} value={q} onChange={(e) => setQ(e.target.value)} />
    <div className="space-y-3">{shown.map((g) => <details key={g.group} open={!!q} className="card px-5 py-3"><summary className="min-h-9 py-1 font-semibold"><span lang="en">{g.group}</span> <span className="font-normal text-muted">({g.items.length})</span></summary><ul className="divide-y divide-line" lang="en">{g.items.map((x: any) => <li key={x.method + x.path} className="py-2"><p className="break-all font-mono text-sm"><strong>{x.method}</strong> {x.path}</p><p className="text-sm text-muted">{x.text}</p></li>)}</ul></details>)}</div></>;
}
function Storage() {
  const tx = useTx(); const { data: d, error } = useData<any>('/videos/storage'); const [msg, setMsg] = useState<[boolean, string] | null>(null); if (!d) return <Wait error={error} />;
  const go = async () => { try { const r = await api('/videos/storage/allow', 'POST'); setMsg(r.ok ? [true, 'Done. The storage now accepts files from this website.'] : [false, 'This key may not change the settings of the bucket. Copy the rule below into the CORS policy of the bucket.']); } catch (e) { setMsg([false, (e as ApiError).message]); } };
  return <div className="card max-w-3xl space-y-5 p-6"><Notice kind={d.ready ? 'good' : 'warn'}>{d.ready ? tx('The storage keys are saved.') : tx('The private video storage is not set up yet.')}</Notice><p>{tx('Private videos need a bucket that speaks S3, for example Cloudflare R2. The files go directly between the browser and the bucket, with links that end after an hour.')}</p>
    <ol className="prose list-decimal pl-6">{['Create a private bucket. Never switch on public access.', 'Create a key that can read and write only this bucket.', 'Add S3_ENDPOINT_URL, S3_BUCKET, S3_ACCESS_KEY_ID and S3_SECRET_ACCESS_KEY to the server project in Vercel, and redeploy.', 'Come back here and press the button.'].map((x) => <li key={x}>{tx(x)}</li>)}</ol><button className="btn-gold" disabled={!d.ready} onClick={go}>{tx('Allow this website')}</button>{msg && <Notice kind={msg[0] ? 'good' : 'warn'}>{tx(msg[1])}</Notice>}
    <div><h2 className="mb-2 font-sans font-semibold">{tx('Rule for the CORS policy')}</h2><pre className="overflow-x-auto rounded-lg bg-tint p-4 text-sm" tabIndex={0}>{JSON.stringify(d.rules, null, 2)}</pre></div></div>;
}
function Backup() {
  const tx = useTx(); const [pw, setPw] = useState(''); const [busy, setBusy] = useState(false); const [msg, setMsg] = useState<[boolean, string] | null>(null);
  const go = async () => { setBusy(true); setMsg(null); try { await download('/admin/developer/backup', { password: pw }, `cims-backup-${new Date().toISOString().slice(0, 10)}.zip`); setPw(''); setMsg([true, 'The backup is downloaded. Keep it in a safe place: it contains private information of people.']); } catch (e) { setMsg([false, (e as ApiError).message]); } setBusy(false); };
  return <form className="card max-w-3xl space-y-5 p-6" onSubmit={(e) => { e.preventDefault(); go(); }}><p>{tx('This file has the records of the choir: members, attendance, activities, finance, tasks and settings. Make one every month, and before each new version.')}</p><p className="text-muted">{tx('Passwords, keys, pictures, files and private requests are not inside. Neon keeps the complete backup, and only Neon can bring the whole system back.')}</p>
    <Field label={tx('Your password')} required>{(p) => <input {...p} type="password" autoComplete="current-password" className="input max-w-sm" value={pw} onChange={(e) => setPw(e.target.value)} />}</Field><button className="btn-gold" disabled={busy}>{busy ? tx('Please wait…') : tx('Download the backup')}</button>{msg && <Notice kind={msg[0] ? 'good' : 'bad'}>{tx(msg[1])}</Notice>}</form>;
}
function Code() {
  const tx = useTx();
  return <div className="card max-w-3xl p-6"><Notice>{tx('Program code cannot be changed inside CIMS. That protects the choir: every change is kept in GitHub and can be taken back.')}</Notice><ol className="prose mt-5 list-decimal pl-6">{['Open the project folder on your computer and change the file.', 'Try it on your computer with both parts running.', 'Send the change to GitHub with git add, git commit and git push.', 'Vercel builds the website and the server by itself. Wait until both say Ready.', 'If something is wrong, open the last good deployment in Vercel and choose Promote to Production.'].map((x) => <li key={x}>{tx(x)}</li>)}</ol>
    <div className="mt-5 flex flex-wrap gap-3"><a className="btn-gold" href={CODE} target="_blank" rel="noopener noreferrer">{tx('Open the code on GitHub')}<ExternalLink size={16} aria-hidden /></a><a className="btn-soft" href="https://vercel.com/dashboard" target="_blank" rel="noopener noreferrer">{tx('Open Vercel')}<ExternalLink size={16} aria-hidden /></a></div></div>;
}
