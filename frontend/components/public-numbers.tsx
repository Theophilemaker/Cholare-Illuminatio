'use client';
import { useState } from 'react';
import { ExternalLink, Pencil, Plus } from 'lucide-react';
import { api, ApiError } from '@/lib/api';
import { day } from '@/lib/format';
import { Confirm } from './admin/fields';
import { Title, useData, Wait } from './session';
import { Badge, Notice, useTx } from './ui';
import { FormModal } from './work';

const ST: Record<string, [string, 'good' | 'warn' | 'info']> = { off: ['Not on the website', 'info'], on: ['On the website', 'good'], new: ['New number to approve', 'warn'] };
/** A leader looks at each number and says yes. The website never changes by itself. */
export function PublicNumbers() {
  const tx = useTx(); const { data: d, error, setData } = useData<any>('/public-numbers'); const [edit, setEdit] = useState<any>(null); const [del, setDel] = useState<any>(null); const [err, setErr] = useState(''); if (!d) return <Wait error={error} />;
  const act = async (code: string, action: string, value?: number) => { setErr(''); try { setData(await api(`/public-numbers/${code}`, 'POST', { action, value })); } catch (e) { setErr((e as ApiError).message); } }; const n = (v: number | null) => (v === null ? '–' : v.toLocaleString('en'));
  return <><Title sub="Visitors see a number only after a leader approved it. Members, money and care are never counted here." action={<div className="flex flex-wrap gap-3"><a className="btn-soft" href="/numbers" target="_blank" rel="noopener"><ExternalLink size={17} aria-hidden />{tx('Page on the website')}</a><button className="btn-gold" onClick={() => setEdit({})}><Plus size={18} aria-hidden />{tx('Add an own number')}</button></div>}>Public Statistics Management</Title>
    {err && <div className="mb-5"><Notice kind="bad">{err}</Notice></div>}
    <ul className="grid items-stretch gap-5 md:grid-cols-2 xl:grid-cols-3">{d.items.map((x: any) => <li key={x.code} className="card flex flex-col gap-3 p-5"><div className="flex flex-wrap items-start justify-between gap-2"><h2 className="font-serif text-xl font-semibold">{x.own ? x.label : tx(x.label)}</h2><Badge kind={ST[x.state][1]}>{ST[x.state][0]}</Badge></div>
      <dl className="grid grid-cols-2 gap-4"><div><dt className="text-sm text-muted">{tx('Today')}</dt><dd className="font-serif text-3xl font-semibold text-heading">{n(x.now)}</dd></div><div><dt className="text-sm text-muted">{tx('Visitors see')}</dt><dd className="font-serif text-3xl font-semibold text-heading">{n(x.shown)}</dd></div></dl>
      <p className="text-[.9375rem]"><span className="text-muted">{tx('Source')}: </span>{x.own ? x.source : tx(x.source)}</p>{x.shown !== null && x.at && <p className="text-sm text-muted">{tx('Approved by {0}, {1}', x.by, day(x.at.slice(0, 10), tx.lang))}</p>}
      <div className="mt-auto flex flex-wrap gap-2 pt-1">{x.state !== 'on' && x.now > 0 && (x.can_approve ? <button className="btn-gold btn-sm" onClick={() => act(x.code, 'approve', x.now)}>{tx('Approve {0}', n(x.now))}<span className="sr-only">: {x.own ? x.label : tx(x.label)}</span></button> : <p className="text-sm text-muted">{tx('Another leader must approve a number that you wrote.')}</p>)}{x.shown !== null && <button className="btn-soft btn-sm" onClick={() => act(x.code, 'hide')}>{tx('Take off the website')}<span className="sr-only">: {x.own ? x.label : tx(x.label)}</span></button>}{x.own && <><button className="btn-soft btn-sm" onClick={() => setEdit(x)}><Pencil size={15} aria-hidden />{tx('Edit')}<span className="sr-only">: {x.label}</span></button><button className="btn-bad btn-sm" onClick={() => setDel(x)}>{tx('Delete')}<span className="sr-only">: {x.label}</span></button></>}</div></li>)}</ul>
    {edit && <FormModal title={edit.code ? tx('Edit: {0}', edit.label) : tx('Add an own number')} fields={['label', 'value', 'source']} start={{ label: edit.label ?? '', value: edit.now ?? '', source: edit.source ?? '' }} onClose={() => setEdit(null)} save={async (v) => setData(await api(`/public-numbers/${edit.code ?? 'new'}`, 'PUT', { ...v, value: Number(v.value) }))}>{({ T }) => <>{T('label', tx('What do we count?'), { required: true, maxLength: 80 }, tx('For example: years of singing together'))}{T('value', tx('Number'), { type: 'number', min: 1, required: true })}{T('source', tx('Source'), { required: true, maxLength: 300 }, tx('Where can somebody check this number?'))}</>}</FormModal>}
    {del && <Confirm text={tx('Delete “{0}”?', del.label)} yes={tx('Delete')} onClose={() => setDel(null)} onYes={async () => { await act(del.code, 'delete'); setDel(null); }} />}</>;
}
