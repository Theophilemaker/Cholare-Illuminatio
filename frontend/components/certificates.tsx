'use client';
import { useEffect, useRef, useState, type FormEvent } from 'react';
import { ArrowLeft, Award, Plus, Printer } from 'lucide-react';
import { api, ApiError } from '@/lib/api';
import { day } from '@/lib/format';
import type { Lang } from '@/lib/i18n';
import { RES } from './admin/config';
import { Resource } from './admin/resource';
import { useData, useUser, Title, Wait } from './session';
import { Badge, Empty, Field, Notice, Pic, useSite, useTx } from './ui';
import { FormModal, PeoplePicker, Select, type Person } from './work';

type Opt = [string, string][];
export const LANGS: Opt = [['en', 'English'], ['fr', 'Français'], ['rw', 'Kinyarwanda'], ['sw', 'Kiswahili']];
export const KINDS: Opt = [['membership', 'Membership'], ['participation', 'Participation'], ['training', 'Training'], ['service', 'Service'], ['leadership', 'Leadership'], ['achievement', 'Achievement']];
/* A certificate keeps its own language, whatever language the reader uses. */
const PAPER: Record<string, { to: string; on: string; no: string; check: string }> = {
  en: { to: 'This is to certify that', on: 'Given on', no: 'Number', check: 'Scan to check' }, fr: { to: 'Nous certifions que', on: 'Délivré le', no: 'Numéro', check: 'Scannez pour vérifier' },
  rw: { to: 'Turemeza ko', on: 'Cyatanzwe ku wa', no: 'Nomero', check: 'Sikana ugenzure' }, sw: { to: 'Tunathibitisha kwamba', on: 'Kimetolewa tarehe', no: 'Namba', check: 'Skani ili kuhakiki' } };

export function Certificates() {
  const tx = useTx(); const { can } = useUser(); const boss = can('certificates.issue'); const [q, setQ] = useState(''); const { data: d, error, load } = useData<any>(`/certificates?q=${encodeURIComponent(q)}`);
  const [tab, setTab] = useState('mine'); const [show, setShow] = useState<string[] | null>(null); const [make, setMake] = useState(false); const [from, setFrom] = useState<any>(null); const [bad, setBad] = useState<any>(null);
  useEffect(() => { const q = new URLSearchParams(location.search); if (boss && q.get('award')) { setFrom({ award_id: q.get('award'), user: q.get('user'), title: q.get('title') ?? '' }); setMake(true); history.replaceState(null, '', location.pathname); } }, [boss]);
  if (show) return <Papers ids={show} onBack={() => setShow(null)} />;
  if (make) return <Issue from={from} onBack={() => { setMake(false); setFrom(null); }} onDone={(ids) => { setMake(false); load(); setTab('issued'); setShow(ids); }} />;
  const open = (c: any) => <button className="btn-soft btn-sm" onClick={() => setShow([c.id])}><Printer size={16} aria-hidden />{tx('Open and print')}<span className="sr-only"> {c.title}, {c.holder_name}</span></button>;
  return <><Title sub={tx('Each certificate has a number and a code, so anyone can check on the website that it is real.')} action={boss && <button className="btn-gold" onClick={() => setMake(true)}><Plus size={18} aria-hidden />{tx('Issue certificates')}</button>}>{tx('Certificates')}</Title>
    {boss && <div role="tablist" className="mb-6 flex gap-6 overflow-x-auto border-b border-line">{([['mine', 'My certificates'], ['issued', 'All certificates'], ['texts', 'Texts']] as Opt).map(([k, l]) => <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)} className={`min-h-11 whitespace-nowrap border-b-[3px] font-semibold ${tab === k ? 'border-gold' : 'border-transparent text-muted'}`}>{tx(l)}</button>)}</div>}
    {tab === 'texts' ? <Resource r={RES.certificate_templates} embedded /> : tab === 'mine' ? !d ? <Wait error={error} /> : d.mine.length ? <ul className="card divide-y divide-line">{d.mine.map((c: any) => <li key={c.id} className="flex flex-wrap items-center gap-4 p-4"><Award className="shrink-0 text-warn" aria-hidden /><div className="min-w-[min(13rem,100%)] flex-1"><p className="font-semibold">{c.title}</p><p className="text-sm text-muted">{day(c.issued_on)}, {c.number}</p></div>{open(c)}</li>)}</ul> : <Empty>{tx('You have no certificates yet.')}</Empty>
      : <><input type="search" className="input mb-4 max-w-sm" aria-label={tx('Search certificates')} placeholder={tx('Name, number or title')} value={q} onChange={(e) => setQ(e.target.value)} />{!d ? <Wait error={error} /> : d.issued.length ? <ul className="card divide-y divide-line">{d.issued.map((c: any) => <li key={c.id} className="flex flex-wrap items-center gap-x-4 gap-y-2 p-4"><div className="min-w-[min(13rem,100%)] flex-1"><p className="font-semibold">{c.holder_name}</p><p className="text-sm text-muted">{c.title}, {day(c.issued_on)}, {c.number}</p>{!c.valid && <p className="text-sm text-bad">{c.revoke_reason}</p>}</div>{c.valid ? <><button className="btn-bad btn-sm" onClick={() => setBad(c)}>{tx('Withdraw')}<span className="sr-only"> {c.number}</span></button>{open(c)}</> : <Badge kind="bad">Withdrawn</Badge>}</li>)}</ul> : <Empty>{q ? tx('Nothing matches your search.') : tx('No certificate has been issued yet.')}</Empty>}</>}
    {bad && <FormModal title={tx('Withdraw this certificate')} saveLabel={tx('Withdraw')} fields={['reason']} start={{ reason: '' }} onClose={() => setBad(null)} save={async (v) => { await api(`/certificates/${bad.id}/withdraw`, 'POST', v); load(); }}>{({ T }) => <><p><strong>{bad.holder_name}</strong>, {bad.title}, {bad.number}</p><p>{tx('The check on the website will then say that it is withdrawn. This cannot be undone, but you can issue a new one.')}</p>{T('reason', tx('Why'), { required: true, minLength: 3, maxLength: 300 }, tx('Only leaders see this.'))}</>}</FormModal>}</>;
}

