'use client';
import { useState, type ReactNode } from 'react';
import { ArrowDown, ArrowUp, Pencil, Plus, Trash2 } from 'lucide-react';
import { api, ApiError } from '@/lib/api';
import { Title, useData, Wait } from '../session';
import { Empty, Modal, Notice, Pic, useSite, useTx } from '../ui';
import { Confirm, Editor, type F } from './fields';

export type Res = { name: string; title: string; one: string; sub?: ReactNode; fields: F[]; make: Record<string, any>; label: string; line: (x: any, tz: string) => ReactNode; sort?: boolean; picture?: string; search?: boolean };

export function Resource({ r, embedded, after }: { r: Res; embedded?: boolean; after?: (x: any) => ReactNode }) { const tx = useTx();
  const tz = useSite().site.timezone;
  const [q, setQ] = useState(''); const [page, setPage] = useState(1);
  const { data, error, load } = useData<{ items: any[]; total: number }>(`/admin/content/${r.name}?page=${page}&q=${encodeURIComponent(q)}`);
  const [edit, setEdit] = useState<any>(null); const [del, setDel] = useState<any>(null); const [err, setErr] = useState('');
  const clean = (x: any) => Object.fromEntries(Object.keys(r.make).map((k) => [k, x[k]]));
  const move = async (i: number, d: number) => { setErr(''); const a = [...data!.items]; [a[i], a[i + d]] = [a[i + d], a[i]];
    try { for (const [n, x] of a.entries()) if (x.position !== n) await api(`/admin/content/${r.name}/${x.id}`, 'PUT', { ...clean(x), position: n }); } catch (e) { setErr((e as ApiError).message); } await load(); };
  const add = <button className="btn-gold" onClick={() => setEdit({ ...r.make, ...(r.sort ? { position: data?.total ?? 0 } : {}) })}><Plus size={18} aria-hidden />{tx('Add {0}', tx(r.one))}</button>;
  return <div>{embedded ? <div className="mb-4 flex flex-wrap items-center justify-between gap-3"><div className="text-muted">{typeof r.sub === 'string' ? tx(r.sub) : r.sub}</div>{add}</div> : <Title sub={r.sub} action={add}>{tx(r.title)}</Title>}
    {r.search && <input type="search" aria-label={tx('Search')} placeholder={tx('Search')} value={q} onChange={(e) => { setQ(e.target.value); setPage(1); }} className="input mb-4 max-w-sm" />}
    {err && <Notice kind="bad">{err}</Notice>}
    {!data ? <Wait error={error} /> : !data.items.length ? <Empty>{q ? tx('Nothing matches your search.') : tx('There is nothing here yet. Add the first {0}.', tx(r.one))}</Empty> : <ul className="card divide-y divide-line">{data.items.map((x, i) => <li key={x.id} className="flex flex-wrap items-center gap-x-4 gap-y-2 p-4">
      {(x.image || x.fallback_image) && <Pic media={x.image} fallback={x.fallback_image} sizes="120px" className="h-16 w-24 rounded-md object-cover" />}
      <div className="min-w-[min(12rem,100%)] flex-1"><p className="font-semibold">{x[r.label]}</p><div className="text-sm text-muted">{r.line(x, tz)}</div></div>
      <div className="flex flex-wrap items-center gap-y-2">{after?.(x)}{r.sort && !q && <><button aria-label={tx('Move {0} up', x[r.label])} disabled={!i} onClick={() => move(i, -1)} className="grid size-11 place-items-center"><ArrowUp size={18} /></button><button aria-label={tx('Move {0} down', x[r.label])} disabled={i === data.items.length - 1} onClick={() => move(i, 1)} className="grid size-11 place-items-center"><ArrowDown size={18} /></button></>}
        <button onClick={() => setEdit(x)} className="btn-soft btn-sm mx-1" aria-label={tx('Edit {0}', x[r.label])}><Pencil size={15} aria-hidden />{tx('Edit')}</button><button aria-label={tx('Delete {0}', x[r.label])} onClick={() => setDel(x)} className="grid size-11 place-items-center text-bad"><Trash2 size={18} /></button></div></li>)}</ul>}
    {data && data.total > 50 && <div className="mt-4 flex items-center gap-3"><button className="btn-soft btn-sm" disabled={page < 2} onClick={() => setPage(page - 1)}>{tx('Previous')}</button><span className="text-sm">{tx('Page')}{' '}{tx('{0} of {1}', page, Math.ceil(data.total / 50))}</span><button className="btn-soft btn-sm" disabled={page * 50 >= data.total} onClick={() => setPage(page + 1)}>{tx('Next')}</button></div>}
    {edit && <Modal open wide onClose={() => setEdit(null)} title={edit.id ? tx('Edit {0}', tx(r.one)) : tx('Add {0}', tx(r.one))}><Editor isNew={!edit.id} fields={r.fields} value={clean(edit)} images={{ ...Object.fromEntries((edit.images ?? []).map((m: any) => [m.id, m])), ...(edit.image ? { image_id: edit.image } : {}) }} onSave={async (v) => { await api(`/admin/content/${r.name}${edit.id ? '/' + edit.id : ''}`, edit.id ? 'PUT' : 'POST', v); setEdit(null); await load(); }} /></Modal>}
    {del && <Confirm text={tx('Delete “{0}”? An administrator can bring it back from the activity log.', del[r.label])} yes={tx('Delete')} onClose={() => setDel(null)} onYes={async () => { await api(`/admin/content/${r.name}/${del.id}`, 'DELETE'); await load(); }} />}</div>;
}