function Issue({ from, onBack, onDone }: { from?: any; onBack: () => void; onDone: (ids: string[]) => void }) {
  const tx = useTx(); const { lang } = useSite(); const { data: o, error } = useData<any>('/certificates/options'); const { user } = useUser();
  const [v, setV] = useState<any>({ user_ids: [], guests: '', kind: from ? 'achievement' : 'participation', language: lang, title: '', body: '', event_id: null, issued_on: '', signers: [{ name: '', office: '' }, { name: '', office: '' }] });
  const [err, setErr] = useState<ApiError | null>(null); const [busy, setBusy] = useState(false); const set = (p: object) => setV((x: any) => ({ ...x, ...p })); const on = (f: string) => err?.field === f ? err.message : undefined;
  const fill = (kind: string, language: string, event_id: string | null) => { const t = o.templates.find((x: any) => x.kind === kind && x.language === language); const e = o.events.find((x: any) => x.id === event_id); return { kind, language, event_id, ...(t ? { title: t.title, body: t.body.replace('{event}', e?.title ?? '…') } : {}) }; };
  useEffect(() => { if (o) setV((x: any) => ({ ...x, ...fill(x.kind, x.language, x.event_id), issued_on: o.today, signers: [0, 1].map((i) => o.signers[i] ?? { name: '', office: '' }), ...(from ? { user_ids: [from.user], title: from.title.slice(0, 120) } : {}) })); }, [o]); // eslint-disable-line
  if (!o) return <Wait error={error} />;
  const event = o.events.find((e: any) => e.id === v.event_id); const people = (o.people as Person[]).filter((p) => p.id !== user.id); const signer = (i: number, p: object) => set({ signers: v.signers.map((s: any, n: number) => n === i ? { ...s, ...p } : s) });
  const save = async (e: FormEvent) => { e.preventDefault(); setErr(null);
    if (v.body.includes('…')) return setErr(new ApiError('Replace the dots in the text with the name of the activity.', 0, 'body'));
    setBusy(true); try { onDone((await api('/certificates', 'POST', { ...v, award_id: from?.award_id ?? null, guests: v.guests.split('\n').map((x: string) => x.trim()).filter(Boolean), signers: v.signers.filter((s: any) => s.name.trim()) })).ids); } catch (x) { setErr(x as ApiError); setBusy(false); } };
  return <><button className="link mb-4 inline-flex items-center gap-2 py-2" onClick={onBack}><ArrowLeft size={17} aria-hidden />{tx('Certificates')}</button><Title>{tx('Issue certificates')}</Title>
    <form onSubmit={save} className="card max-w-3xl space-y-6 p-6"><div className="grid gap-5 sm:grid-cols-2"><Select label={tx('Type')} value={v.kind} onChange={(x) => set(fill(x!, v.language, v.event_id))} options={KINDS} /><Select label={tx('Language of the certificate')} value={v.language} onChange={(x) => set(fill(v.kind, x!, v.event_id))} options={LANGS} />
      <Select label={tx('Activity (optional)')} value={v.event_id} onChange={(x) => set(fill(v.kind, v.language, x))} options={[['', 'No activity'], ...o.events.map((e: any): [string, string] => [e.id, `${e.title}, ${day(e.date)}`])]} /><Field label={tx('Date on the certificate')} required error={on('issued_on')}>{(x) => <input {...x} type="date" className="input" max={o.today} value={v.issued_on} onChange={(e) => set({ issued_on: e.target.value })} />}</Field></div>
      <Field label={tx('Title')} required error={on('title')}>{(x) => <input {...x} className="input" maxLength={120} value={v.title} onChange={(e) => set({ title: e.target.value })} />}</Field><Field label={tx('Text after the name')} required error={on('body')} hint={tx('The name of the person stands before this text.')}>{(x) => <textarea {...x} rows={3} className="input" maxLength={1200} value={v.body} onChange={(e) => set({ body: e.target.value })} />}</Field>
      <div><PeoplePicker label={tx('Members')} people={people} value={v.user_ids} onChange={(x) => set({ user_ids: x })} error={on('user_ids')} />{event?.people.length > 0 && <button type="button" className="btn-soft btn-sm mt-2" onClick={() => set({ user_ids: event.people.filter((id: string) => people.some((p) => p.id === id)) })}>{tx('Choose everyone who came')}</button>}</div>
      <Field label={tx('Guests without an account')} hint={tx('One name on each line.')}>{(x) => <textarea {...x} rows={2} className="input" value={v.guests} onChange={(e) => set({ guests: e.target.value })} />}</Field>
      <fieldset><legend className="label">{tx('Who signs')}</legend><p className="mb-3 text-[.9375rem] text-muted">{tx('The certificate has a line above each name, so the person can sign by hand after printing.')}</p><div className="space-y-3">{v.signers.map((s: any, i: number) => <div key={i} className="grid gap-3 sm:grid-cols-2"><input className="input" aria-label={tx('Name {0}', i + 1)} placeholder={tx('Name')} required={!i} maxLength={120} value={s.name} onChange={(e) => signer(i, { name: e.target.value })} /><input className="input" aria-label={tx('Office {0}', i + 1)} placeholder={tx('Office, for example President')} maxLength={80} value={s.office} onChange={(e) => signer(i, { office: e.target.value })} /></div>)}</div></fieldset>
      {err && !['issued_on', 'title', 'body', 'user_ids'].includes(err.field) && <Notice kind="bad">{err.message}</Notice>}<Notice>{tx('Check the names and the text now. An issued certificate cannot be changed, only withdrawn.')}</Notice><button disabled={busy} className="btn-gold">{busy ? tx('Saving…') : tx('Issue certificates')}</button></form></>;
}

/** One or many certificates, one on each printed page. */
function Papers({ ids, onBack }: { ids: string[]; onBack: () => void }) {
  const tx = useTx(); const [list, setList] = useState<any[]>([]); const [err, setErr] = useState('');
  useEffect(() => { let live = true; (async () => { try { for (let i = 0; i < ids.length && live; i += 6) { const part = await Promise.all(ids.slice(i, i + 6).map((id) => api(`/certificates/${id}`))); if (live) setList((l) => [...l, ...part]); } } catch (e) { setErr((e as ApiError).message); } })(); return () => { live = false; setList([]); }; }, [ids]);
  const ready = list.length === ids.length;
  return <><div className="no-print mb-6 flex flex-wrap items-center justify-between gap-3"><button className="link inline-flex items-center gap-2 py-2" onClick={onBack}><ArrowLeft size={17} aria-hidden />{tx('Certificates')}</button><button className="btn-gold" disabled={!ready} onClick={() => window.print()}><Printer size={18} aria-hidden />{ids.length > 1 ? tx('Print all {0} or save as PDF', ids.length) : tx('Print or save as PDF')}</button></div>
    {err && <Notice kind="bad">{err}</Notice>}{!ready && !err && <Wait />}<div className="space-y-8 print:space-y-0">{list.map((c) => <Paper key={c.id} c={c} />)}</div><p className="no-print mt-4 text-[.9375rem] text-muted">{tx('Choose A4 paper, landscape, and turn on background graphics in the print window.')}</p></>;
}

function Paper({ c }: { c: any }) {
  const { identity: id } = useSite().site; const tx = useTx(); const t = PAPER[c.language] ?? PAPER.en; const box = useRef<HTMLDivElement>(null); const [zoom, setZoom] = useState(1);
  // The sheet always has its real A4 size and becomes smaller to fit the screen. Printing ignores this.
  useEffect(() => { const o = new ResizeObserver(([e]) => setZoom(Math.min(1, e.contentRect.width / 1123))); o.observe(box.current!); return () => o.disconnect(); }, []);
  return <div ref={box} className="overflow-hidden print:overflow-visible"><article lang={c.language} className="paper text-[16px]" style={{ zoom }}>
    {!c.valid && <p className="paper-bad">{tx('Withdrawn')}</p>}
    <div className="paper-in"><div className="flex items-center justify-center gap-4">{id.logo ? <Pic media={id.logo} alt="" sizes="160px" eager className="h-[80px] w-auto max-w-40 object-contain" /> : <img src="/brand/logo-mark.svg" alt="" width={46} height={64} className="h-[80px] w-auto" />}<p className="font-serif text-[24px] uppercase tracking-wide">{c.choir}</p></div>
      <div className="my-auto"><h2 className="font-serif text-[44px] font-semibold leading-tight">{c.title}</h2><p className="mt-[20px] text-[18px]">{t.to}</p><p className="mx-auto mt-2 w-fit max-w-full border-b-2 px-[32px] pb-1 font-serif text-[36px] italic" style={{ borderColor: '#C9962B' }}>{c.holder_name}</p><p className={`mx-auto mt-[20px] whitespace-pre-wrap ${c.body.length > 600 ? 'max-w-[896px] text-[14px]' : c.body.length > 300 ? 'max-w-[800px] text-[16px]' : 'max-w-[672px] text-[18px] leading-relaxed'}`}>{c.body}</p></div>
      <div className="flex items-end justify-between gap-[32px] text-left"><div className="flex flex-1 justify-around gap-[32px]">{c.signers.map((s: any, i: number) => <div key={i} className="w-[224px] text-center"><div className="h-[48px] border-b border-current" /><p className="mt-1 font-semibold">{s.name}</p><p className="text-[14px]">{s.office}</p></div>)}</div>
        <div className="flex items-end gap-3 text-[14px]"><div className="text-right"><p>{t.on} {day(c.issued_on, c.language as Lang)}</p><p>{t.no} {c.number}</p><p>{t.check}</p></div><img src={c.qr} alt={c.link} width={92} height={92} /></div></div></div></article></div>;
}

/** Public page: is this certificate real? */
export function CheckCertificate({ start }: { start: string }) {
  const tx = useTx(); const [code, setCode] = useState(start); const [r, setR] = useState<any>(null); const [err, setErr] = useState('');
  const look = async (c: string) => { setR(null); setErr(''); const x = c.replace(/[^A-Za-z0-9]/g, ''); if (!x) return; try { setR(await api(`/site/certificate/${x}`)); } catch (e) { setErr((e as ApiError).message); } };
  useEffect(() => { if (start) look(start); }, []); // eslint-disable-line
  return <div className="max-w-xl"><form onSubmit={(e) => { e.preventDefault(); look(code); }} className="mb-8 flex flex-wrap items-end gap-3"><div className="min-w-[min(15rem,100%)] flex-1"><Field label={tx('Code of the certificate')} hint={tx('Scan the square picture on the certificate, or ask the holder for the link.')}>{(x) => <input {...x} className="input font-mono uppercase" autoComplete="off" maxLength={20} required value={code} onChange={(e) => setCode(e.target.value)} />}</Field></div><button className="btn-gold sm:mb-7">{tx('Check')}</button></form>
    <div aria-live="polite">{err && <Notice kind="bad">{err}</Notice>}{r && !r.found && <Notice kind="bad">{tx('We do not know this code. Check each letter, or contact the choir.')}</Notice>}
      {r?.found && <><Notice kind={r.valid ? 'good' : 'bad'}>{r.valid ? tx('This certificate is real and valid.') : tx('This certificate was withdrawn on {0}. It is not valid.', day(r.withdrawn_on))}</Notice><dl className="card mt-4 divide-y divide-line px-5">{([['Name', r.holder], ['Certificate', r.certificate_title], ['Date', day(r.issued_on)], ['Number', r.number]] as Opt).map(([k, x]) => <div key={k} className="flex flex-wrap justify-between gap-x-6 py-3"><dt className="text-muted">{tx(k)}</dt><dd className="font-semibold">{x}</dd></div>)}</dl><p className="mt-4 text-[.9375rem] text-muted">{tx('Compare the name and the title with the paper in your hand.')}</p></>}</div></div>;
}
